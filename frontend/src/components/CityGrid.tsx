import type { City } from "../api";
import UnavailableCard from "./UnavailableCard";
import WeatherCard from "./WeatherCard";

interface Props {
  status: "loading" | "ready" | "error";
  cities: City[];
  error?: string;
  onRetry: () => void;
}

export default function CityGrid({ status, cities, error, onRetry }: Props) {
  if (status === "loading" && cities.length === 0) {
    return (
      <p role="status" className="text-center text-gray-600">
        Loading cities…
      </p>
    );
  }
  if (status === "error" && cities.length === 0) {
    return (
      <div role="alert" className="text-center space-y-3">
        <p className="text-red-700">{error}</p>
        <button
          type="button"
          onClick={onRetry}
          className="bg-blue-600 text-white rounded-lg px-4 py-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          Try again
        </button>
      </div>
    );
  }
  if (cities.length === 0) {
    return <p className="text-center text-gray-600">No cities saved yet.</p>;
  }
  return (
    <ul className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-x-2 gap-y-4">
      {cities.map((c) => (
        <li key={c.id}>
          {c.weather ? <WeatherCard weather={c.weather} /> : <UnavailableCard name={c.name} />}
        </li>
      ))}
    </ul>
  );
}
