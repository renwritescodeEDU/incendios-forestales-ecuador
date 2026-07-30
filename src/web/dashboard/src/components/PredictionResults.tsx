"use client";

import { motion } from "motion/react";
import { CheckCircle, WarningCircle } from "@phosphor-icons/react";
import { useAppStore } from "@/store/useAppStore";
import { capitalize } from "@/lib/ecuador_mapping";

const MONTHS_FULL = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"];

export default function PredictionResults() {
  const { prediction, loadingPred, predCanton, predMonth } = useAppStore();

  if (!prediction && !loadingPred) return null;

  // Derive UI info from XGBoost probability
  let riskLevel = "Bajo";
  let riskHex = "#10b981"; // emerald
  let explanation = "Condiciones poco favorables para la propagación de incendios. La vegetación presenta humedad suficiente.";
  
  if (prediction) {
    const risk = prediction.risk_percentage;
    if (risk >= 70) {
      riskLevel = "Extremo";
      riskHex = "#ef4444"; // red
      explanation = "ALERTA ROJA. Condiciones extremadamente secas y calurosas. Cualquier ignición se propagará rápidamente y será incontrolable.";
    } else if (risk >= 40) {
      riskLevel = "Alto";
      riskHex = "#f97316"; // orange
      explanation = "Alta probabilidad de incendios. El estrés térmico y la falta de lluvias generan un ambiente altamente inflamable.";
    } else if (risk >= 20) {
      riskLevel = "Moderado";
      riskHex = "#f59e0b"; // amber
      explanation = "Riesgo latente. La vegetación comienza a secarse, se recomienda precaución con quemas agrícolas.";
    }
  }

  return (
    <motion.div
      key="pred-right"
      initial={{ x: 320, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: 320, opacity: 0 }}
      transition={{ type: "spring", stiffness: 200, damping: 28, delay: 0.05 }}
      className="absolute right-6 top-24 z-10 w-80"
    >
      <div className="glass rounded-2xl p-6">
        <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-5">
          Evaluación de riesgo · XGBoost IA
        </p>

        {loadingPred && !prediction && (
          <div className="flex items-center gap-3 py-4">
            <div className="w-5 h-5 border-2 border-white/20 border-t-white/60 rounded-full animate-spin flex-shrink-0" />
            <p className="text-xs text-[#52525b]">Calculando riesgo...</p>
          </div>
        )}

        {prediction && (
          <div className="space-y-5">
            {/* Risk level */}
            <div className="flex items-end justify-between">
              <div>
                <p className="text-[10px] text-[#52525b] mb-1">Nivel de riesgo</p>
                <p
                  className="text-4xl font-bold tracking-tighter leading-none"
                  style={{ color: riskHex }}
                >
                  {riskLevel}
                </p>
              </div>
              <div className="text-right">
                <p className="text-[10px] text-[#52525b] mb-1">Probabilidad</p>
                <p className="font-mono text-xl font-semibold text-[#ededed]">
                  {prediction.risk_percentage}%
                </p>
              </div>
            </div>

            {/* Severity bar */}
            <div className="space-y-1.5">
              <div className="w-full h-1.5 bg-white/[0.06] rounded-full overflow-hidden">
                <motion.div
                  className="h-full rounded-full"
                  style={{ background: riskHex }}
                  initial={{ width: 0 }}
                  animate={{
                    width: `${Math.min(100, prediction.risk_percentage)}%`,
                  }}
                  transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                />
              </div>
              <div className="flex justify-between text-[9px] font-mono text-[#52525b]">
                <span>Bajo</span><span>Moderado</span><span>Alto</span><span>Extremo</span>
              </div>
            </div>

            {/* Explanation */}
            <div
              className="p-3 rounded-xl border text-xs leading-relaxed"
              style={{
                background: `${riskHex}10`,
                borderColor: `${riskHex}25`,
                color: "#a1a1aa",
              }}
            >
              {riskLevel === "Bajo" ? (
                <CheckCircle size={12} className="inline mr-1.5" style={{ color: riskHex }} />
              ) : (
                <WarningCircle size={12} className="inline mr-1.5" style={{ color: riskHex }} />
              )}
              {explanation}
            </div>
            
            {/* Model Features details */}
            <div className="p-3 rounded-xl border border-white/[0.06] bg-white/[0.02]">
              <p className="text-[10px] font-mono tracking-wide text-[#52525b] mb-2">Variables del Entorno</p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div><span className="text-[#52525b]">Temp:</span> {prediction.details.temperature.toFixed(1)}°C</div>
                <div><span className="text-[#52525b]">Hum:</span> {prediction.details.humidity.toFixed(1)}%</div>
                <div><span className="text-[#52525b]">Viento:</span> {prediction.details.wind_speed.toFixed(1)} km/h</div>
                <div><span className="text-[#52525b]">Índice Seca:</span> {prediction.details.model_features.fuel_dryness.toFixed(0)}</div>
              </div>
            </div>

            {/* Context params */}
            <div className="grid grid-cols-2 gap-2 pt-1 border-t border-white/[0.06]">
              <div className="bg-white/[0.03] rounded-lg p-2.5">
                <p className="text-[9px] text-[#52525b] tracking-wide mb-1">Cantón</p>
                <p className="text-[11px] font-medium text-[#ededed] truncate">
                  {capitalize(predCanton?.DPA_DESCAN || "")}
                </p>
              </div>
              <div className="bg-white/[0.03] rounded-lg p-2.5">
                <p className="text-[9px] text-[#52525b] tracking-wide mb-1">Período</p>
                <p className="text-[11px] font-medium text-[#ededed]">
                  {MONTHS_FULL[predMonth - 1]}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );
}
