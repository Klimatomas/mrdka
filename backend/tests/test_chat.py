import json

from conftest import tool_names

from weather_api.prompts import TONES

ADMIN = {"X-Admin-Token": "secret"}


def chat(client, message, cid=None, headers=None):
    return client.post("/api/chat", json={"message": message, "conversation_id": cid}, headers=headers or {})


def test_chat_new_conversation_and_validation(client, openai_fake):
    openai_fake.scripts = [("Hello", [])]
    r = chat(client, "  hi ")
    assert r.status_code == 200 and r.json()["reply"] == "Hello" and r.json()["conversation_id"]
    assert openai_fake.calls[0]["input"] == [{"role": "user", "content": "hi"}]
    assert chat(client, " ").status_code == 422
    assert chat(client, "x" * 2001).status_code == 422
    assert chat(client, "hi", "7b0e3f3e-9a52-4f6c-8f55-0d9a8f1c2b11").status_code == 404


def test_conversations_are_isolated(client, openai_fake):
    openai_fake.scripts = [("a1", []), ("b1", []), ("a2", [])]
    a = chat(client, "first A").json()["conversation_id"]
    b = chat(client, "first B").json()["conversation_id"]
    chat(client, "second A", a)
    last = openai_fake.calls[2]["input"]
    assert [m["content"] for m in last] == ["first A", "a1", "second A"]
    assert a != b and "first B" not in json.dumps(last)


def test_history_limited_to_last_20(client, openai_fake):
    cid = chat(client, "m0").json()["conversation_id"]
    for i in range(1, 15):
        chat(client, f"m{i}", cid)
    sent = openai_fake.calls[-1]["input"]
    assert len(sent) == 21 and sent[-1]["content"] == "m14" and sent[0]["content"] != "m0"


def test_tool_loop_runs_tools_and_returns_failures_as_text(client, openai_fake):
    openai_fake.scripts = [
        ("", [("get_weather", '{"city": "Prague,CZ", "units": "imperial"}'), ("get_weather", '{"city": "Atlantis", "units": "metric"}')]),
        ("", [("get_weather", "not json"), ("nope", "{}")]),
        ("final", []),
    ]  # fmt: skip
    r = chat(client, "weather?")
    assert r.json()["reply"] == "final"
    outputs = [
        i["output"]
        for i in openai_fake.calls[2]["input"]
        if isinstance(i, dict) and i.get("type") == "function_call_output"
    ]
    assert '"units": "imperial"' in outputs[0]
    assert outputs[1:] == [
        "Error: city not found.",
        outputs[2],
        "Error: unknown tool 'nope'.",
    ]
    assert outputs[2].startswith("Error: invalid arguments")


def test_tool_loop_stops_after_five_rounds(client, openai_fake):
    openai_fake.scripts = [("", [("list_cities", "{}")])] * 6 + [("late", [])]
    r = chat(client, "loop")
    assert r.status_code == 200 and len(openai_fake.calls) == 6
    assert openai_fake.calls[-1]["tool_choice"] == "none" and "tool_choice" not in openai_fake.calls[0]


def test_openai_failure_is_502(client, openai_fake):
    import httpx2
    import openai

    def boom(**_):
        raise openai.APIConnectionError(request=httpx2.Request("POST", "https://x"))

    openai_fake.responses.create = boom
    assert chat(client, "hi").status_code == 502


def test_delete_tool_offered_and_executable_only_for_admin(client, openai_fake):
    chat(client, "hi")
    assert tool_names(openai_fake.calls[-1]) == {"get_weather", "list_cities"}
    chat(client, "hi", headers={"X-Admin-Token": "wrong"})
    assert "delete_city" not in tool_names(openai_fake.calls[-1])
    # a model hallucinating the call without admin gets an error and nothing is deleted
    openai_fake.scripts = [("", [("delete_city", '{"id": 1}')]), ("ok", [])]
    chat(client, "delete 1")
    assert len(client.get("/api/cities").json()) == 4
    chat(client, "hi", headers=ADMIN)
    assert "delete_city" in tool_names(openai_fake.calls[-1])
    openai_fake.scripts = [("", [("delete_city", '{"id": 1}')]), ("ok", [])]
    chat(client, "delete 1", headers=ADMIN)
    assert len(client.get("/api/cities").json()) == 3


def test_tone_selects_the_prompt_per_message(client, openai_fake):
    body = {"message": "hi"}
    cid = client.post("/api/chat", json=body).json()["conversation_id"]
    client.post("/api/chat", json={**body, "conversation_id": cid, "tone": "flirty"})
    friendly, flirty = (c["instructions"] for c in openai_fake.calls)
    assert TONES["friendly"] in friendly and TONES["flirty"] not in friendly
    assert TONES["flirty"] in flirty and "Prague,CZ" in flirty
    assert client.post("/api/chat", json={**body, "tone": "rude"}).status_code == 422
