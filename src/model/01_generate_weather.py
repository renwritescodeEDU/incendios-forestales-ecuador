"""
Descarga de clima histórico real para Ecuador usando la API de Open-Meteo.
Reemplaza el antiguo script de clima sintético por datos meteorológicos reales.
"""
import pandas as pd
import requests
import time
from pathlib import Path
from tqdm import tqdm

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CATALOG_FILE = DATA_DIR / "canton_catalog.csv"
OUTPUT_FILE = DATA_DIR / "weather_cache_2018_2024.csv"

def fetch_weather_for_location(lat: float, lon: float, start_date="2018-01-01", end_date="2024-12-31"):
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "temperature_2m_max,relative_humidity_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": "America/Guayaquil"
    }
    
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            daily = data.get("daily", {})
            if not daily:
                return None
                
            df = pd.DataFrame({
                "ACQ_DATE": daily.get("time", []),
                "temp_max": daily.get("temperature_2m_max", []),
                "humidity_min": daily.get("relative_humidity_2m_min", []),
                "precipitation": daily.get("precipitation_sum", []),
                "wind_speed": daily.get("wind_speed_10m_max", [])
            })
            return df
        except Exception as e:
            time.sleep(2)
            if attempt == 2:
                print(f"Error extrayendo datos para {lat}, {lon}: {e}")
                return None

def main():
    print("Cargando catálogo de cantones...")
    catalog = pd.read_csv(CATALOG_FILE)
    
    # Manejo de reanudación si falla a medias
    existing_cantons = set()
    if OUTPUT_FILE.exists():
        try:
            existing_df = pd.read_csv(OUTPUT_FILE)
            existing_cantons = set(existing_df['DPA_DESCAN'].unique())
            print(f"Archivo previo encontrado con {len(existing_cantons)} cantones procesados. Reanudando...")
        except Exception:
            pass
            
    weather_list = []
    
    for _, row in tqdm(catalog.iterrows(), total=len(catalog)):
        canton = row['DPA_DESCAN']
        
        if canton in existing_cantons:
            continue
            
        # Si el cantón no tiene lat/lon en el catálogo (usando lat/lon del catálogo o centroide general)
        lat = row.get('lat')
        lon = row.get('lon')
        
        # En el formato de canton_catalog.csv se llama 'lat' y 'lon'
        if pd.isna(lat) or pd.isna(lon):
            print(f"Coordenadas inválidas para {canton}, omitiendo...")
            continue
            
        w_df = fetch_weather_for_location(lat, lon)
        
        if w_df is not None:
            w_df['DPA_DESCAN'] = canton
            weather_list.append(w_df)
            
        time.sleep(0.5) # Respetar límite de la API abierta
        
        # Guardar en lotes pequeños por si falla
        if len(weather_list) >= 10:
            batch_df = pd.concat(weather_list, ignore_index=True)
            mode = 'a' if OUTPUT_FILE.exists() else 'w'
            header = not OUTPUT_FILE.exists()
            batch_df.to_csv(OUTPUT_FILE, mode=mode, header=header, index=False)
            weather_list = []

    # Guardar último lote
    if len(weather_list) > 0:
        batch_df = pd.concat(weather_list, ignore_index=True)
        mode = 'a' if OUTPUT_FILE.exists() else 'w'
        header = not OUTPUT_FILE.exists()
        batch_df.to_csv(OUTPUT_FILE, mode=mode, header=header, index=False)
        
    print(f"\n¡Extracción de datos climáticos reales completada!")

if __name__ == "__main__":
    main()
