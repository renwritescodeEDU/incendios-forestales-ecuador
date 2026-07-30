"use client";

import { motion } from "motion/react";
import { useEffect } from "react";
import { Calendar, MapPin, Thermometer, CloudRain, Leaf } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { PROVINCES_LIST, capitalize, CANTON_TO_PROVINCE } from "@/lib/ecuador_mapping";

const MONTHS_FULL = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"];

export default function PredictionControls() {
  const {
    cantons,
    predProvince, setPredProvince,
    predCanton, setPredCanton,
    predMonth, setPredMonth,
    predTempAnomaly, setPredTempAnomaly,
    predRainState, setPredRainState,
    predVegState, setPredVegState,
    runPrediction,
    getFilteredPredCantons
  } = useAppStore();

  const filteredCantons = getFilteredPredCantons();

  // Debounced prediction trigger
  useEffect(() => {
    if (!predCanton) return;
    const t = setTimeout(() => {
      runPrediction();
    }, 350);
    return () => clearTimeout(t);
  }, [predCanton, predMonth, predTempAnomaly, predRainState, predVegState, runPrediction]);

  return (
    <motion.div
      key="pred-left"
      initial={{ x: -320, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: -320, opacity: 0 }}
      transition={{ type: "spring", stiffness: 200, damping: 28 }}
      className="absolute left-6 top-24 bottom-6 z-10 w-72 flex flex-col gap-3 overflow-y-auto [&::-webkit-scrollbar]:hidden"
    >
      <div className="glass rounded-3xl p-6 flex flex-col gap-6">
        <div>
          <h2 className="text-xs font-mono tracking-wide text-[#52525b] mb-1">
            Parámetros de predicción
          </h2>
          <p className="text-[11px] text-[#52525b] leading-relaxed">
            Ajusta las condiciones climáticas para evaluar el nivel de riesgo estimado.
          </p>
        </div>

        {/* Province */}
        <div className="space-y-2 mb-4">
          <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
            <MapPin size={12} /> Provincia a evaluar
          </label>
          <select
            value={predProvince}
            onChange={(e) => {
              setPredProvince(e.target.value);
              const nextCantons = cantons.filter(c => e.target.value === "TODAS" || CANTON_TO_PROVINCE[c.DPA_DESCAN] === e.target.value);
              setPredCanton(nextCantons.length > 0 ? nextCantons[0] : null);
            }}
            className="w-full bg-white/[0.02] hover:bg-white/[0.04] border border-white/[0.05] rounded-xl px-3 py-2.5 text-xs text-[#ededed] outline-none focus:border-white/20 transition-all cursor-pointer"
          >
            <option value="TODAS" className="bg-[#0c0c0c]">Todas las provincias</option>
            {PROVINCES_LIST.map((p) => (
              <option key={p} value={p} className="bg-[#0c0c0c]">{p}</option>
            ))}
          </select>
        </div>

        {/* Canton */}
        <div className="space-y-2">
          <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
            <MapPin size={12} /> Cantón a evaluar
          </label>
          <select
            value={predCanton?.DPA_DESCAN ?? ""}
            onChange={(e) =>
              setPredCanton(cantons.find((c) => c.DPA_DESCAN === e.target.value) ?? null)
            }
            className="w-full bg-white/[0.02] hover:bg-white/[0.04] border border-white/[0.05] rounded-xl px-3 py-2.5 text-xs text-[#ededed] outline-none focus:border-white/20 transition-all cursor-pointer"
          >
            {filteredCantons.map((c) => (
              <option key={c.DPA_DESCAN} value={c.DPA_DESCAN} className="bg-[#0c0c0c]">
                {capitalize(c.DPA_DESCAN)}
              </option>
            ))}
          </select>
        </div>

        {/* Month */}
        <div className="space-y-2">
          <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
            <Calendar size={12} /> Mes a simular
          </label>
          <select
            value={predMonth}
            onChange={(e) => setPredMonth(Number(e.target.value))}
            className="w-full bg-white/[0.02] hover:bg-white/[0.04] border border-white/[0.05] rounded-xl px-3 py-2.5 text-xs text-[#ededed] outline-none focus:border-white/20 transition-all cursor-pointer"
          >
            {MONTHS_FULL.map((m, i) => (
              <option key={m} value={i + 1} className="bg-[#0c0c0c]">{m}</option>
            ))}
          </select>
        </div>

        <hr className="border-white/[0.05]" />

        {/* Thermal Anomaly */}
        <div className="space-y-2">
          <div className="flex justify-between items-end">
            <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
              <Thermometer size={12} /> Anomalía de Temp.
            </label>
            <span className="text-xs font-mono font-medium text-orange-400">
              {predTempAnomaly > 0 ? `+${predTempAnomaly}` : predTempAnomaly}°C
            </span>
          </div>
          <input
            type="range"
            min="-3" max="5" step="0.5"
            value={predTempAnomaly}
            onChange={e => setPredTempAnomaly(parseFloat(e.target.value))}
            className="w-full accent-orange-500 bg-white/10 h-1.5 rounded-full appearance-none cursor-pointer"
          />
          <div className="flex justify-between px-1">
            <span className="text-[9px] text-[#52525b] font-mono tracking-wide">Más frío</span>
            <span className="text-[9px] text-[#52525b] font-mono tracking-wide">Ola Calor</span>
          </div>
        </div>

        {/* Rain */}
        <div className="space-y-2">
          <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
            <CloudRain size={12} /> Precipitación
          </label>
          <div className="flex bg-white/[0.03] rounded-xl p-1 gap-1 border border-white/[0.05]">
            {[
              { id: "seco", label: "Seco" },
              { id: "ligero", label: "Ligero" },
              { id: "fuerte", label: "Fuerte" }
            ].map(opt => (
              <button
                key={opt.id}
                onClick={() => setPredRainState(opt.id as any)}
                className={`flex-1 py-1.5 text-xs font-medium rounded-lg transition-all active:scale-[0.98] ${
                  predRainState === opt.id 
                    ? "bg-blue-500/20 text-blue-400 border border-blue-500/30 shadow-sm" 
                    : "text-[#a1a1aa] hover:text-[#ededed] hover:bg-white/5 border border-transparent"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Vegetation */}
        <div className="space-y-2">
          <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
            <Leaf size={12} /> Estado de Vegetación
          </label>
          <div className="flex bg-white/[0.03] rounded-xl p-1 gap-1 border border-white/[0.05]">
            {[
              { id: "seca", label: "Seca" },
              { id: "normal", label: "Normal" },
              { id: "verde", label: "Verde" }
            ].map(opt => (
              <button
                key={opt.id}
                onClick={() => setPredVegState(opt.id as any)}
                className={`flex-1 py-1.5 text-xs font-medium rounded-lg transition-all active:scale-[0.98] ${
                  predVegState === opt.id 
                    ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 shadow-sm" 
                    : "text-[#a1a1aa] hover:text-[#ededed] hover:bg-white/5 border border-transparent"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

      </div>
    </motion.div>
  );
}
