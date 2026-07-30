import { create } from "zustand";
import { Mode, Canton, FirePoint, Stats, Prediction } from "../types";
import { CANTON_TO_PROVINCE } from "@/lib/ecuador_mapping";

const API = "http://localhost:8000";

interface AppState {
  // Global
  mode: Mode;
  setMode: (m: Mode) => void;
  cantons: Canton[];
  loadCantons: () => Promise<void>;
  
  // Historical Mode
  histYear: number;
  setHistYear: (y: number) => void;
  histProvince: string;
  setHistProvince: (p: string) => void;
  histCanton: string;
  setHistCanton: (c: string) => void;
  firePoints: FirePoint[];
  loadingHist: boolean;
  selectedPoint: FirePoint | null;
  setSelectedPoint: (p: FirePoint | null) => void;
  stats: Stats | null;
  loadHistorical: () => Promise<void>;

  // Prediction Mode
  predProvince: string;
  setPredProvince: (p: string) => void;
  predCanton: Canton | null;
  setPredCanton: (c: Canton | null) => void;
  predMonth: number;
  setPredMonth: (m: number) => void;
  predTempAnomaly: number;
  setPredTempAnomaly: (v: number) => void;
  predRainState: "seco" | "ligero" | "fuerte";
  setPredRainState: (v: "seco" | "ligero" | "fuerte") => void;
  predVegState: "seca" | "normal" | "verde";
  setPredVegState: (v: "seca" | "normal" | "verde") => void;
  
  prediction: Prediction | null;
  loadingPred: boolean;
  runPrediction: () => Promise<void>;

  // Derived state getters
  getFilteredHistCantons: () => Canton[];
  getFilteredPredCantons: () => Canton[];
}

export const useAppStore = create<AppState>((set, get) => ({
  mode: "historical",
  setMode: (mode) => set({ mode }),
  
  cantons: [],
  loadCantons: async () => {
    try {
      const res = await fetch(`${API}/cantones`);
      const data = await res.json();
      set({ cantons: data });
      if (data.length > 0) {
        set({ predCanton: data.find((c: Canton) => c.DPA_DESCAN === "GUAYAQUIL") || data[0] });
      }
    } catch (err) {
      console.error(err);
    }
  },

  histYear: 2024,
  setHistYear: (histYear) => set({ histYear }),
  histProvince: "TODAS",
  setHistProvince: (histProvince) => set({ histProvince }),
  histCanton: "TODOS",
  setHistCanton: (histCanton) => set({ histCanton }),
  firePoints: [],
  loadingHist: false,
  selectedPoint: null,
  setSelectedPoint: (selectedPoint) => set({ selectedPoint }),
  stats: null,
  
  loadHistorical: async () => {
    const { histYear, histProvince, histCanton } = get();
    set({ loadingHist: true, selectedPoint: null });
    try {
      const params = new URLSearchParams({ year: String(histYear), limit: "3000" });
      if (histProvince !== "TODAS") params.set("province", histProvince);
      if (histCanton !== "TODOS") params.set("canton", histCanton);
      
      const statsParams = new URLSearchParams({ year: String(histYear) });
      if (histProvince !== "TODAS") statsParams.set("province", histProvince);
      if (histCanton !== "TODOS") statsParams.set("canton", histCanton);
      
      const [pointsRes, statsRes] = await Promise.all([
        fetch(`${API}/historical?${params}`).then((r) => r.json()),
        fetch(`${API}/stats?${statsParams}`).then((r) => r.json()),
      ]);
      set({ firePoints: pointsRes, stats: statsRes });
    } catch {
      set({ firePoints: [] });
    } finally {
      set({ loadingHist: false });
    }
  },

  predProvince: "TODAS",
  setPredProvince: (predProvince) => set({ predProvince }),
  predCanton: null,
  setPredCanton: (predCanton) => set({ predCanton }),
  predMonth: 8,
  setPredMonth: (predMonth) => set({ predMonth }),
  predTempAnomaly: 0,
  setPredTempAnomaly: (predTempAnomaly) => set({ predTempAnomaly }),
  predRainState: "seco",
  setPredRainState: (predRainState) => set({ predRainState }),
  predVegState: "normal",
  setPredVegState: (predVegState) => set({ predVegState }),
  
  prediction: null,
  loadingPred: false,
  
  runPrediction: async () => {
    const { predCanton, predMonth, predRainState, predVegState, predTempAnomaly } = get();
    if (!predCanton) return;
    
    set({ loadingPred: true });
    
    const getPrecipValue = (state: string) => state === "seco" ? 0 : state === "ligero" ? 5 : 20;
    const getNeviValue = (state: string) => state === "seca" ? 3500 : state === "normal" ? 6000 : 8500;

    try {
      const res = await fetch(`${API}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          latitude: predCanton.lat,
          longitude: predCanton.lon,
          precipitation: getPrecipValue(predRainState),
          ndvi: getNeviValue(predVegState),
          mes: predMonth,
          canton: predCanton.DPA_DESCAN,
          temperature_anomaly: predTempAnomaly,
        }),
      });
      set({ prediction: await res.json() });
    } catch {
      set({ prediction: null });
    } finally {
      set({ loadingPred: false });
    }
  },

  getFilteredHistCantons: () => {
    const { cantons, histProvince } = get();
    return cantons.filter(c => histProvince === "TODAS" || CANTON_TO_PROVINCE[c.DPA_DESCAN] === histProvince);
  },
  
  getFilteredPredCantons: () => {
    const { cantons, predProvince } = get();
    return cantons.filter(c => predProvince === "TODAS" || CANTON_TO_PROVINCE[c.DPA_DESCAN] === predProvince);
  }
}));
