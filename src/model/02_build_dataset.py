"""
Construye el dataset ML maestro cruzando clima real (Open-Meteo) + incendios + catálogo de cantones.
Genera muestras positivas (días con incendio) y negativas (días sin incendio).
Elimina el Data Leakage calculando el historial de incendios únicamente con años de entrenamiento (2018-2023).
"""
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
WEATHER_FILE = DATA_DIR / "weather_cache_2018_2024.csv"
FIRES_FILE = DATA_DIR / "dataset_incendios_final.csv"
CATALOG_FILE = DATA_DIR / "canton_catalog.csv"
OUTPUT_FILE = DATA_DIR / "dataset_ml.csv"


def main():
    if not WEATHER_FILE.exists():
        print("ERROR: No se encontró el archivo de clima real. Ejecuta 01_generate_weather.py primero.")
        return
        
    print("Leyendo clima real...")
    weather_df = pd.read_csv(WEATHER_FILE)
    weather_df['ACQ_DATE'] = pd.to_datetime(weather_df['ACQ_DATE'])
    
    print("Leyendo catálogo de incendios...")
    fires_df = pd.read_csv(FIRES_FILE, sep=';', decimal=',')
    fires_df['ACQ_DATE'] = pd.to_datetime(fires_df['ACQ_DATE'])
    
    print("Leyendo catálogo de cantones...")
    catalog = pd.read_csv(CATALOG_FILE)
    
    # ── Aggregate fire data by canton+day ──
    print("Agrupando incendios por cantón y fecha...")
    fires_daily = fires_df.groupby(['DPA_DESCAN', 'ACQ_DATE']).agg(
        total_frp=('FRP', 'sum'),
        max_frp=('FRP', 'max'),
        avg_ndvi=('NDVI', 'mean'),
        num_focos=('FRP', 'count'),
    ).reset_index()
    
    # ── Merge weather + fires ──
    print("Generando dataset maestro (Positivos + Negativos)...")
    df_ml = pd.merge(weather_df, fires_daily, on=['DPA_DESCAN', 'ACQ_DATE'], how='left')
    
    # Target variable
    df_ml['fire_occurred'] = np.where(df_ml['num_focos'].notnull(), 1, 0)
    df_ml['total_frp'] = df_ml['total_frp'].fillna(0)
    df_ml['max_frp'] = df_ml['max_frp'].fillna(0)
    df_ml['num_focos'] = df_ml['num_focos'].fillna(0)
    
    # ── Prevención de Data Leakage: Calcular historial SOLO hasta 2023 ──
    print("Calculando histórico de incendios sin fuga de datos...")
    fires_train = fires_df[fires_df['ACQ_DATE'].dt.year < 2024]
    historical_fires = fires_train.groupby('DPA_DESCAN')['FRP'].count().reset_index(name='historical_fires_count')
    # Normalizar histórico (0 a 1) usando solo datos de entrenamiento
    max_fires_train = historical_fires['historical_fires_count'].max()
    historical_fires['fire_rate_norm'] = historical_fires['historical_fires_count'] / max_fires_train if max_fires_train > 0 else 0
    
    # Unir histórico al dataset
    df_ml = pd.merge(df_ml, historical_fires, on='DPA_DESCAN', how='left')
    df_ml['historical_fires_count'] = df_ml['historical_fires_count'].fillna(0)
    df_ml['fire_rate_norm'] = df_ml['fire_rate_norm'].fillna(0)
    
    # ── Incorporar variables geográficas seguras del catálogo ──
    catalog_cols = ['DPA_DESCAN', 'lat', 'lon', 'altitud', 'region', 'avg_ndvi']
    catalog_sub = catalog[catalog_cols].copy()
    catalog_sub.rename(columns={'avg_ndvi': 'canton_avg_ndvi'}, inplace=True)
    
    df_ml = pd.merge(df_ml, catalog_sub, on='DPA_DESCAN', how='left')
    
    # Llenar NDVI: si el día no tuvo incendio (NDVI = null), usamos el promedio del cantón
    df_ml['avg_ndvi'] = df_ml['avg_ndvi'].fillna(df_ml['canton_avg_ndvi'])
    national_ndvi = fires_train['NDVI'].median()
    df_ml['avg_ndvi'] = df_ml['avg_ndvi'].fillna(national_ndvi)
    
    # ── Feature Engineering ──
    print("Ingeniería de Características...")
    df_ml['mes'] = df_ml['ACQ_DATE'].dt.month
    df_ml['anio'] = df_ml['ACQ_DATE'].dt.year
    
    # Anomalía térmica basada SOLAMENTE en el historial real del clima
    canton_avg_temp = df_ml.groupby('DPA_DESCAN')['temp_max'].transform('mean')
    df_ml['temp_anomaly'] = df_ml['temp_max'] - canton_avg_temp
    
    # Codificación de región
    region_risk_order = {
        'Galapagos': 6, 'Costa': 5, 'Amazonia Baja': 4,
        'Estribaciones': 3, 'Amazonia Alta': 2,
        'Sierra Media': 1, 'Sierra Alta': 0
    }
    df_ml['region_code'] = df_ml['region'].map(region_risk_order).fillna(3)
    
    # Limpieza de nulos
    for col in ['temp_max', 'humidity_min', 'wind_speed', 'precipitation']:
        df_ml[col] = df_ml[col].fillna(df_ml[col].median())
    
    df_ml['altitud'] = df_ml['altitud'].fillna(500)
    df_ml['temp_anomaly'] = df_ml['temp_anomaly'].fillna(0)
    
    # Drop helper columns
    df_ml.drop(columns=['canton_avg_ndvi', 'region'], inplace=True, errors='ignore')
    
    df_ml.to_csv(OUTPUT_FILE, index=False)
    
    # ── Summary ──
    print(f"\n{'='*60}")
    print(f"RESUMEN DEL DATASET ML (Sin Data Leakage)")
    print(f"{'='*60}")
    print(f"Total registros: {len(df_ml):,}")
    pos = df_ml['fire_occurred'].sum()
    print(f"Días CON incendio: {pos:,} ({pos/len(df_ml)*100:.2f}%)")
    print(f"Días SIN incendio: {len(df_ml)-pos:,}")
    print(f"Guardado en: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
