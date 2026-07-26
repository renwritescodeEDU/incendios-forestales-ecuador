"""
Construye el dataset ML maestro cruzando clima + incendios + catálogo de cantones.
Genera muestras positivas (días con incendio) y negativas (días sin incendio).
Incluye variables geográficas: altitud, región, tasa histórica de incendios, anomalía térmica.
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
    print("Leyendo clima sintético...")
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
        fire_lat=('LATITUDE', 'mean'),
        fire_lon=('LONGITUDE', 'mean')
    ).reset_index()
    
    # ── Merge weather + fires ──
    print("Generando dataset maestro (Positivos + Negativos)...")
    df_ml = pd.merge(weather_df, fires_daily, on=['DPA_DESCAN', 'ACQ_DATE'], how='left')
    
    # Target variable
    df_ml['fire_occurred'] = np.where(df_ml['num_focos'].notnull(), 1, 0)
    df_ml['total_frp'] = df_ml['total_frp'].fillna(0)
    df_ml['max_frp'] = df_ml['max_frp'].fillna(0)
    df_ml['num_focos'] = df_ml['num_focos'].fillna(0)
    
    # ── Merge canton catalog (altitude, region, fire rate) ──
    print("Incorporando variables geográficas del catálogo...")
    catalog_cols = ['DPA_DESCAN', 'lat', 'lon', 'altitud', 'region', 'zona_climatica',
                    'base_temp', 'fire_rate_annual', 'avg_ndvi', 'total_fires']
    catalog_sub = catalog[catalog_cols].copy()
    catalog_sub.rename(columns={
        'lat': 'canton_lat', 'lon': 'canton_lon',
        'avg_ndvi': 'canton_avg_ndvi',
    }, inplace=True)
    
    df_ml = pd.merge(df_ml, catalog_sub, on='DPA_DESCAN', how='left')
    
    # Use canton coordinates for all rows (fire coordinates only exist on fire days)
    df_ml['lat'] = df_ml['canton_lat']
    df_ml['lon'] = df_ml['canton_lon']
    
    # Fill NDVI: use fire-day NDVI if available, otherwise canton average
    df_ml['avg_ndvi'] = df_ml['avg_ndvi'].fillna(df_ml['canton_avg_ndvi'])
    # If canton has no fires at all, use national median NDVI
    national_ndvi = fires_df['NDVI'].median()
    df_ml['avg_ndvi'] = df_ml['avg_ndvi'].fillna(national_ndvi)
    
    # ── Feature Engineering ──
    print("Ingeniería de Características...")
    df_ml['mes'] = df_ml['ACQ_DATE'].dt.month
    df_ml['anio'] = df_ml['ACQ_DATE'].dt.year
    
    # Temperature anomaly: how much hotter than the canton's historical average
    canton_avg_temp = df_ml.groupby('DPA_DESCAN')['temp_max'].transform('mean')
    df_ml['temp_anomaly'] = df_ml['temp_max'] - canton_avg_temp
    
    # Normalize fire rate: 0 to 1 scale
    max_fire_rate = df_ml['fire_rate_annual'].max()
    df_ml['fire_rate_norm'] = df_ml['fire_rate_annual'] / max_fire_rate if max_fire_rate > 0 else 0
    
    # Region encoding (ordinal based on fire risk)
    region_risk_order = {
        'Galapagos': 6, 'Costa': 5, 'Amazonia Baja': 4,
        'Estribaciones': 3, 'Amazonia Alta': 2,
        'Sierra Media': 1, 'Sierra Alta': 0
    }
    df_ml['region_code'] = df_ml['region'].map(region_risk_order).fillna(3)
    
    # Clean nulls
    for col in ['temp_max', 'humidity_min', 'wind_speed', 'precipitation']:
        df_ml[col] = df_ml.groupby('DPA_DESCAN')[col].transform(
            lambda x: x.fillna(x.median()))
        df_ml[col] = df_ml[col].fillna(df_ml[col].median())
    
    df_ml['altitud'] = df_ml['altitud'].fillna(500)
    df_ml['fire_rate_norm'] = df_ml['fire_rate_norm'].fillna(0)
    df_ml['temp_anomaly'] = df_ml['temp_anomaly'].fillna(0)
    
    # Drop helper columns
    df_ml.drop(columns=['fire_lat', 'fire_lon', 'canton_lat', 'canton_lon',
                         'canton_avg_ndvi', 'base_temp', 'zona_climatica',
                         'region', 'fire_rate_annual', 'total_fires'],
               inplace=True, errors='ignore')
    
    df_ml.to_csv(OUTPUT_FILE, index=False)
    
    # ── Summary ──
    print(f"\n{'='*60}")
    print(f"RESUMEN DEL DATASET ML")
    print(f"{'='*60}")
    print(f"Total registros: {len(df_ml):,}")
    pos = df_ml['fire_occurred'].sum()
    print(f"Días CON incendio: {pos:,} ({pos/len(df_ml)*100:.2f}%)")
    print(f"Días SIN incendio: {len(df_ml)-pos:,}")
    print(f"Guardado en: {OUTPUT_FILE}")
    
    # ── Sanity Checks ──
    print(f"\n{'='*60}")
    print(f"SANITY CHECKS")
    print(f"{'='*60}")
    
    # Check that cantons with zero fires have fire_rate_norm = 0
    zero_fire_cantons = df_ml[df_ml['fire_rate_norm'] == 0]['DPA_DESCAN'].unique()
    print(f"Cantones con 0 incendios históricos: {len(zero_fire_cantons)}")
    
    # Show temperature ranges by region_code
    print("\nTemperatura promedio por región:")
    for name, code in sorted(region_risk_order.items(), key=lambda x: x[1]):
        sub = df_ml[df_ml['region_code'] == code]
        if len(sub) > 0:
            print(f"  {name:20s}: temp_max={sub.temp_max.mean():5.1f}°C  "
                  f"altitud={sub.altitud.mean():6.0f}m  fire_rate_norm={sub.fire_rate_norm.mean():.4f}")
    
    # Show feature correlations with fire_occurred
    print("\nCorrelaciones con fire_occurred:")
    features = ['temp_max', 'humidity_min', 'wind_speed', 'precipitation',
                 'altitud', 'fire_rate_norm', 'temp_anomaly', 'region_code', 'mes', 'avg_ndvi']
    for f in features:
        corr = df_ml[f].corr(df_ml['fire_occurred'])
        print(f"  {f:20s}: {corr:+.4f}")


if __name__ == "__main__":
    main()
