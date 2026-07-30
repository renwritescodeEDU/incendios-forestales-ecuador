"use client";

import { motion } from "motion/react";
import { Calendar, MapPin, ArrowRight } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { PROVINCES_LIST, capitalize } from "@/lib/ecuador_mapping";

const YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024];

export default function HistoricalControls() {
  const {
    histYear, setHistYear,
    histProvince, setHistProvince,
    histCanton, setHistCanton,
    loadingHist, loadHistorical,
    getFilteredHistCantons
  } = useAppStore();

  const filteredCantons = getFilteredHistCantons();

  return (
    <motion.div
      key="hist-left"
      initial={{ x: -320, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: -320, opacity: 0 }}
      transition={{ type: "spring", stiffness: 200, damping: 28 }}
      className="absolute left-6 top-24 bottom-6 z-10 w-72 flex flex-col gap-3"
    >
      <div className="glass rounded-3xl p-6 flex flex-col gap-6">
        <div>
          <h2 className="text-xs font-mono tracking-wide text-[#52525b] mb-3">
            Filtros Históricos
          </h2>

          <div className="space-y-2 mb-5">
            <label className="flex items-center justify-between text-xs text-[#a1a1aa]">
              <span className="flex items-center gap-1.5"><Calendar size={12} /> Año</span>
              <span className="font-mono text-[#ededed]">{histYear}</span>
            </label>
            <input
              type="range"
              min={2018} max={2024} step={1}
              value={histYear}
              onChange={(e) => setHistYear(Number(e.target.value))}
            />
            <div className="flex justify-between text-[9px] font-mono text-[#52525b]">
              {YEARS.map((y) => (
                <span key={y} className={histYear === y ? "text-[#ededed]" : ""}>{y}</span>
              ))}
            </div>
          </div>

          <div className="space-y-2 mb-4">
            <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
              <MapPin size={12} /> Provincia
            </label>
            <select
              value={histProvince}
              onChange={(e) => {
                setHistProvince(e.target.value);
                setHistCanton("TODOS");
              }}
              className="w-full bg-white/[0.02] hover:bg-white/[0.04] border border-white/[0.05] rounded-xl px-3 py-2.5 text-xs text-[#ededed] outline-none focus:border-white/20 transition-all cursor-pointer"
            >
              <option value="TODAS" className="bg-[#0c0c0c]">Todas las provincias</option>
              {PROVINCES_LIST.map((p) => (
                <option key={p} value={p} className="bg-[#0c0c0c]">{p}</option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <label className="flex items-center gap-1.5 text-xs text-[#a1a1aa]">
              <MapPin size={12} /> Cantón
            </label>
            <select
              value={histCanton}
              onChange={(e) => setHistCanton(e.target.value)}
              className="w-full bg-white/[0.02] hover:bg-white/[0.04] border border-white/[0.05] rounded-xl px-3 py-2.5 text-xs text-[#ededed] outline-none focus:border-white/20 transition-all cursor-pointer"
            >
              <option value="TODOS" className="bg-[#0c0c0c]">Todos los cantones</option>
              {filteredCantons.map((c) => (
                <option key={c.DPA_DESCAN} value={c.DPA_DESCAN} className="bg-[#0c0c0c]">
                  {capitalize(c.DPA_DESCAN)}
                </option>
              ))}
            </select>
          </div>
        </div>

        <button
          onClick={loadHistorical}
          disabled={loadingHist}
          className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.08] text-xs font-medium text-[#ededed] transition-all active:scale-[0.98] disabled:opacity-50"
        >
          {loadingHist ? (
            <span className="w-3.5 h-3.5 border border-white/30 border-t-white/80 rounded-full animate-spin" />
          ) : (
            <ArrowRight size={13} />
          )}
          {loadingHist ? "Cargando..." : "Aplicar Filtros"}
        </button>
      </div>

      <div className="glass rounded-2xl px-5 py-4">
        <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-3">
          Intensidad (FRP)
        </p>
        <div className="space-y-2">
          {[
            { color: "#10b981", label: "Bajo", range: "< 10 MW" },
            { color: "#f59e0b", label: "Moderado", range: "10–40 MW" },
            { color: "#f97316", label: "Alto", range: "40–120 MW" },
            { color: "#ef4444", label: "Extremo", range: "> 120 MW" },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: item.color }} />
                <span className="text-xs text-[#a1a1aa]">{item.label}</span>
              </div>
              <span className="text-[10px] font-mono text-[#52525b]">{item.range}</span>
            </div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}
