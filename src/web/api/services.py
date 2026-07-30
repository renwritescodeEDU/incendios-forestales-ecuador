import pandas as pd
import joblib
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DATA_DIR = BASE_DIR / "data"

df_full = None
weather_df = None
canton_features = {}
canton_centroids = []
canton_weather = None
model = None

CANTON_TO_PROVINCE = {
    "CUENCA": "Azuay", "GIRON": "Azuay", "GUALACEO": "Azuay", "NABON": "Azuay", "PAUTE": "Azuay", 
    "PUCARA": "Azuay", "SAN FERNANDO": "Azuay", "SANTA ISABEL": "Azuay", "SIGSIG": "Azuay", 
    "OÑA": "Azuay", "CHORDELEG": "Azuay", "EL PAN": "Azuay", "SEVILLA DE ORO": "Azuay", "GUACHAPALA": "Azuay", "CAMILO PONCE ENRIQUEZ": "Azuay",
    "GUARANDA": "Bolívar", "CHILLANES": "Bolívar", "CHIMBO": "Bolívar", "ECHEANDIA": "Bolívar", "SAN MIGUEL": "Bolívar", "CALUMA": "Bolívar", "LAS NAVES": "Bolívar",
    "AZOGUES": "Cañar", "BIBLIAN": "Cañar", "CAÑAR": "Cañar", "LA TRONCAL": "Cañar", "EL TAMBO": "Cañar", "DELEG": "Cañar", "SUSCAL": "Cañar",
    "TULCAN": "Carchi", "BOLIVAR": "Carchi", "ESPEJO": "Carchi", "MIRA": "Carchi", "MONTUFAR": "Carchi", "SAN PEDRO DE HUACA": "Carchi",
    "LATACUNGA": "Cotopaxi", "LA MANA": "Cotopaxi", "PANGUA": "Cotopaxi", "PUJILI": "Cotopaxi", "SALCEDO": "Cotopaxi", "SAQUISILI": "Cotopaxi", "SIGCHOS": "Cotopaxi",
    "RIOBAMBA": "Chimborazo", "ALAUSI": "Chimborazo", "COLTA": "Chimborazo", "CHAMBO": "Chimborazo", "CHUNCHI": "Chimborazo", "GUAMOTE": "Chimborazo", "GUANO": "Chimborazo", "PALLATANGA": "Chimborazo", "PENIPE": "Chimborazo", "CUMANDA": "Chimborazo",
    "MACHALA": "El Oro", "ARENILLAS": "El Oro", "ATAHUALPA": "El Oro", "BALSAS": "El Oro", "CHILLA": "El Oro", "EL GUABO": "El Oro", "HUAQUILLAS": "El Oro", "MARCABELI": "El Oro", "PASAJE": "El Oro", "PIÑAS": "El Oro", "PORTOVELO": "El Oro", "SANTA ROSA": "El Oro", "ZARUMA": "El Oro", "LAS LAJAS": "El Oro",
    "ESMERALDAS": "Esmeraldas", "ELOY ALFARO": "Esmeraldas", "MUISNE": "Esmeraldas", "QUININDE": "Esmeraldas", "SAN LORENZO": "Esmeraldas", "ATACAMES": "Esmeraldas", "RIOVERDE": "Esmeraldas", "LA CONCORDIA": "Santo Domingo",
    "GUAYAQUIL": "Guayas", "ALFREDO BAQUERIZO MORENO": "Guayas", "BALAO": "Guayas", "BALZAR": "Guayas", "COLIMES": "Guayas", "DAULE": "Guayas", "DURAN": "Guayas", "EMPALME": "Guayas", "EL TRIUNFO": "Guayas", "MILAGRO": "Guayas", "NARANJAL": "Guayas", "NARANJITO": "Guayas", "PALESTINA": "Guayas", "PEDRO CARBO": "Guayas", "SAMBORONDON": "Guayas", "SANTA LUCIA": "Guayas", "SALITRE": "Guayas", "SAN JACINTO DE YAGUACHI": "Guayas", "PLAYAS": "Guayas", "SIMON BOLIVAR": "Guayas", "CRNEL. MARCELINO MARIDUEÑA": "Guayas", "LOMAS DE SARGENTILLO": "Guayas", "NOBOL": "Guayas", "ISIDRO AYORA": "Guayas", "GNRAL. ANTONIO ELIZALDE": "Guayas",
    "IBARRA": "Imbabura", "ANTONIO ANTE": "Imbabura", "COTACACHI": "Imbabura", "OTAVALO": "Imbabura", "PIMAMPIRO": "Imbabura", "SAN MIGUEL DE URCUQUI": "Imbabura",
    "LOJA": "Loja", "CALVAS": "Loja", "CATAMAYO": "Loja", "CELICA": "Loja", "CHAGUARPAMBA": "Loja", "ESPINDOLA": "Loja", "GONZANAMA": "Loja", "MACARA": "Loja", "PALTAS": "Loja", "PUYANGO": "Loja", "SARAGURO": "Loja", "SOZORANGA": "Loja", "ZAPOTILLO": "Loja", "PINDAL": "Loja", "QUILANGA": "Loja", "OLMEDO": "Loja",
    "BABAHOYO": "Los Ríos", "BABA": "Los Ríos", "MONTALVO": "Los Ríos", "PUEBLOVIEJO": "Los Ríos", "QUEVEDO": "Los Ríos", "URDANETA": "Los Ríos", "VENTANAS": "Los Ríos", "VINCES": "Los Ríos", "PALENQUE": "Los Ríos", "BUENA FE": "Los Ríos", "VALENCIA": "Los Ríos", "MOCACHE": "Los Ríos", "QUINSALOMA": "Los Ríos",
    "PORTOVIEJO": "Manabí", "BOLIVAR_MANABI": "Manabí", "CHONE": "Manabí", "EL CARMEN": "Manabí", "FLAVIO ALFARO": "Manabí", "JIPIJAPA": "Manabí", "JUNIN": "Manabí", "MANTA": "Manabí", "MONTECRISTI": "Manabí", "PAJAN": "Manabí", "PICHINCHA_MANABI": "Manabí", "ROCAFUERTE": "Manabí", "SANTA ANA": "Manabí", "SUCRE": "Manabí", "TOSAGUA": "Manabí", "24 DE MAYO": "Manabí", "PEDERNALES": "Manabí", "OLMEDO_MANABI": "Manabí", "PUERTO LOPEZ": "Manabí", "JAMA": "Manabí", "JARAMIJO": "Manabí", "SAN VICENTE": "Manabí",
    "MORONA": "Morona Santiago", "GUALAQUIZA": "Morona Santiago", "LIMON INDANZA": "Morona Santiago", "PALORA": "Morona Santiago", "SANTIAGO": "Morona Santiago", "SUCUA": "Morona Santiago", "HUAMBOYA": "Morona Santiago", "SAN JUAN BOSCO": "Morona Santiago", "TAISHA": "Morona Santiago", "LOGROÑO": "Morona Santiago", "PABLO SEXTO": "Morona Santiago", "TIWINTZA": "Morona Santiago",
    "TENA": "Napo", "ARCHIDONA": "Napo", "EL CHACO": "Napo", "QUIJOS": "Napo", "CARLOS JULIO AROSEMENA TOLA": "Napo",
    "PASTAZA": "Pastaza", "MERA": "Pastaza", "SANTA CLARA": "Pastaza", "ARAJUNO": "Pastaza",
    "QUITO": "Pichincha", "CAYAMBE": "Pichincha", "MEJIA": "Pichincha", "PEDRO MONCAYO": "Pichincha", "RUMIÑAHUI": "Pichincha", "SAN MIGUEL DE LOS BANCOS": "Pichincha", "PEDRO VICENTE MALDONADO": "Pichincha", "PUERTO QUITO": "Pichincha",
    "AMBATO": "Tungurahua", "BAÑOS DE AGUA SANTA": "Tungurahua", "CEVALLOS": "Tungurahua", "MOCHA": "Tungurahua", "PATATE": "Tungurahua", "QUERO": "Tungurahua", "SAN PEDRO DE PELILEO": "Tungurahua", "SANTIAGO DE PILLARO": "Tungurahua", "TISALEO": "Tungurahua",
    "ZAMORA": "Zamora Chinchipe", "CHINCHIPE": "Zamora Chinchipe", "NANGARITZA": "Zamora Chinchipe", "YACUAMBI": "Zamora Chinchipe", "YANTZAZA": "Zamora Chinchipe", "EL PANGUI": "Zamora Chinchipe", "CENTINELA DEL CONDOR": "Zamora Chinchipe", "PALANDA": "Zamora Chinchipe", "PAQUISHA": "Zamora Chinchipe",
    "SAN CRISTOBAL": "Galápagos", "ISABELA": "Galápagos", "SANTA CRUZ": "Galápagos",
    "LAGO AGRIO": "Sucumbíos", "GONZALO PIZARRO": "Sucumbíos", "PUTUMAYO": "Sucumbíos", "SHUSHUFINDI": "Sucumbíos", "SUCUMBIOS": "Sucumbíos", "CASCALES": "Sucumbíos", "CUYABENO": "Sucumbíos",
    "ORELLANA": "Orellana", "AGUARICO": "Orellana", "LA JOYA DE LOS SACHAS": "Orellana", "LORETO": "Orellana",
    "SANTO DOMINGO": "Santo Domingo de los Tsáchilas",
    "SANTA ELENA": "Santa Elena", "LA LIBERTAD": "Santa Elena", "SALINAS": "Santa Elena",
}

def init_services():
    global df_full, weather_df, canton_features, canton_centroids, canton_weather, model
    
    print("Cargando Modelo ML...")
    model_path = BASE_DIR / "src" / "model" / "risk_model.joblib"
    model = joblib.load(model_path)
    
    print("Cargando Canton Features JSON...")
    with open(DATA_DIR / "canton_features.json", "r") as f:
        canton_features = json.load(f)
        
    print("Cargando Datasets Históricos CSV...")
    df_full = pd.read_csv(DATA_DIR / "dataset_incendios_final.csv", sep=";", decimal=",", low_memory=False)
    df_full["ACQ_DATE"] = pd.to_datetime(df_full["ACQ_DATE"])
    df_full["MES"] = df_full["ACQ_DATE"].dt.month
    
    weather_df = pd.read_csv(DATA_DIR / "weather_cache_2018_2024.csv")
    weather_df["ACQ_DATE"] = pd.to_datetime(weather_df["ACQ_DATE"])
    weather_df["MES"] = weather_df["ACQ_DATE"].dt.month
    
    print("Pre-calculando datos cacheados...")
    canton_centroids_df = (
        df_full.groupby("DPA_DESCAN")
        .agg(lat=("LATITUDE", "mean"), lon=("LONGITUDE", "mean"),
             incidents=("FRP", "count"), avg_frp=("FRP", "mean"))
        .reset_index()
        .sort_values("DPA_DESCAN")
    )
    # Fill NaN values carefully
    canton_centroids_df = canton_centroids_df.fillna(0)
    canton_centroids = canton_centroids_df.to_dict(orient="records")
    
    canton_weather = weather_df.groupby(["DPA_DESCAN", "MES"]).agg({
        "temp_max": "mean",
        "humidity_min": "mean",
        "wind_speed": "mean"
    }).reset_index()
    print("Servicios inicializados correctamente.")

def get_cantones():
    return canton_centroids

def get_historical_data(year=None, province=None, canton=None, limit=3000):
    if df_full is None:
        return []
    
    df_filter = df_full
    if year:
        df_filter = df_filter[df_filter["ACQ_DATE"].dt.year == int(year)]
    if province:
        prov_cantones = [c for c, p in CANTON_TO_PROVINCE.items() if p.upper() == province.upper()]
        df_filter = df_filter[df_filter["DPA_DESCAN"].isin(prov_cantones)]
    if canton:
        df_filter = df_filter[df_filter["DPA_DESCAN"].str.upper() == canton.upper()]
        
    if len(df_filter) > limit:
        sampled = df_filter.sample(limit, random_state=42)
    else:
        sampled = df_filter
        
    # Replace NaNs with None for JSON serialization
    sampled = sampled.where(pd.notnull(sampled), None)
    
    # Convert dates to string so JSON serialize works perfectly
    sampled = sampled.copy()
    sampled["ACQ_DATE"] = sampled["ACQ_DATE"].astype(str)
    
    return sampled.to_dict(orient="records")

def get_stats(year=None, province=None, canton=None):
    if df_full is None:
        return {"total_incidents": 0, "avg_frp": 0, "max_frp": 0, "monthly": [], "top_cantones": []}
    
    df_filter = df_full
    if year:
        df_filter = df_filter[df_filter["ACQ_DATE"].dt.year == int(year)]
    if province:
        prov_cantones = [c for c, p in CANTON_TO_PROVINCE.items() if p.upper() == province.upper()]
        df_filter = df_filter[df_filter["DPA_DESCAN"].isin(prov_cantones)]
    if canton:
        df_filter = df_filter[df_filter["DPA_DESCAN"].str.upper() == canton.upper()]
        
    total_incidents = len(df_filter)
    avg_frp = df_filter["FRP"].mean() if total_incidents > 0 else 0
    max_frp = df_filter["FRP"].max() if total_incidents > 0 else 0
    
    # Monthly
    monthly = []
    if total_incidents > 0:
        monthly_df = df_filter.groupby("MES").size().reset_index(name="total")
        monthly_df = monthly_df.rename(columns={"MES": "mes"})
        monthly = monthly_df.to_dict(orient="records")
        
    # Top cantones
    top_cantones = []
    if total_incidents > 0:
        top_df = df_filter.groupby("DPA_DESCAN").agg(
            total=("FRP", "count"),
            frp_avg=("FRP", "mean")
        ).reset_index().sort_values("total", ascending=False).head(5)
        top_df = top_df.rename(columns={"DPA_DESCAN": "canton"})
        top_cantones = top_df.to_dict(orient="records")
    
    return {
        "total_incidents": total_incidents,
        "avg_frp": round(float(avg_frp), 2) if not pd.isna(avg_frp) else 0,
        "max_frp": round(float(max_frp), 2) if not pd.isna(max_frp) else 0,
        "monthly": monthly,
        "top_cantones": top_cantones
    }

def predict_fire_risk(canton: str, precipitation: float, ndvi: float, mes: int, temperature_anomaly: float):
    canton_upper = canton.upper()
    
    c_feat = canton_features.get(canton_upper, {
        "altitud": 500.0,
        "fire_rate_norm": 0.0,
        "region_code": 3.0,
        "canton_avg_temp": 25.0
    })
    
    weather = canton_weather[
        (canton_weather["DPA_DESCAN"] == canton_upper) & (canton_weather["MES"] == mes)
    ]
    if not weather.empty:
        temp_max_baseline = weather["temp_max"].values[0]
        humidity_min = weather["humidity_min"].values[0]
        wind_speed = weather["wind_speed"].values[0]
    else:
        temp_max_baseline = 28.0
        humidity_min = 60.0
        wind_speed = 10.0
        
    # Aplicar anomalía del usuario
    temp_max = temp_max_baseline + temperature_anomaly
    if precipitation < 2:
        humidity_min = max(10.0, humidity_min - 25.0)
    elif precipitation > 15:
        humidity_min = min(99.0, humidity_min + 15.0)
        
    if temperature_anomaly > 0:
        wind_speed += temperature_anomaly * 1.5
        
    humidity_min = max(1.0, humidity_min)
    
    # Feature Engineering para XGBoost
    weather_risk_index = (temp_max * wind_speed) / humidity_min
    fuel_dryness = (10000.0 - ndvi) / (precipitation + 1.0)
    temp_anomaly = temp_max - c_feat["canton_avg_temp"]
    
    input_df = pd.DataFrame([{
        'precipitation': precipitation,
        'avg_ndvi': ndvi,
        'temp_max': temp_max,
        'humidity_min': humidity_min,
        'wind_speed': wind_speed,
        'weather_risk_index': weather_risk_index,
        'fuel_dryness': fuel_dryness,
        'altitud': c_feat["altitud"],
        'temp_anomaly': temp_anomaly,
        'region_code': c_feat["region_code"],
        'mes': mes,
        'fire_rate_norm': c_feat["fire_rate_norm"]
    }])
    
    # Inferencia ML
    risk_prob = model.predict_proba(input_df)[0, 1]
    
    return {
        "canton": canton_upper,
        "risk_percentage": round(risk_prob * 100, 2),
        "details": {
            "temperature": round(temp_max, 1),
            "humidity": round(humidity_min, 1),
            "wind_speed": round(wind_speed, 1),
            "model_features": {
                "weather_risk_index": round(weather_risk_index, 2),
                "fuel_dryness": round(fuel_dryness, 2),
                "fire_rate_norm": round(c_feat["fire_rate_norm"], 3)
            }
        }
    }
