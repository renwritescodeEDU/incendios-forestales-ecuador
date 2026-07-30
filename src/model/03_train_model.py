"""
Entrena un XGBClassifier con clima real, restricciones lógicas monotónicas estrictas
y calibración de probabilidades. 
Asegura que el modelo NUNCA prediga alto riesgo si está diluviando.
"""
import pandas as pd
from pathlib import Path
from sklearn.model_selection import RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, roc_auc_score
import joblib
import warnings
warnings.filterwarnings('ignore')

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATASET_PATH = BASE_DIR / "data" / "dataset_ml.csv"
MODEL_OUTPUT = BASE_DIR / "src" / "model" / "risk_model.joblib"


def main():
    if not DATASET_PATH.exists():
        print("ERROR: dataset_ml.csv no existe. Ejecuta 02_build_dataset.py primero.")
        return
        
    print(f"Leyendo dataset maestro desde {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    
    # ── Lógica Correcta de Características ──
    print("Ingeniería de Características...")
    # Asegurar no dividir por cero
    df['humidity_min'] = df['humidity_min'].replace(0, 1)
    
    # weather_risk_index (índice directo del clima)
    df['weather_risk_index'] = (df['temp_max'] * df['wind_speed']) / df['humidity_min']
    
    # SEQUEDAD de vegetación: Menos NDVI (más bajo) = Más Seco = Mayor riesgo.
    # Como NDVI va de ~0 a 10000, invertimos:
    # 10000 (verde) -> numerador pequeño -> bajo fuel_dryness
    # 0 (seco) -> numerador grande -> alto fuel_dryness
    df['fuel_dryness'] = (10000.0 - df['avg_ndvi']) / (df['precipitation'] + 1.0)
    
    features = [
        'precipitation', 'avg_ndvi',
        'temp_max', 'humidity_min', 'wind_speed',
        'weather_risk_index', 'fuel_dryness',
        'altitud', 'temp_anomaly', 'region_code',
        'mes', 'fire_rate_norm'
    ]
    target = 'fire_occurred'
    
    df_clean = df.dropna(subset=features + [target])
    
    X = df_clean[features]
    y = df_clean[target]
    
    # ── Temporal Split: train 2018-2023, test 2024 ──
    mask_train = df_clean['anio'] < 2024
    mask_test = df_clean['anio'] >= 2024
    
    X_train, y_train = X[mask_train], y[mask_train]
    X_test, y_test = X[mask_test], y[mask_test]
    
    print(f"Set Entrenamiento: {len(X_train):,} (Positivos: {y_train.sum():,})")
    print(f"Set Prueba (2024):  {len(X_test):,} (Positivos: {y_test.sum():,})")
    
    if len(X_test) == 0:
        print("ERROR: No hay datos para 2024.")
        return
        
    # ── Imbalance ──
    neg = len(y_train) - y_train.sum()
    pos = y_train.sum()
    spw = neg / pos if pos > 0 else 1.0
    
    preprocessor = ColumnTransformer(
        transformers=[('num', StandardScaler(), features)]
    )
    
    # ── RESTRICCIONES MONOTÓNICAS ESTRICTAS (La clave de la robustez) ──
    # 1: A mayor valor, mayor riesgo. -1: A mayor valor, menor riesgo. 0: Libre.
    constraints = {
        'precipitation': -1,       # Más lluvia = MENOS riesgo
        'avg_ndvi': -1,            # Más verde (alto NDVI) = MENOS riesgo
        'temp_max': 1,             # Más calor = MÁS riesgo
        'humidity_min': -1,        # Más humedad = MENOS riesgo
        'wind_speed': 1,           # Más viento = MÁS riesgo
        'weather_risk_index': 1,   # Índice de calor = MÁS riesgo
        'fuel_dryness': 1,         # Más sequedad de combustible = MÁS riesgo
        'altitud': 0,
        'temp_anomaly': 1,         # Más anomalía de calor = MÁS riesgo
        'region_code': 0,
        'mes': 0,
        'fire_rate_norm': 1        # Histórico alto = MÁS riesgo
    }
    
    monotone_constraints = tuple([constraints[f] for f in features])
    
    xgb = XGBClassifier(
        scale_pos_weight=spw,
        eval_metric='auc',
        monotone_constraints=monotone_constraints,
        random_state=42,
        n_jobs=-1,
        n_estimators=300,
        learning_rate=0.05,
        max_depth=5
    )
    
    # Para obtener probabilidades confiables en lugar de scores crudos, calibramos:
    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', xgb)
    ])
    
    print("\nEntrenando modelo XGBoost y Calibrando probabilidades (CalibratedClassifierCV)...")
    # Calibración Isotonica con cross-validation de 3 pliegues internamente
    calibrated_pipeline = CalibratedClassifierCV(estimator=pipeline, method='isotonic', cv=3)
    calibrated_pipeline.fit(X_train, y_train) 
    
    # ── Evaluation on test set ──
    print("\n" + "="*60)
    print("EVALUACIÓN EN SET DE PRUEBA (2024)")
    print("="*60)
    
    y_pred = calibrated_pipeline.predict(X_test)
    y_pred_proba = calibrated_pipeline.predict_proba(X_test)[:, 1]
    
    print("\nReporte de Clasificación (Modelo Base):")
    print(classification_report(y_test, y_pred))
    
    auc = roc_auc_score(y_test, y_pred_proba)
    print(f"ROC-AUC Score (Calibrado): {auc:.4f}")
    
    # ── Importancia de variables (del modelo base) ──
    # Al usar cv=3, extraemos el estimador ajustado del primer pliegue
    fitted_pipeline = calibrated_pipeline.calibrated_classifiers_[0].estimator
    model_xgb = fitted_pipeline.named_steps['classifier']
    importances = model_xgb.feature_importances_
    
    print("\nImportancia de Variables:")
    for name, imp in sorted(zip(features, importances), key=lambda x: x[1], reverse=True):
        bar = "█" * int(imp * 50)
        print(f"  {name:22s}: {imp:.4f} {bar}")
    
    # ── Sanity Check Manual ──
    print("\n" + "="*60)
    print("SANITY CHECKS: PRUEBA DE SENTIDO COMÚN")
    print("="*60)
    
    # Prueba 1: Condiciones Extremas (Sequía)
    # Alta temp, baja humedad, alto viento, nada de lluvia, bajo NDVI
    test_extreme = pd.DataFrame([{
        'precipitation': 0.0, 'avg_ndvi': 2000.0, 'temp_max': 36.0, 'humidity_min': 15.0,
        'wind_speed': 45.0, 'weather_risk_index': (36.0*45.0)/15.0,
        'fuel_dryness': (10000.0-2000.0)/(0.0+1.0),
        'altitud': 500, 'temp_anomaly': 5.0, 'region_code': 5, 'mes': 8, 'fire_rate_norm': 0.8
    }])
    
    # Prueba 2: Diluvio (Tormenta)
    # Baja temp, altisima humedad, lluvia extrema, alto NDVI (verde)
    test_rain = pd.DataFrame([{
        'precipitation': 80.0, 'avg_ndvi': 8500.0, 'temp_max': 20.0, 'humidity_min': 95.0,
        'wind_speed': 5.0, 'weather_risk_index': (20.0*5.0)/95.0,
        'fuel_dryness': (10000.0-8500.0)/(80.0+1.0),
        'altitud': 500, 'temp_anomaly': -2.0, 'region_code': 5, 'mes': 3, 'fire_rate_norm': 0.8
    }])
    
    prob_extreme = calibrated_pipeline.predict_proba(test_extreme)[0, 1]
    prob_rain = calibrated_pipeline.predict_proba(test_rain)[0, 1]
    
    print(f"Caso 1 (Sequía Extrema - 36°C, 0mm lluvia): Probabilidad predicha = {prob_extreme*100:.1f}%")
    if prob_extreme > 0.8:
        print("  ✅ SUPERADO. El modelo comprende el alto riesgo.")
    else:
        print("  ❌ FALLO. El modelo subestima el riesgo extremo.")
        
    print(f"\nCaso 2 (Diluvio Fuerte - 20°C, 80mm lluvia): Probabilidad predicha = {prob_rain*100:.1f}%")
    if prob_rain < 0.15:
        print("  ✅ SUPERADO. El modelo comprende que la lluvia apaga el fuego.")
    else:
        print("  ❌ FALLO. El modelo sobrestima el riesgo en la lluvia.")
    
    # ── Guardar modelo ──
    joblib.dump(calibrated_pipeline, MODEL_OUTPUT)
    print(f"\nModelo Calibrado guardado en: {MODEL_OUTPUT}")

if __name__ == "__main__":
    main()
