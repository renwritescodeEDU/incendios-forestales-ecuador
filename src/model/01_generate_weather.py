"""
Generador de clima sintético de alta fidelidad para Ecuador.
Usa el catálogo de cantones con altitudes reales y el lapse rate adiabático.
Genera datos diarios 2018-2024 para 220 cantones (~562,000 registros).
"""
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CATALOG_FILE = DATA_DIR / "canton_catalog.csv"
OUTPUT_FILE = DATA_DIR / "weather_cache_2018_2024.csv"

# ── Climate parameters by zone ────────────────────────────────────────────────
# Each zone defines: base behavior, seasonal amplitude, precipitation patterns
# Based on real Ecuador climatology (INAMHI reference data)
CLIMATE_PARAMS = {
    "costa_humeda": {
        "temp_amp": 2.5,        # Small seasonal variation
        "precip_base": 8.0,     # Rainy in Jan-Apr (invierno costeño)
        "precip_amp": 12.0,     # Big difference wet vs dry
        "precip_peak_month": 3, # March peak
        "hum_base": 78,
        "hum_amp": 15,
        "wind_base": 8,
        "wind_amp": 4,
    },
    "costa_seca": {
        "temp_amp": 3.0,
        "precip_base": 4.0,
        "precip_amp": 8.0,
        "precip_peak_month": 3,
        "hum_base": 72,
        "hum_amp": 18,
        "wind_base": 9,
        "wind_amp": 5,
    },
    "sierra_fria": {
        "temp_amp": 2.0,        # Very stable temperature in Andes
        "precip_base": 4.0,     # Bimodal: wet Feb-May and Oct-Nov
        "precip_amp": 5.0,
        "precip_peak_month": 4, # April peak
        "hum_base": 70,
        "hum_amp": 12,
        "wind_base": 12,
        "wind_amp": 5,
    },
    "sierra_templada": {
        "temp_amp": 2.5,
        "precip_base": 5.0,
        "precip_amp": 6.0,
        "precip_peak_month": 4,
        "hum_base": 72,
        "hum_amp": 14,
        "wind_base": 10,
        "wind_amp": 4,
    },
    "paramo": {
        "temp_amp": 1.5,        # Very stable, always cold
        "precip_base": 5.0,
        "precip_amp": 4.0,
        "precip_peak_month": 4,
        "hum_base": 80,
        "hum_amp": 10,
        "wind_base": 15,
        "wind_amp": 6,
    },
    "amazonia_humeda": {
        "temp_amp": 1.5,        # Very stable, always hot and wet
        "precip_base": 12.0,
        "precip_amp": 5.0,
        "precip_peak_month": 5, # May peak
        "hum_base": 85,
        "hum_amp": 8,
        "wind_base": 5,
        "wind_amp": 2,
    },
    "amazonia_alta": {
        "temp_amp": 2.0,
        "precip_base": 10.0,
        "precip_amp": 6.0,
        "precip_peak_month": 5,
        "hum_base": 82,
        "hum_amp": 10,
        "wind_base": 6,
        "wind_amp": 3,
    },
    "estribaciones": {
        "temp_amp": 2.5,
        "precip_base": 7.0,
        "precip_amp": 7.0,
        "precip_peak_month": 4,
        "hum_base": 75,
        "hum_amp": 12,
        "wind_base": 7,
        "wind_amp": 3,
    },
    "tropical_seco": {  # Galápagos
        "temp_amp": 3.0,
        "precip_base": 2.0,
        "precip_amp": 5.0,
        "precip_peak_month": 3,
        "hum_base": 75,
        "hum_amp": 15,
        "wind_base": 12,
        "wind_amp": 6,
    },
}


def generate_canton_weather(base_temp, zona, num_days):
    """Generate daily weather for a single canton."""
    params = CLIMATE_PARAMS.get(zona, CLIMATE_PARAMS["costa_humeda"])
    
    days = np.arange(num_days)
    day_of_year = days % 365
    
    # ── Temperature ──
    # Seasonal cycle: warmer in dry months, cooler in wet months
    # Peak warmth around day 240 (August) for most of Ecuador
    temp_wave = np.cos(2 * np.pi * (day_of_year - 240) / 365)
    temp_max = base_temp + (temp_wave * params["temp_amp"]) + np.random.normal(0, 1.2, num_days)
    
    # ── Precipitation ──
    # Peak rain around the specified month
    peak_day = (params["precip_peak_month"] - 1) * 30 + 15
    precip_wave = np.cos(2 * np.pi * (day_of_year - peak_day) / 365)
    precip_daily = params["precip_base"] + (precip_wave * params["precip_amp"])
    # Add stochasticity: some days have no rain, some have heavy rain
    rain_chance = np.clip(0.3 + precip_daily / 30, 0.05, 0.95)
    rain_mask = np.random.random(num_days) < rain_chance
    precip = np.where(rain_mask,
                      precip_daily * np.random.exponential(1.0, num_days),
                      0.0)
    precip = np.clip(precip, 0, 80)
    
    # ── Humidity ──
    # Correlated with precipitation and inversely with temperature
    hum_wave = np.cos(2 * np.pi * (day_of_year - peak_day) / 365)
    humidity = params["hum_base"] + (hum_wave * params["hum_amp"]) + np.random.normal(0, 4, num_days)
    # Days with rain = higher humidity
    humidity = np.where(rain_mask, humidity + 8, humidity - 5)
    humidity = np.clip(humidity, 25, 99)
    
    # ── Wind ──
    # Stronger in dry months (anti-correlated with rain)
    wind_wave = -np.cos(2 * np.pi * (day_of_year - peak_day) / 365)
    wind = params["wind_base"] + (wind_wave * params["wind_amp"]) + np.random.normal(0, 2, num_days)
    wind = np.clip(wind, 1, 35)
    
    return pd.DataFrame({
        'temp_max': np.round(temp_max, 1),
        'humidity_min': np.round(humidity, 1),
        'wind_speed': np.round(wind, 1),
        'precipitation': np.round(precip, 1),
    })


def main():
    print("Cargando catálogo de cantones...")
    catalog = pd.read_csv(CATALOG_FILE)
    
    dates = pd.date_range(start="2018-01-01", end="2024-12-31", freq='D')
    num_days = len(dates)
    
    print(f"Total cantones: {len(catalog)}")
    print(f"Rango: 2018-01-01 a 2024-12-31 ({num_days} días por cantón)")
    
    weather_list = []
    
    for _, row in catalog.iterrows():
        canton = row['DPA_DESCAN']
        base_temp = row['base_temp']
        zona = row['zona_climatica']
        
        w_df = generate_canton_weather(base_temp, zona, num_days)
        w_df['ACQ_DATE'] = dates
        w_df['DPA_DESCAN'] = canton
        weather_list.append(w_df)
    
    final_df = pd.concat(weather_list, ignore_index=True)
    final_df = final_df[['ACQ_DATE', 'temp_max', 'humidity_min', 'wind_speed', 'precipitation', 'DPA_DESCAN']]
    final_df.to_csv(OUTPUT_FILE, index=False)
    
    print(f"\nCompletado! {len(final_df)} registros guardados en {OUTPUT_FILE}")
    
    # ── Validation ──
    print("\n=== VALIDACIÓN DE TEMPERATURAS GENERADAS ===")
    test_cantons = ["QUITO", "GUAYAQUIL", "BAÑOS DE AGUA SANTA", "TENA", 
                    "RIOBAMBA", "ESMERALDAS", "ISABELA", "LOJA", "PUYO"]
    
    for canton in test_cantons:
        sub = final_df[final_df.DPA_DESCAN == canton]
        if len(sub) == 0:
            continue
        cat_row = catalog[catalog.DPA_DESCAN == canton].iloc[0]
        aug = sub[pd.to_datetime(sub.ACQ_DATE).dt.month == 8]
        jan = sub[pd.to_datetime(sub.ACQ_DATE).dt.month == 1]
        print(f"  {canton:25s} alt={cat_row.altitud:5.0f}m  "
              f"Ene={jan.temp_max.mean():5.1f}°C  Ago={aug.temp_max.mean():5.1f}°C  "
              f"Anual={sub.temp_max.mean():5.1f}°C  region={cat_row.region}")


if __name__ == "__main__":
    main()
