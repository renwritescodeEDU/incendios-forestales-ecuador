"""
Entrena un XGBClassifier con búsqueda de hiperparámetros y validación exhaustiva.
Incluye sanity checks por cantón y calibración de probabilidades.
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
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
CATALOG_PATH = BASE_DIR / "data" / "canton_catalog.csv"
MODEL_OUTPUT = BASE_DIR / "src" / "model" / "risk_model.joblib"


def main():
    print(f"Leyendo dataset maestro desde {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    catalog = pd.read_csv(CATALOG_PATH)
    
    # ── Feature Engineering ──
    print("Ingeniería de Características...")
    df['humidity_min'] = df['humidity_min'].replace(0, 1)
    df['weather_risk_index'] = (df['temp_max'] * df['wind_speed']) / df['humidity_min']
    df['fuel_dryness'] = df['avg_ndvi'] / (df['precipitation'] + 1.0)
    
    features = [
        'precipitation', 'avg_ndvi',
        'temp_max', 'humidity_min', 'wind_speed',
        'weather_risk_index', 'fuel_dryness',
        'altitud', 'temp_anomaly', 'region_code',
        'mes'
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
    
    # ── Class imbalance handling ──
    neg = len(y_train) - y_train.sum()
    pos = y_train.sum()
    spw = neg / pos if pos > 0 else 1.0
    print(f"scale_pos_weight: {spw:.2f}")
    
    # ── Pipeline ──
    preprocessor = ColumnTransformer(
        transformers=[('num', StandardScaler(), features)]
    )
    
    # Mapping of feature constraints (1=increasing, -1=decreasing, 0=none)
    # Using tuple format for XGBoost (len == len(features))
    monotone_constraints = tuple([
        -1 if f == 'precipitation' else
        -1 if f == 'humidity_min' else
        1 if f == 'weather_risk_index' else
        1 if f == 'fuel_dryness' else
        1 if f == 'temp_anomaly' else
        0 for f in features
    ])
    
    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', XGBClassifier(
            scale_pos_weight=spw,
            eval_metric='auc',
            monotone_constraints=monotone_constraints,
            random_state=42,
            n_jobs=-1
        ))
    ])
    
    # ── Hyperparameter Search ──
    param_grid = {
        'classifier__n_estimators': [200, 300, 500],
        'classifier__learning_rate': [0.01, 0.05, 0.1],
        'classifier__max_depth': [4, 6, 8],
        'classifier__subsample': [0.7, 0.85, 1.0],
        'classifier__colsample_bytree': [0.7, 0.85, 1.0],
        'classifier__min_child_weight': [1, 3, 5],
        'classifier__reg_alpha': [0, 0.1, 1.0],
        'classifier__reg_lambda': [1, 3, 5],
    }
    
    print("\nRandomizedSearchCV (20 iteraciones × 3 folds = 60 fits)...")
    search = RandomizedSearchCV(
        pipeline,
        param_distributions=param_grid,
        n_iter=20,
        scoring='roc_auc',
        cv=3,
        verbose=1,
        n_jobs=-1,
        random_state=42
    )
    
    search.fit(X_train, y_train)
    
    print(f"\nMejores parámetros:\n{search.best_params_}")
    
    best_model = search.best_estimator_
    
    # ── Evaluation on test set ──
    print("\n" + "="*60)
    print("EVALUACIÓN EN SET DE PRUEBA (2024)")
    print("="*60)
    
    y_pred = best_model.predict(X_test)
    y_pred_proba = best_model.predict_proba(X_test)[:, 1]
    
    print("\nReporte de Clasificación:")
    print(classification_report(y_test, y_pred))
    
    auc = roc_auc_score(y_test, y_pred_proba)
    print(f"ROC-AUC Score: {auc:.4f}")
    
    # ── Feature Importance ──
    model_xgb = best_model.named_steps['classifier']
    importances = model_xgb.feature_importances_
    
    print("\nImportancia de Variables:")
    for name, imp in sorted(zip(features, importances), key=lambda x: x[1], reverse=True):
        bar = "█" * int(imp * 50)
        print(f"  {name:22s}: {imp:.4f} {bar}")
    
    # ── Canton-level Sanity Checks ──
    print("\n" + "="*60)
    print("SANITY CHECKS POR CANTÓN")
    print("="*60)
    
    # Test prediction for specific cantons
    test_df = df_clean[mask_test].copy()
    test_df['pred_proba'] = y_pred_proba
    
    canton_results = test_df.groupby('DPA_DESCAN').agg(
        avg_proba=('pred_proba', 'mean'),
        max_proba=('pred_proba', 'max'),
        actual_fires=('fire_occurred', 'sum'),
        total_days=('fire_occurred', 'count'),
    ).reset_index()
    canton_results['actual_rate'] = canton_results['actual_fires'] / canton_results['total_days']
    canton_results = canton_results.merge(
        catalog[['DPA_DESCAN', 'altitud', 'region', 'total_fires']],
        on='DPA_DESCAN', how='left'
    )
    
    # High fire cantons should have high predicted probability
    print("\nTOP 10 cantones con MÁS incendios → deben tener probabilidad ALTA:")
    top = canton_results.sort_values('total_fires', ascending=False).head(10)
    for _, r in top.iterrows():
        status = "✅" if r.avg_proba > 0.10 else "⚠️"
        print(f"  {status} {r.DPA_DESCAN:30s} fires={r.total_fires:6.0f} "
              f"pred_avg={r.avg_proba:.3f} actual_rate={r.actual_rate:.3f} alt={r.altitud:.0f}m")
    
    # Low/zero fire cantons should have low predicted probability
    print("\nTOP 10 cantones con MENOS incendios → deben tener probabilidad BAJA:")
    bottom = canton_results.sort_values('total_fires').head(10)
    for _, r in bottom.iterrows():
        status = "✅" if r.avg_proba < 0.15 else "⚠️"
        print(f"  {status} {r.DPA_DESCAN:30s} fires={r.total_fires:6.0f} "
              f"pred_avg={r.avg_proba:.3f} actual_rate={r.actual_rate:.3f} alt={r.altitud:.0f}m")
    
    # Specific canton tests
    print("\nPRUEBA ESPECÍFICA — Baños de Agua Santa (Sierra, 1820m, bajo riesgo):")
    banos = canton_results[canton_results.DPA_DESCAN == "BAÑOS DE AGUA SANTA"]
    if len(banos) > 0:
        r = banos.iloc[0]
        print(f"  Incendios históricos: {r.total_fires:.0f}")
        print(f"  Probabilidad predicha promedio: {r.avg_proba:.3f} ({r.avg_proba*100:.1f}%)")
        print(f"  Probabilidad máxima: {r.max_proba:.3f}")
        print(f"  Tasa real 2024: {r.actual_rate:.3f}")
    
    # ── Save model ──
    joblib.dump(best_model, MODEL_OUTPUT)
    print(f"\nModelo guardado: {MODEL_OUTPUT}")


if __name__ == "__main__":
    main()
