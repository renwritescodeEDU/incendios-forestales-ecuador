import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATASET_PATH = BASE_DIR / "data" / "dataset_ml.csv"
OUTPUT_PATH = BASE_DIR / "data" / "canton_features.json"

def main():
    print(f"Leyendo {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    
    features = {}
    for canton, group in df.groupby('DPA_DESCAN'):
        row = group.iloc[0]
        # canton_avg_temp = temp_max - temp_anomaly
        canton_avg_temp = row['temp_max'] - row['temp_anomaly']
        
        features[canton] = {
            'altitud': float(row['altitud']),
            'fire_rate_norm': float(row['fire_rate_norm']),
            'region_code': float(row['region_code']),
            'canton_avg_temp': float(canton_avg_temp)
        }
        
    with open(OUTPUT_PATH, "w") as f:
        json.dump(features, f, indent=2)
        
    print(f"Features exportados exitosamente a {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
