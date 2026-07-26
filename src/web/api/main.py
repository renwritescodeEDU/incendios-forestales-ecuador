import sys
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
FIRES_PATH = BASE_DIR / "data" / "dataset_incendios_final.csv"
WEATHER_PATH = BASE_DIR / "data" / "weather_cache_2018_2024.csv"

app = FastAPI(title="Ecuador FireRisk API", version="3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Carga pesada al iniciar ──────────────────────────────────────────────────
print("Cargando datasets históricos...")

df_full = pd.read_csv(FIRES_PATH, sep=";", decimal=",", low_memory=False)
df_full["ACQ_DATE"] = pd.to_datetime(df_full["ACQ_DATE"])
df_full["MES"] = df_full["ACQ_DATE"].dt.month

weather_df = pd.read_csv(WEATHER_PATH)
weather_df["ACQ_DATE"] = pd.to_datetime(weather_df["ACQ_DATE"])
weather_df["MES"] = weather_df["ACQ_DATE"].dt.month

# Índice de riesgo base por cantón (historial real 2018-2024)
_cs = df_full.groupby("DPA_DESCAN").agg(
    total_fires=("FRP", "count"),
    avg_frp=("FRP", "mean"),
    max_frp=("FRP", "max"),
).reset_index()
for col in ["total_fires", "avg_frp", "max_frp"]:
    mn, mx = _cs[col].min(), _cs[col].max()
    _cs[f"{col}_norm"] = ((_cs[col] - mn) / (mx - mn)) if mx > mn else 0.0
_cs["base_risk"] = (
    _cs["total_fires_norm"] * 0.4 +
    _cs["avg_frp_norm"]     * 0.3 +
    _cs["max_frp_norm"]     * 0.3
)
CANTON_RISK: dict[str, float] = (
    _cs.set_index("DPA_DESCAN")["base_risk"].round(6).to_dict()
)

# Estacionalidad mensual de Ecuador (picos de incendios por mes)
_monthly = df_full.groupby("MES")["FRP"].count()
_m_min, _m_max = _monthly.min(), _monthly.max()
_monthly_norm = (_monthly - _m_min) / (_m_max - _m_min) if _m_max > _m_min else (_monthly * 0.0)
MONTHLY_RISK: dict[int, float] = _monthly_norm.round(4).to_dict()

# Centroides de cantones
canton_centroids = (
    df_full.groupby("DPA_DESCAN")
    .agg(lat=("LATITUDE", "mean"), lon=("LONGITUDE", "mean"),
         incidents=("FRP", "count"), avg_frp=("FRP", "mean"))
    .reset_index()
    .sort_values("DPA_DESCAN")
)

print(f"Listo. {len(df_full):,} registros y {len(canton_centroids)} cantones.")

# Cargar catálogo de cantones (altitud, región, zona climática)
CATALOG_PATH = BASE_DIR / "data" / "canton_catalog.csv"
canton_catalog = pd.read_csv(CATALOG_PATH)
canton_catalog_dict = canton_catalog.set_index("DPA_DESCAN").to_dict("index")

# Estacionalidad climática (promedios por cantón y mes)
canton_weather = weather_df.groupby(["DPA_DESCAN", "MES"]).agg({
    "temp_max": "mean",
    "humidity_min": "mean",
    "wind_speed": "mean"
}).reset_index()

# Promedio de temperatura por cantón (para anomalía)
canton_temp_avg = weather_df.groupby("DPA_DESCAN")["temp_max"].mean().to_dict()

# Región risk code mapping (must match 02_build_dataset.py)
REGION_RISK_CODE = {
    'Galapagos': 6, 'Costa': 5, 'Amazonia Baja': 4,
    'Estribaciones': 3, 'Amazonia Alta': 2,
    'Sierra Media': 1, 'Sierra Alta': 0
}

# ── Helpers ──────────────────────────────────────────────────────────────────
def predict_risk_with_ml(
    canton: str, lat: float, lon: float, precipitation: float, ndvi: float, mes: int, temperature_anomaly: float
) -> tuple:
    canton_upper = canton.upper()
    
    # Get canton info from catalog
    cat = canton_catalog_dict.get(canton_upper, {})
    altitud = cat.get("altitud", 500)
    region = cat.get("region", "Costa")
    fire_rate_annual = cat.get("fire_rate_annual", 0)
    total_fires = cat.get("total_fires", 0)
    
    # Fire rate normalized (same as training)
    max_fire_rate = canton_catalog["fire_rate_annual"].max()
    fire_rate_norm = fire_rate_annual / max_fire_rate if max_fire_rate > 0 else 0
    
    # Get weather for this canton and month
    weather = canton_weather[
        (canton_weather["DPA_DESCAN"] == canton_upper) & (canton_weather["MES"] == mes)
    ]
    temp = weather["temp_max"].values[0] if not weather.empty else 28.0
    temp += temperature_anomaly  # Aplicar anomalía térmica
    
    hum = weather["humidity_min"].values[0] if not weather.empty else 60.0
    
    # ── Acoplar variables climáticas a los controles del usuario ──
    # Si el usuario selecciona "Seco", la humedad debe bajar. Si "Fuerte", sube.
    if precipitation < 2:
        hum = max(20.0, hum - 25.0)
    elif precipitation > 15:
        hum = min(99.0, hum + 15.0)
        
    wind = weather["wind_speed"].values[0] if not weather.empty else 10.0
    # Olas de calor suelen traer más viento (acople heurístico)
    if temperature_anomaly > 0:
        wind += temperature_anomaly * 1.5
        
    hum = hum if hum > 0 else 1.0
    
    # ── 1. Componente Climático (Fire Weather Index simplificado) ──
    # weather_risk: crece con temp y viento, baja con humedad. 
    # Umbral bajado a 5.0 para que los controles tengan un impacto visual claro.
    weather_risk = (temp * wind) / hum
    norm_weather = min(1.0, weather_risk / 5.0)
    
    # ── 2. Componente de Combustible (Vegetación seca) ──
    # El frontend manda NDVI en escala 0-10000 (ej. 3500 para vegetación seca).
    # Normalizamos a 0-1.
    ndvi_norm = ndvi / 10000.0 if ndvi > 100 else ndvi
    
    # Vegetación seca (NDVI bajo) = Mayor riesgo.
    dryness_factor = max(0.0, 1.0 - ndvi_norm)
    
    # fuel_dryness: Vegetación seca sin lluvia es muy peligroso.
    fuel_dryness = dryness_factor / (precipitation + 1.0)
    norm_fuel = min(1.0, fuel_dryness / 0.5)
    
    # Riesgo Climático puro (60% Clima, 40% Vegetación)
    climate_risk_score = (norm_weather * 0.6) + (norm_fuel * 0.4)
    ml_risk = climate_risk_score * 100.0
    
    # ── 3. Componente Base Histórica ──
    base_risk = CANTON_RISK.get(canton_upper, 0.0) * 100.0
    
    # Final risk: 75% Condiciones actuales (Clima) + 25% Histórico (Base)
    final_risk = (ml_risk * 0.75) + (base_risk * 0.25)
    
    # Pequeño bonus de estacionalidad
    mes_risk = MONTHLY_RISK.get(mes, 0.0) * 10.0
    final_risk += mes_risk
    
    index = min(100.0, final_risk)
    
    return (float(round(index, 2)), float(temp), float(wind), float(hum),
            float(altitud), region, int(total_fires))


def index_to_risk(idx: float, canton: str, precipitation: float,
                  ndvi: float, mes: int, temp: float, wind: float,
                  altitud: float, region: str, total_fires: int) -> dict:
    month_names = ["","enero","febrero","marzo","abril","mayo","junio",
                   "julio","agosto","septiembre","octubre","noviembre","diciembre"]
    mes_str = month_names[mes] if 1 <= mes <= 12 else "dicho mes"
    canton_fmt = canton.title()
    
    # ── Contextual temperature description ──
    # What counts as "hot" depends on the region
    if region in ("Sierra Alta",):
        temp_descriptor = "elevadas para la sierra" if temp > 14 else "normales"
        if temp > 18: temp_descriptor = "inusualmente altas para la sierra"
    elif region in ("Sierra Media",):
        temp_descriptor = "elevadas" if temp > 20 else "normales"
        if temp > 25: temp_descriptor = "inusualmente altas"
    elif region in ("Costa", "Galapagos"):
        temp_descriptor = "elevadas" if temp > 32 else "normales"
        if temp > 35: temp_descriptor = "extremadamente altas"
        if temp < 25: temp_descriptor = "frescas para la costa"
    else:  # Amazonia, Estribaciones
        temp_descriptor = "elevadas" if temp > 30 else "normales"
        if temp > 33: temp_descriptor = "extremas"
    
    # ── Contextual precipitation description ──
    if precipitation < 2:
        precip_desc = "condiciones secas"
    elif precipitation < 10:
        precip_desc = "lluvias ligeras"
    elif precipitation < 30:
        precip_desc = "lluvias moderadas"
    else:
        precip_desc = "lluvias abundantes"
    
    # ── Historical context ──
    if total_fires == 0:
        hist_context = f"{canton_fmt} no tiene historial significativo de incendios forestales"
    elif total_fires < 100:
        hist_context = f"{canton_fmt} registra un historial bajo de incendios ({total_fires} focos en 7 años)"
    elif total_fires < 1000:
        hist_context = f"{canton_fmt} tiene un historial moderado ({total_fires:,} focos en 7 años)"
    else:
        hist_context = f"{canton_fmt} es una zona de alto riesgo histórico ({total_fires:,} focos en 7 años)"
    
    # ── Build explanation by risk level ──
    if idx < 25:
        level, color = "Bajo", "emerald"
        exp = (
            f"Riesgo {idx:.0f}/100. {hist_context}. "
            f"Con temperaturas {temp_descriptor} de {temp:.1f}°C a {altitud:.0f} m.s.n.m., "
            f"{precip_desc} ({precipitation:.1f} mm) y vientos de {wind:.1f} km/h en {mes_str}, "
            f"el modelo no detecta condiciones propicias para ignición."
        )
    elif idx < 50:
        level, color = "Moderado", "amber"
        exp = (
            f"Riesgo moderado {idx:.0f}/100. {hist_context}. "
            f"Las temperaturas {temp_descriptor} ({temp:.1f}°C) combinadas con "
            f"{precip_desc} ({precipitation:.1f} mm) y biomasa ({ndvi:,} NDVI) en {mes_str} "
            f"generan condiciones que requieren vigilancia en la zona de {canton_fmt}."
        )
    elif idx < 75:
        level, color = "Alto", "orange"
        exp = (
            f"Alerta de riesgo alto {idx:.0f}/100. {hist_context}. "
            f"Temperaturas {temp_descriptor} ({temp:.1f}°C) con vientos de {wind:.1f} km/h "
            f"y {precip_desc} ({precipitation:.1f} mm) sobre vegetación ({ndvi:,} NDVI) "
            f"configuran un escenario de riesgo elevado en {mes_str}."
        )
    else:
        level, color = "Extremo", "red"
        exp = (
            f"⚠ Peligro extremo {idx:.0f}/100. {hist_context}. "
            f"Temperaturas {temp_descriptor} ({temp:.1f}°C), vientos de {wind:.1f} km/h "
            f"y {precip_desc} ({precipitation:.1f} mm) en {mes_str} "
            f"crean condiciones críticas para la propagación del fuego en {canton_fmt}."
        )

    return {"danger_index": idx, "risk_level": level,
            "risk_color": color, "explanation": exp}


# ── Modelos Pydantic ──────────────────────────────────────────────────────────
class PredictionInput(BaseModel):
    latitude: float
    longitude: float
    precipitation: float
    ndvi: float
    mes: int
    canton: str
    temperature_anomaly: float = 0.0


# ── Endpoints ─────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "active", "version": "3.0"}


@app.get("/cantones")
def get_cantones():
    return canton_centroids.to_dict(orient="records")


@app.get("/years")
def get_years():
    return sorted(df_full["ANIO_REAL"].unique().tolist())


@app.get("/historical")
def get_historical(
    year: Optional[int] = Query(None),
    canton: Optional[str] = Query(None),
    limit: int = Query(2000, le=5000),
):
    # Evitar .copy() del dataset entero por rendimiento
    subset = df_full
    if year:
        subset = subset[subset["ANIO_REAL"] == year]
    if canton and canton != "TODOS":
        subset = subset[subset["DPA_DESCAN"] == canton]

    if len(subset) > limit:
        # random_state dinámico para no congelar la muestra
        subset = subset.sample(n=limit)

    cols = ["ACQ_DATE", "DPA_DESCAN", "LATITUDE", "LONGITUDE", "FRP",
            "BRIGHTNESS", "precipitation", "NDVI", "CONFIDENCE", "DAYNIGHT", "ANIO_REAL"]
    subset = subset[cols].copy()
    subset["ACQ_DATE"] = subset["ACQ_DATE"].astype(str)
    return subset.to_dict(orient="records")


@app.get("/stats")
def get_stats(year: Optional[int] = Query(None)):
    subset = df_full if not year else df_full[df_full["ANIO_REAL"] == year]
    monthly = subset.groupby("MES")["FRP"].count().reset_index()
    monthly.columns = ["mes", "total"]
    top_cantones = (
        subset.groupby("DPA_DESCAN")["FRP"]
        .agg(["count", "mean"]).reset_index()
        .rename(columns={"count": "total", "mean": "frp_avg", "DPA_DESCAN": "canton"})
        .sort_values("total", ascending=False).head(5)
    )
    return {
        "total_incidents": int(len(subset)),
        "avg_frp": round(float(subset["FRP"].mean()), 2),
        "max_frp": round(float(subset["FRP"].max()), 2),
        "monthly": monthly.to_dict(orient="records"),
        "top_cantones": top_cantones.to_dict(orient="records"),
    }


@app.post("/predict")
def predict_fire_risk(req: PredictionInput):
    idx, temp, wind, hum, altitud, region, total_fires = predict_risk_with_ml(
        req.canton, req.latitude, req.longitude, req.precipitation, req.ndvi, req.mes, req.temperature_anomaly
    )
    return index_to_risk(
        idx, req.canton, req.precipitation, req.ndvi, req.mes,
        temp, wind, altitud, region, total_fires
    )
