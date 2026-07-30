"use client";

import { motion } from "motion/react";
import { ChartBar } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { capitalize } from "@/lib/ecuador_mapping";

const MONTHS = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"];

export default function HistoricalStats() {
  const { stats, histYear } = useAppStore();

  if (!stats) return null;

  return (
    <motion.div
      key="hist-stats"
      initial={{ x: 320, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: 320, opacity: 0 }}
      transition={{ type: "spring", stiffness: 200, damping: 28, delay: 0.05 }}
      className="absolute right-6 top-24 z-10 w-72 flex flex-col gap-3"
    >
      {/* Summary metrics */}
      <div className="glass rounded-2xl p-5">
        <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-4">
          Resumen {histYear}
        </p>
        <div className="grid grid-cols-3 gap-3">
          <div className="bg-white/[0.04] rounded-xl p-3 text-center">
            <p className="text-[10px] text-[#52525b] mb-1">Focos</p>
            <p className="font-mono text-sm font-semibold text-[#ededed]">
              {stats.total_incidents.toLocaleString()}
            </p>
          </div>
          <div className="bg-white/[0.04] rounded-xl p-3 text-center">
            <p className="text-[10px] text-[#52525b] mb-1">FRP Avg</p>
            <p className="font-mono text-sm font-semibold text-amber-400">
              {stats.avg_frp.toFixed(1)} MW
            </p>
          </div>
          <div className="bg-white/[0.04] rounded-xl p-3 text-center">
            <p className="text-[10px] text-[#52525b] mb-1">Pico</p>
            <p className="font-mono text-sm font-semibold text-red-400">
              {Math.round(stats.max_frp)} MW
            </p>
          </div>
        </div>
      </div>

      {/* Monthly bar chart */}
      <div className="glass rounded-2xl p-5">
        <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-4">
          <ChartBar size={10} className="inline mr-1" />Actividad mensual
        </p>
        <div className="flex items-end gap-1 h-16">
          {MONTHS.map((monthName, index) => {
            const mesNum = index + 1;
            const dataForMonth = stats.monthly?.find((x) => x.mes === mesNum);
            const total = dataForMonth ? dataForMonth.total : 0;
            const max = stats.monthly && stats.monthly.length > 0 ? Math.max(...stats.monthly.map((x) => x.total), 1) : 1;
            const pct = max > 0 ? (total / max) * 100 : 0;
            return (
              <div key={mesNum} className="flex-1 flex flex-col items-center justify-end gap-1 h-full">
                <div
                  className="w-full rounded-sm transition-all"
                  style={{
                    height: `${pct}%`,
                    minHeight: 2,
                    background:
                      pct > 75 ? "#ef4444" :
                      pct > 50 ? "#f97316" :
                      pct > 25 ? "#f59e0b" : "#10b981",
                  }}
                />
                <span className="text-[8px] font-mono text-[#52525b]">
                  {monthName}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Top cantons */}
      <div className="glass rounded-2xl p-5">
        <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-3">
          Cantones más afectados
        </p>
        <div className="space-y-2">
          {stats.top_cantones.map((c, i) => (
            <div key={c.canton} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-[9px] font-mono w-4 text-[#52525b]">#{i+1}</span>
                <span className="text-xs text-[#a1a1aa]">{capitalize(c.canton)}</span>
              </div>
              <span className="text-[10px] font-mono text-[#52525b]">{c.total} focos</span>
            </div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}
