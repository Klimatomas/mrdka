import {
  DropletsIcon,
  EyeIcon,
  GaugeIcon,
  SunriseIcon,
  SunsetIcon,
  ThermometerIcon,
  WindIcon,
} from "lucide-react";
import type { Weather } from "../api";
import MetricTile from "./MetricTile";

const unitLabels = {
  metric: { temp: "°C", speed: "m/s" },
  imperial: { temp: "°F", speed: "mph" },
} as const;

export default function WeatherCard({ weather: w }: { weather: Weather }) {
  const u = unitLabels[w.units];
  const deg = (n: number) => `${Math.round(n)}${u.temp}`;

  return (
    <article
      aria-labelledby={`city-${w.id}`}
      className="max-w-md mx-auto bg-white rounded-xl shadow-lg overflow-hidden w-full"
    >
      <header className="bg-gradient-to-r from-blue-500 to-blue-600 px-6 py-4 flex items-center justify-between">
        <div>
          <h2 id={`city-${w.id}`} className="text-2xl font-bold text-white">
            {w.name}
          </h2>
          <span className="text-blue-100 capitalize">{w.description}</span>
        </div>
        <img
          src={`https://openweathermap.org/img/wn/${w.icon}@4x.png`}
          alt={w.description}
          className="w-16 h-16"
        />
      </header>

      <div className="p-6 space-y-4">
        <section
          aria-label="Temperature"
          className="bg-gradient-to-r from-orange-50 to-red-50 p-4 rounded-lg border border-orange-100"
        >
          <div className="flex items-center gap-2 text-lg font-semibold text-orange-800 mb-3">
            <ThermometerIcon aria-hidden="true" className="w-5 h-5" />
            Temperature
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <div className="text-2xl font-bold text-orange-900">{deg(w.temp)}</div>
              <div className="text-sm text-orange-700">Current</div>
            </div>
            <div>
              <div className="text-lg font-semibold text-orange-800">
                Feels like {deg(w.feels_like)}
              </div>
              <div className="text-sm text-orange-600">
                {deg(w.temp_min)} - {deg(w.temp_max)}
              </div>
            </div>
          </div>
        </section>

        <div className="grid grid-cols-2 gap-4">
          <MetricTile
            icon={<GaugeIcon className="w-4" />}
            label="Pressure"
            value={`${w.pressure} hPa`}
          />
          <MetricTile
            icon={<DropletsIcon className="w-4" />}
            label="Humidity"
            value={`${w.humidity}%`}
          />
          <MetricTile
            icon={<WindIcon className="w-4" />}
            label="Wind"
            value={`${w.wind_speed} ${u.speed}`}
            hint={`${w.wind_deg}°`}
          />
          <MetricTile
            icon={<EyeIcon className="w-4" />}
            label="Visibility"
            value={w.visibility == null ? "N/A" : `${(w.visibility / 1000).toFixed(1)} km`}
          />
        </div>

        <div className="bg-gradient-to-r from-yellow-50 to-orange-50 p-4 rounded-lg border border-yellow-100 grid grid-cols-2 gap-4">
          <div className="flex items-center gap-2">
            <SunriseIcon aria-hidden="true" className="min-w-4 w-4" />
            <div>
              <div className="text-sm font-medium text-yellow-800">Sunrise</div>
              <div className="text-lg font-semibold text-yellow-900">{w.sunrise}</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <SunsetIcon aria-hidden="true" className="min-w-4 w-4" />
            <div>
              <div className="text-sm font-medium text-orange-800">Sunset</div>
              <div className="text-lg font-semibold text-orange-900">{w.sunset}</div>
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
