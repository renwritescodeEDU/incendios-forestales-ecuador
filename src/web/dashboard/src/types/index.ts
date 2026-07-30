export type Mode = "historical" | "prediction";

export interface Canton {
  DPA_DESCAN: string;
  lat: number;
  lon: number;
  incidents: number;
}

export interface FirePoint {
  LATITUDE: number;
  LONGITUDE: number;
  FRP: number;
  DPA_DESCAN: string;
  ACQ_DATE: string;
  precipitation: number;
  NDVI: number;
  CONFIDENCE: string;
  DAYNIGHT: string;
  BRIGHTNESS?: number;
}

export interface Stats {
  total_incidents: number;
  avg_frp: number;
  max_frp: number;
  monthly: { mes: number; total: number }[];
  top_cantones: { canton: string; total: number; frp_avg: number }[];
}

export interface PredictionDetails {
  temperature: number;
  humidity: number;
  wind_speed: number;
  model_features: {
    weather_risk_index: number;
    fuel_dryness: number;
    fire_rate_norm: number;
  };
}

export interface Prediction {
  canton: string;
  risk_percentage: number;
  details: PredictionDetails;
}
