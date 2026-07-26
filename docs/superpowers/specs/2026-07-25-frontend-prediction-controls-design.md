# Design Spec: Prediction Controls Redesign

## Goal
Rediseñar los controles del panel de predicción (Frontend) y su integración con el modelo predictivo (Backend) para orientarlo a un perfil de tomadores de decisiones. Reemplazar variables hiper-técnicas (NDVI) por estados descriptivos e incorporar anomalías de temperatura para simular olas de calor reales.

## Architecture & Data Flow
1. **Frontend:** El usuario interactúa con controles cualitativos.
2. **Translation Layer (Frontend):** 
   - La opción de lluvia se traduce a un número (`precipitation` en mm).
   - La opción de vegetación se traduce a un número (`ndvi` en índice -2000 a 10000).
   - El deslizador de temperatura (anomalía) provee un número de -3 a +5 (`temperature_anomaly`).
3. **Backend API (`/predict`):** Recibe la petición con `precipitation`, `ndvi` y el nuevo campo `temperature_anomaly`. Suma la anomalía al promedio histórico del cantón para obtener el `temp_max` real que usará el modelo XGBoost.

## Componentes del Diseño

### Backend Changes (`src/web/api/main.py`)
- **Pydantic Model:** Agregar `temperature_anomaly: float` a `PredictionInput`.
- **Lógica Predictiva:** En `predict_risk_with_ml`, extraer la temperatura histórica (como ya hace) pero **sumarle** `temperature_anomaly`. Esta temperatura final será enviada al modelo ML (como `temp_max`) y también a `temp_anomaly` (para la feature del modelo).

### Frontend Changes (`src/web/dashboard/src/app/page.tsx`)
1. **Deslizador de Temperatura (Anomalía):**
   - Rango: -3°C a +5°C.
   - Valor por defecto: 0°C (Normal).
   - Label visible: "+X°C de anomalía térmica" o "Normal".
2. **Selector Categórico de Lluvia:**
   - Botones estilo Toggle (Chips): `Seco` (0 mm), `Ligero` (5 mm), `Fuerte` (20 mm).
3. **Selector Categórico de Vegetación (NDVI):**
   - Botones estilo Toggle (Chips): `Seca` (3500), `Normal` (6000), `Verde` (8500).

## Error Handling & Edge Cases
- **Valores fuera de rango:** El backend debe asegurar que la temperatura base + anomalía no exceda niveles imposibles (ej. limitar a 10°C min y 45°C max antes de predecir). Sin embargo, el límite de UI (+5) lo restringe de forma segura.
- **Inputs omitidos:** El backend asume `temperature_anomaly = 0` si no se envía.

## Testing & Verification
- Probar un cantón frío (ej. Quito) con `temperature_anomaly = +5` y verificar si el riesgo se dispara o la predicción textual reporta "inusualmente altas".
- Confirmar que los valores cualitativos envían el payload HTTP correcto.

## Scope
Este diseño cubre únicamente el panel de predicción de la interfaz y la adaptación superficial del endpoint `/predict` del backend. No implica reentrenar el modelo de ML ni tocar la vista de datos históricos.
