export type Units = "metric" | "imperial";
export type Tone = "friendly" | "flirty";

export interface Weather {
  id: number;
  name: string;
  country: string;
  description: string;
  icon: string;
  temp: number;
  feels_like: number;
  temp_min: number;
  temp_max: number;
  pressure: number;
  humidity: number;
  wind_speed: number;
  wind_deg: number;
  visibility: number | null;
  sunrise: string;
  sunset: string;
  units: Units;
}

export interface City {
  id: number;
  name: string;
  searches: number;
  weather: Weather | null;
}

export interface ChatResponse {
  reply: string;
  conversation_id: string;
}
