"""
Catálogo de cantones del Ecuador con altitudes reales de referencia.
Para cantones sin altitud conocida, se estima usando interpolación geográfica.
"""
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
INPUT_FILE = DATA_DIR / "dataset_incendios_final.csv"
OUTPUT_FILE = DATA_DIR / "canton_catalog.csv"

# ── Altitudes Reales de Referencia (Wikipedia / INEC) ──────────────────────────
# Cantón → altitud en metros sobre el nivel del mar (cabecera cantonal)
KNOWN_ALTITUDES = {
    # Sierra Norte
    "TULCAN": 2957, "MONTUFAR": 2800, "ESPEJO": 3000, "MIRA": 2400,
    "IBARRA": 2225, "OTAVALO": 2556, "COTACACHI": 2418, "ANTONIO ANTE": 2360,
    "PIMAMPIRO": 2165, "SAN MIGUEL DE URCUQUI": 2300,
    "CAYAMBE": 2830, "PEDRO MONCAYO": 2800, "QUITO": 2850, "RUMIÑAHUI": 2550,
    "MEJIA": 2933, "PEDRO VICENTE MALDONADO": 620, "SAN MIGUEL DE LOS BANCOS": 1100,
    "PUERTO QUITO": 200,
    # Sierra Central
    "LATACUNGA": 2750, "SALCEDO": 2683, "PUJILI": 2961, "SAQUISILI": 2900,
    "SIGCHOS": 2800, "PANGUA": 1600,
    "AMBATO": 2577, "BAÑOS DE AGUA SANTA": 1820, "CEVALLOS": 2908,
    "MOCHA": 3272, "PATATE": 2310, "QUERO": 2850, "PELILEO": 2600, "TISALEO": 3100,
    "RIOBAMBA": 2754, "ALAUSI": 2340, "COLTA": 3212, "CHAMBO": 2780,
    "CHUNCHI": 2255, "GUAMOTE": 3050, "GUANO": 2720, "PALLATANGA": 1524,
    "PENIPE": 2500, "CUMANDA": 326,
    "GUARANDA": 2668, "CHIMBO": 2450, "CHILLANES": 2330, "ECHEANDÍA": 308,
    "CALUMA": 350, "LAS NAVES": 280, "SAN MIGUEL": 2440,
    # Sierra Sur
    "AZOGUES": 2518, "BIBLIAN": 2600, "CAÑAR": 3100, "DELEG": 2644,
    "EL TAMBO": 2500, "SUSCAL": 3100, "LA TRONCAL": 40,
    "CUENCA": 2550, "GIRÓN": 2100, "GUALACEO": 2330, "NABÓN": 2700,
    "OÑA": 2350, "PAUTE": 2100, "PUCARA": 3200, "SAN FERNANDO": 2665,
    "SANTA ISABEL": 1600, "SIGSIG": 2500, "CHORDELEG": 2390, "EL PAN": 2600,
    "SEVILLA DE ORO": 2300, "GUACHAPALA": 2200,
    "LOJA": 2060, "CALVAS": 1900, "CATAMAYO": 1238, "CELICA": 1960,
    "CHAGUARPAMBA": 1400, "ESPINDOLA": 2300, "GONZANAMA": 2060,
    "MACARA": 430, "OLMEDO": 1440, "PALTAS": 1600, "PUYANGO": 700,
    "QUILANGA": 1800, "SARAGURO": 2525, "SOZORANGA": 1450, "ZAPOTILLO": 230,
    "PINDAL": 800,
    # Costa
    "GUAYAQUIL": 4, "DURAN": 6, "DAULE": 15, "SAMBORONDON": 12,
    "MILAGRO": 13, "EL TRIUNFO": 30, "NARANJAL": 17, "BALAO": 15,
    "NARANJITO": 30, "PEDRO CARBO": 55, "SANTA LUCIA": 25, "PALESTINA": 15,
    "COLIMES": 20, "ISIDRO AYORA": 30, "LOMAS DE SARGENTILLO": 15,
    "NOBOL": 15, "GENERAL ANTONIO ELIZALDE": 35, "BALZAR": 35, "EMPALME": 30,
    "PLAYAS": 5, "SIMON BOLIVAR": 30, "ALFREDO BAQUERIZO MORENO": 15,
    "YAGUACHI": 15, "SAN JACINTO DE YAGUACHI": 15, "JUJAN": 20,
    "MARCELINO MARIDUEÑA": 25, "CRNEL. MARCELINO MARIDUEÑA": 25,
    "BABAHOYO": 7, "BABA": 8, "MONTALVO": 10, "VINCES": 12,
    "PUEBLOVIEJO": 15, "QUEVEDO": 74, "BUENA FE": 90, "VALENCIA": 80,
    "MOCACHE": 50, "PALENQUE": 20, "VENTANAS": 28, "URDANETA": 30, "QUINSALOMA": 70,
    "PORTOVIEJO": 40, "MANTA": 6, "MONTECRISTI": 45, "JIPIJAPA": 350,
    "CHONE": 30, "FLAVIO ALFARO": 180, "EL CARMEN": 250, "PEDERNALES": 20,
    "SUCRE": 10, "SAN VICENTE": 5, "TOSAGUA": 28, "JUNIN": 200,
    "BOLIVAR": 20, "PAJAN": 170, "OLMEDO": 50, "PICHINCHA": 60,
    "24 DE MAYO": 220, "SANTA ANA": 50, "ROCAFUERTE": 15, "JARAMIJO": 5,
    "PUERTO LOPEZ": 5, "JAMA": 50, "MUISNE": 3, "ATACAMES": 5,
    "ESMERALDAS": 15, "QUININDE": 100, "ELOY ALFARO": 50, "SAN LORENZO": 5,
    "RIOVERDE": 5, "LA CONCORDIA": 300,
    "MACHALA": 4, "EL GUABO": 8, "PASAJE": 22, "SANTA ROSA": 15,
    "ARENILLAS": 15, "HUAQUILLAS": 5, "PIÑAS": 1020, "ZARUMA": 1150,
    "PORTOVELO": 600, "ATAHUALPA": 1050, "BALSAS": 540, "MARCABELI": 530,
    "LAS LAJAS": 200, "CHILLA": 2400,
    "SANTO DOMINGO": 625, "LA MANÁ": 220,
    "CAMILO PONCE ENRIQUEZ": 50,
    # Amazonía
    "TENA": 510, "ARCHIDONA": 665, "CARLOS JULIO AROSEMENA TOLA": 540,
    "QUIJOS": 2100, "EL CHACO": 1600, "BAEZA": 1900,
    "PUYO": 950, "MERA": 1100, "SANTA CLARA": 700, "ARAJUNO": 580,
    "MACAS": 1040, "GUALAQUIZA": 820, "LIMON INDANZA": 1050,
    "MORONA": 600, "PALORA": 900, "SANTIAGO": 620,
    "SUCUA": 900, "HUAMBOYA": 1020, "SAN JUAN BOSCO": 1070,
    "TAISHA": 500, "LOGROÑO": 780, "PABLO SEXTO": 1100, "TIWINTZA": 300,
    "ZAMORA": 970, "CHINCHIPE": 1600, "NANGARITZA": 830,
    "YACUAMBI": 1500, "EL PANGUI": 800, "CENTINELA DEL CONDOR": 900,
    "PALANDA": 1050, "PAQUISHA": 850,
    "LAGO AGRIO": 300, "SHUSHUFINDI": 250, "GONZALO PIZARRO": 600,
    "PUTUMAYO": 250, "CUYABENO": 230, "CASCALES": 420, "SUCUMBIOS": 2200,
    "ORELLANA": 260, "AGUARICO": 230, "LA JOYA DE LOS SACHAS": 270, "LORETO": 400,
    # Galápagos
    "ISABELA": 0, "SANTA CRUZ": 0, "SAN CRISTOBAL": 0,
}

def estimate_altitude_from_neighbors(lat, lon, known_points):
    """Interpolación por distancia inversa ponderada (IDW) usando cantones conocidos."""
    distances = []
    alts = []
    for name, (klat, klon, kalt) in known_points.items():
        d = np.sqrt((lat - klat)**2 + (lon - klon)**2)
        if d < 0.01:  # Basically the same location
            return kalt
        distances.append(d)
        alts.append(kalt)
    
    distances = np.array(distances)
    alts = np.array(alts)
    
    # Use 5 nearest neighbors
    nearest_idx = np.argsort(distances)[:5]
    w = 1.0 / distances[nearest_idx]**2
    return int(np.average(alts[nearest_idx], weights=w))


def classify_region(lon, alt):
    if lon < -89:
        return "Galapagos"
    if alt >= 2300:
        return "Sierra Alta"
    if alt >= 1200:
        return "Sierra Media"
    if lon > -78.0 or (lon > -78.5 and alt < 800):
        if alt < 500:
            return "Amazonia Baja"
        return "Amazonia Alta"
    if alt >= 400:
        return "Estribaciones"
    return "Costa"


def climate_zone(region, lat, alt):
    if region == "Galapagos":
        return "tropical_seco"
    if region == "Costa":
        return "costa_humeda" if lat > -2.0 else "costa_seca"
    if region == "Amazonia Baja":
        return "amazonia_humeda"
    if region == "Amazonia Alta":
        return "amazonia_alta"
    if region == "Estribaciones":
        return "estribaciones"
    if alt > 3000:
        return "paramo"
    if alt > 2300:
        return "sierra_fria"
    return "sierra_templada"


def base_temp_from_altitude(alt):
    """Lapse rate: ~6.5°C per 1000m. Sea level base ~28°C for Ecuador."""
    return 28.0 - (alt / 1000.0) * 6.5


def main():
    print("Leyendo dataset de incendios para extraer centroides de cantones...")
    df = pd.read_csv(INPUT_FILE, sep=';', decimal=',')
    
    cantones = df.groupby('DPA_DESCAN').agg(
        lat=('LATITUDE', 'mean'),
        lon=('LONGITUDE', 'mean'),
        total_fires=('FRP', 'count'),
        avg_frp=('FRP', 'mean'),
        avg_ndvi=('NDVI', 'mean'),
        avg_precip=('precipitation', 'mean'),
    ).reset_index()
    
    # Build known points dictionary for IDW interpolation
    known_points = {}
    for _, row in cantones.iterrows():
        name = row['DPA_DESCAN']
        if name in KNOWN_ALTITUDES:
            known_points[name] = (row['lat'], row['lon'], KNOWN_ALTITUDES[name])
    
    print(f"Cantones con altitud conocida: {len(known_points)} de {len(cantones)}")
    
    # Assign altitudes
    altitudes = []
    for _, row in cantones.iterrows():
        name = row['DPA_DESCAN']
        if name in KNOWN_ALTITUDES:
            altitudes.append(KNOWN_ALTITUDES[name])
        else:
            est = estimate_altitude_from_neighbors(row['lat'], row['lon'], known_points)
            altitudes.append(est)
    
    cantones['altitud'] = altitudes
    cantones['region'] = cantones.apply(lambda r: classify_region(r['lon'], r['altitud']), axis=1)
    cantones['zona_climatica'] = cantones.apply(
        lambda r: climate_zone(r['region'], r['lat'], r['altitud']), axis=1
    )
    cantones['base_temp'] = cantones['altitud'].apply(base_temp_from_altitude)
    cantones['fire_rate_annual'] = cantones['total_fires'] / 7.0
    
    cantones.to_csv(OUTPUT_FILE, index=False)
    
    print(f"\nCatálogo guardado: {OUTPUT_FILE}")
    print(f"Total cantones: {len(cantones)}")
    print()
    
    # Validation
    print("=== VALIDACIÓN DE ALTITUDES ===")
    validation = [
        ("QUITO", 2850), ("GUAYAQUIL", 4), ("CUENCA", 2550), ("AMBATO", 2577),
        ("BAÑOS DE AGUA SANTA", 1820), ("LOJA", 2060), ("RIOBAMBA", 2754),
        ("TENA", 510), ("ESMERALDAS", 15), ("ISABELA", 0),
        ("GUARANDA", 2668), ("LATACUNGA", 2750), ("PUYO", 950),
    ]
    for canton, real_alt in validation:
        row = cantones[cantones.DPA_DESCAN == canton]
        if len(row) > 0:
            r = row.iloc[0]
            print(f"  {canton:25s}: est={r.altitud:5d}m real~{real_alt:5d}m  "
                  f"base_temp={r.base_temp:.1f}°C region={r.region}")
    
    print()
    print("=== DISTRIBUCIÓN POR REGIÓN ===")
    print(cantones.groupby('region').agg(
        n=('DPA_DESCAN', 'count'),
        avg_alt=('altitud', 'mean'),
        avg_base_temp=('base_temp', 'mean'),
        avg_fires=('fire_rate_annual', 'mean')
    ).round(1).to_string())
    
    print()
    print("=== DISTRIBUCIÓN POR ZONA CLIMÁTICA ===")
    print(cantones.groupby('zona_climatica').agg(
        n=('DPA_DESCAN', 'count'),
        avg_alt=('altitud', 'mean'),
        avg_temp=('base_temp', 'mean')
    ).round(1).to_string())


if __name__ == "__main__":
    main()
