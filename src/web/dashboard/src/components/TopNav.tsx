"use client";

import { Fire, Clock, Lightning } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { Mode } from "@/types";

function cn(...classes: (string | false | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}

export default function TopNav() {
  const { mode, setMode } = useAppStore();

  return (
    <div className="absolute top-0 left-0 right-0 z-20 pointer-events-none">
      <div className="flex items-center justify-between px-6 py-4 pointer-events-auto">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-orange-500/20 border border-orange-500/30 flex items-center justify-center">
            <Fire weight="fill" size={16} className="text-orange-500" />
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tighter text-white leading-none">
              Ecuador FireRisk
            </h1>
            <p className="text-[10px] text-[#52525b] font-mono tracking-wider mt-0.5">
              Sistema de monitoreo IA (XGBoost)
            </p>
          </div>
        </div>

        {/* Mode Tabs */}
        <div className="glass rounded-xl p-1 flex gap-1">
          {(["historical", "prediction"] as Mode[]).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={cn(
                "flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium transition-all duration-200",
                mode === m
                  ? "tab-active"
                  : "text-[#52525b] hover:text-[#a1a1aa]"
              )}
            >
              {m === "historical" ? (
                <><Clock size={13} /> Datos Históricos</>
              ) : (
                <><Lightning size={13} /> Predicción IA</>
              )}
            </button>
          ))}
        </div>

        {/* Live indicator */}
        <div className="glass rounded-xl px-4 py-2 flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[10px] font-mono text-[#52525b] tracking-wider">
            Sistema activo
          </span>
        </div>
      </div>
    </div>
  );
}
