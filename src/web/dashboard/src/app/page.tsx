"use client";

import { useEffect, useMemo } from "react";
import dynamic from "next/dynamic";
import { AnimatePresence, motion } from "motion/react";
import { Sun, Moon, Thermometer, CloudRain, Leaf, Fire, X } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { capitalize, CANTON_TO_PROVINCE } from "@/lib/ecuador_mapping";

import TopNav from "@/components/TopNav";
import HistoricalControls from "@/components/HistoricalControls";
import HistoricalStats from "@/components/HistoricalStats";
import PredictionControls from "@/components/PredictionControls";
import PredictionResults from "@/components/PredictionResults";

const EcuadorMap = dynamic(() => import("@/components/EcuadorMap"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-full bg-[#030303] flex items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        <div className="w-8 h-8 border-2 border-white/20 border-t-white/80 rounded-full animate-spin" />
        <p className="text-[#52525b] text-sm font-mono">Cargando mapa...</p>
      </div>
    </div>
  ),
});

export default function Dashboard() {
  const {
    mode,
    cantons,
    loadCantons,
    loadHistorical,
    histYear,
    histProvince,
    histCanton,
    firePoints,
    loadingHist,
    selectedPoint,
    setSelectedPoint,
    predCanton,
    prediction
  } = useAppStore();

  useEffect(() => {
    loadCantons();
  }, [loadCantons]);

  useEffect(() => {
    if (mode === "historical") {
      loadHistorical();
    }
  }, [mode, histYear, histProvince, histCanton, loadHistorical]);

  // Compute map focus
  const mapFocus = useMemo(() => {
    if (mode === "prediction" && predCanton) {
      return { lat: predCanton.lat, lon: predCanton.lon, zoom: 10 };
    }
    if (mode === "historical") {
      if (histCanton !== "TODOS") {
        const c = cantons.find(x => x.DPA_DESCAN === histCanton);
        if (c) return { lat: c.lat, lon: c.lon, zoom: 10 };
      } else if (histProvince !== "TODAS") {
        const provCantons = cantons.filter(c => CANTON_TO_PROVINCE[c.DPA_DESCAN] === histProvince);
        if (provCantons.length > 0) {
          const avgLat = provCantons.reduce((sum, c) => sum + c.lat, 0) / provCantons.length;
          const avgLon = provCantons.reduce((sum, c) => sum + c.lon, 0) / provCantons.length;
          return { lat: avgLat, lon: avgLon, zoom: 8 };
        }
      }
    }
    return { lat: -1.5, lon: -83.5, zoom: 6 };
  }, [mode, predCanton, histCanton, histProvince, cantons]);

  // Prediction risk hex for the map marker
  let riskHex = "#a1a1aa";
  if (prediction) {
    const risk = prediction.risk_percentage;
    if (risk >= 70) riskHex = "#ef4444";
    else if (risk >= 40) riskHex = "#f97316";
    else if (risk >= 20) riskHex = "#f59e0b";
    else riskHex = "#10b981";
  }

  return (
    <div className="relative w-full h-screen overflow-hidden bg-[#030303] select-none">
      {/* ═══ MAP BACKGROUND ═══ */}
      <div className="absolute inset-0 z-0">
        <EcuadorMap
          mode={mode}
          firePoints={mode === "historical" ? firePoints : []}
          selectedPoint={selectedPoint}
          onSelectPoint={setSelectedPoint}
          predictionMarker={
            mode === "prediction" && predCanton && prediction
              ? {
                  lat: predCanton.lat,
                  lon: predCanton.lon,
                  color: riskHex,
                }
              : null
          }
          focusLocation={mapFocus}
        />
      </div>

      <TopNav />

      <AnimatePresence mode="wait">
        {mode === "historical" ? (
          <motion.div key="hist-panels">
            <HistoricalControls />
            <HistoricalStats />

            {/* Point count badge */}
            {firePoints.length > 0 && !loadingHist && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="absolute bottom-6 right-6 z-10 glass rounded-xl px-4 py-2.5 flex items-center gap-2"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-orange-400" />
                <span className="text-xs font-mono text-[#a1a1aa]">
                  {firePoints.length.toLocaleString()} focos visualizados
                </span>
              </motion.div>
            )}
            
            {/* Selected fire point detail popup */}
            <AnimatePresence>
              {selectedPoint && (
                <motion.div
                  key="fire-detail"
                  initial={{ y: 80, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  exit={{ y: 80, opacity: 0 }}
                  transition={{ type: "spring", stiffness: 300, damping: 30 }}
                  className="absolute bottom-6 left-1/2 -translate-x-1/2 z-20 glass rounded-2xl p-5 w-[480px]"
                >
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <p className="text-[10px] font-mono tracking-wide text-[#52525b]">
                        Detalle del foco
                      </p>
                      <h3 className="text-base font-semibold text-[#ededed] mt-1">
                        {capitalize(selectedPoint.DPA_DESCAN)}
                      </h3>
                      <p className="text-xs text-[#52525b] font-mono mt-0.5">
                        {selectedPoint.ACQ_DATE} · {selectedPoint.DAYNIGHT === "D" ? <><Sun size={10} className="inline" /> Día</> : <><Moon size={10} className="inline" /> Noche</>}
                      </p>
                    </div>
                    <button
                      onClick={() => setSelectedPoint(null)}
                      className="p-1.5 rounded-lg hover:bg-white/[0.06] text-[#52525b] hover:text-[#a1a1aa] transition-colors"
                    >
                      <X size={14} />
                    </button>
                  </div>
                  <div className="grid grid-cols-4 gap-3">
                    {[
                      {
                        label: "FRP",
                        value: `${selectedPoint.FRP.toFixed(1)} MW`,
                        color:
                          selectedPoint.FRP < 10 ? "#10b981" :
                          selectedPoint.FRP < 40 ? "#f59e0b" :
                          selectedPoint.FRP < 120 ? "#f97316" : "#ef4444",
                        icon: <Fire size={12} />,
                        desc: "Fire Radiative Power"
                      },
                      {
                        label: "Lluvia",
                        value: `${selectedPoint.precipitation.toFixed(1)} mm`,
                        color: "#60a5fa",
                        icon: <CloudRain size={12} />,
                        desc: "Precipitación"
                      },
                      {
                        label: "NDVI",
                        value: String(Math.round(selectedPoint.NDVI)),
                        color: "#34d399",
                        icon: <Leaf size={12} />,
                        desc: "Índice Vegetación"
                      },
                      {
                        label: "Brillo",
                        value: selectedPoint.BRIGHTNESS ? `${selectedPoint.BRIGHTNESS.toFixed(0)} K` : "N/A",
                        color: "#fbbf24",
                        icon: <Thermometer size={12} />,
                        desc: "Temperatura de brillo"
                      },
                    ].map((item) => (
                      <div key={item.label} className="bg-white/[0.04] hover:bg-white/[0.08] transition-colors rounded-xl p-3 cursor-help" title={item.desc}>
                        <p className="flex items-center gap-1 text-[9px] tracking-wide text-[#52525b] mb-1.5">
                          <span style={{ color: item.color }}>{item.icon}</span>
                          {item.label}
                        </p>
                        <p className="font-mono text-sm font-semibold text-[#ededed]">
                          {item.value}
                        </p>
                      </div>
                    ))}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

          </motion.div>
        ) : (
          <motion.div key="pred-panels">
            <PredictionControls />
            <PredictionResults />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
