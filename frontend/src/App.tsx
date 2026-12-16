import CityGrid from "./components/CityGrid";
import WeatherAssistant from "./components/WeatherAssistant";
import { useCities } from "./hooks/useCities";

export default function App() {
  const { status, cities, error, refresh } = useCities();

  return (
    <div className="min-h-screen bg-gray-100 w-full py-8 px-4">
      <main className="mx-auto max-w-7xl">
        <h1 className="sr-only">Weather dashboard</h1>
        <CityGrid
          status={status}
          cities={cities}
          error={error}
          onRetry={() => refresh()}
        />
      </main>
      <WeatherAssistant onReply={() => refresh(true)} />
    </div>
  );
}
