# Prediction Controls Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar las variables crudas en el frontend de predicción por controles cualitativos (anomalía de temperatura, estados de lluvia y vegetación).

**Architecture:** El frontend usará una barra de temperatura (anomalía de -3 a +5), botones de lluvia (seco, ligero, fuerte) y botones de vegetación (seca, normal, verde). Estos se traducirán a valores crudos (`precipitation`, `ndvi`) en el frontend, y el backend recibirá `temperature_anomaly` que sumará a la temperatura base del cantón.

**Tech Stack:** FastAPI (Python), Next.js (React/TypeScript).

## Global Constraints

- Backend debe correr en `uvicorn` (FastAPI).
- El frontend usa TailwindCSS para estilos.
- No se deben alterar los datos históricos, solo la pestaña "prediction".

---

### Task 1: Actualizar Pydantic y Endpoint en Backend

**Files:**
- Modify: `src/web/api/main.py`

**Interfaces:**
- Consumes: JSON de `POST /predict`
- Produces: JSON con la respuesta y recibe `temperature_anomaly`.

- [ ] **Step 1: Write the failing test**

*(Como no hay suite de pruebas, usamos un curl script)*
```bash
cat << 'EOF' > test_backend.sh
curl -X POST http://localhost:8000/predict \
-H "Content-Type: application/json" \
-d '{"latitude":-1,"longitude":-78,"precipitation":5,"ndvi":6000,"mes":8,"canton":"QUITO","temperature_anomaly":3.0}'
EOF
chmod +x test_backend.sh
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./test_backend.sh`
Expected: HTTP 422 Unprocessable Entity (porque `temperature_anomaly` no está en el modelo `PredictionInput`).

- [ ] **Step 3: Write minimal implementation**

En `src/web/api/main.py`:

Modificar `PredictionInput` para incluir `temperature_anomaly`:
```python
class PredictionInput(BaseModel):
    latitude: float
    longitude: float
    precipitation: float
    ndvi: float
    mes: int
    canton: str
    temperature_anomaly: float = 0.0
```

Modificar `predict_risk_with_ml` para aceptar `temperature_anomaly`:
```python
def predict_risk_with_ml(
    canton: str, lat: float, lon: float, precipitation: float, ndvi: float, mes: int, temperature_anomaly: float
) -> tuple:
    # ... código existente ...
    temp = weather["temp_max"].values[0] if not weather.empty else 28.0
    temp += temperature_anomaly # Aplicar anomalía
    
    hum = weather["humidity_min"].values[0] if not weather.empty else 60.0
    # ... código existente ...
```

Actualizar la llamada en `/predict`:
```python
@app.post("/predict")
def predict_fire_risk(req: PredictionInput):
    idx, temp, wind, hum, altitud, region, total_fires = predict_risk_with_ml(
        req.canton, req.latitude, req.longitude, req.precipitation, req.ndvi, req.mes, req.temperature_anomaly
    )
    return index_to_risk(
        idx, req.canton, req.precipitation, req.ndvi, req.mes,
        temp, wind, altitud, region, total_fires
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./test_backend.sh`
Expected: Respuesta HTTP 200 con la predicción válida.

- [ ] **Step 5: Commit**

```bash
git add src/web/api/main.py
git commit -m "feat(backend): add temperature_anomaly to predict endpoint"
```

---

### Task 2: Actualizar Interfaz Frontend

**Files:**
- Modify: `src/web/dashboard/src/app/page.tsx`

**Interfaces:**
- Consumes: El endpoint `/predict` actualizado.
- Produces: Interfaz de usuario con botones y sliders.

- [ ] **Step 1: Write the minimal UI state logic**

En `src/web/dashboard/src/app/page.tsx`:

Reemplazar `predPrecip` y `predNdvi` con estados descriptivos:
```typescript
  const [predTempAnomaly, setPredTempAnomaly] = useState<number>(0);
  const [predRainState, setPredRainState] = useState<"seco" | "ligero" | "fuerte">("seco");
  const [predVegState, setPredVegState] = useState<"seca" | "normal" | "verde">("normal");

  // Traductores
  const getPrecipValue = (state: string) => state === "seco" ? 0 : state === "ligero" ? 5 : 20;
  const getNeviValue = (state: string) => state === "seca" ? 3500 : state === "normal" ? 6000 : 8500;
```

Actualizar el hook que dispara la predicción (alrededor de la línea 158):
```typescript
  // Run prediction with debounce
  useEffect(() => {
    if (mode !== "prediction" || !predCanton) return;
    const t = setTimeout(async () => {
      setLoadingPred(true);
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
            temperature_anomaly: predTempAnomaly
          }),
        });
        setPrediction(await res.json());
      } catch {
        setPrediction(null);
      } finally {
        setLoadingPred(false);
      }
    }, 350);
    return () => clearTimeout(t);
  }, [mode, predCanton, predMonth, predRainState, predVegState, predTempAnomaly]);
```

- [ ] **Step 2: Render UI Controls**

Actualizar el renderizado del panel de controles (alrededor de la línea 630):

```tsx
                {/* Anomalía Térmica */}
                <div>
                  <div className="flex justify-between items-end mb-2">
                    <label className="text-xs font-semibold text-[#ededed]">Anomalía de Temperatura</label>
                    <span className="text-xs font-mono font-medium text-orange-400">
                      {predTempAnomaly > 0 ? `+${predTempAnomaly}` : predTempAnomaly}°C
                    </span>
                  </div>
                  <input
                    type="range"
                    min="-3" max="5" step="0.5"
                    value={predTempAnomaly}
                    onChange={e => setPredTempAnomaly(parseFloat(e.target.value))}
                    className="w-full accent-orange-500 bg-[#3f3f46] h-1.5 rounded-full appearance-none"
                  />
                  <div className="flex justify-between mt-1 px-1">
                    <span className="text-[9px] text-[#52525b] font-mono tracking-wide">Más frío</span>
                    <span className="text-[9px] text-[#52525b] font-mono tracking-wide">Normal</span>
                    <span className="text-[9px] text-[#52525b] font-mono tracking-wide">Ola de Calor</span>
                  </div>
                </div>

                {/* Lluvia */}
                <div>
                  <label className="text-xs font-semibold text-[#ededed] block mb-2">Precipitación Esperada</label>
                  <div className="flex bg-[#27272a] rounded-lg p-1 gap-1">
                    {[
                      { id: "seco", label: "Seco" },
                      { id: "ligero", label: "Ligero" },
                      { id: "fuerte", label: "Fuerte" }
                    ].map(opt => (
                      <button
                        key={opt.id}
                        onClick={() => setPredRainState(opt.id as any)}
                        className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-all ${
                          predRainState === opt.id 
                            ? "bg-blue-500 text-white shadow-sm" 
                            : "text-[#a1a1aa] hover:text-[#ededed] hover:bg-white/5"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Vegetación */}
                <div>
                  <label className="text-xs font-semibold text-[#ededed] block mb-2">Estado de Vegetación</label>
                  <div className="flex bg-[#27272a] rounded-lg p-1 gap-1">
                    {[
                      { id: "seca", label: "Seca" },
                      { id: "normal", label: "Normal" },
                      { id: "verde", label: "Verde" }
                    ].map(opt => (
                      <button
                        key={opt.id}
                        onClick={() => setPredVegState(opt.id as any)}
                        className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-all ${
                          predVegState === opt.id 
                            ? "bg-emerald-500 text-white shadow-sm" 
                            : "text-[#a1a1aa] hover:text-[#ededed] hover:bg-white/5"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
```

Eliminar los viejos controles de "Precipitación" y "Biomasa" y sus variables de estado (`predPrecip`, `predNdvi`).

- [ ] **Step 3: Commit**

```bash
git add src/web/dashboard/src/app/page.tsx
git commit -m "feat(frontend): replace raw sliders with intuitive categorical selectors"
```
