from pathlib import Path

# Directorio raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# Directorio de datos
DATA_DIR = BASE_DIR / "data"

# Archivo de datos final
DATASET_PATH = DATA_DIR / "dataset_incendios_final.csv"

# Asegurar que el directorio data exista (por seguridad)
DATA_DIR.mkdir(parents=True, exist_ok=True)
