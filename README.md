# Incendios Forestales Ecuador - Predicción y Monitoreo

Este repositorio contiene la arquitectura para un sistema de Machine Learning y una plataforma web que predice y monitorea focos de calor e incendios forestales en Ecuador. 

El modelo se alimenta de datos históricos (NASA FIRMS) cruzados con información climática y de vegetación (precipitación y NDVI) extraída mediante Google Earth Engine. Todo el proceso previo de ingeniería y limpieza de datos ya fue consolidado en un único archivo base.

## Estructura del Proyecto

El repositorio está diseñado de forma modular, dividiendo las fases en modelado predictivo y despliegue web:

```text
Incendios Forestales/
├── data/
│   └── dataset_incendios_final.csv    # El único dataset limpio y consolidado
├── src/
│   ├── config.py                      # Variables globales y rutas base absolutas
│   ├── model/                         # Scripts para entrenar y evaluar el modelo (Random Forest / XGBoost)
│   └── web/                           # Scripts del dashboard y el mapa interactivo (Streamlit / Dash)
├── venv/                              # Entorno virtual local
├── requirements.txt                   # Dependencias de Python
└── .gitignore                         # Reglas para ignorar archivos de sistema y el dataset pesado
```

## Instalación y Configuración

1. Clona este repositorio en tu entorno local.
2. Es indispensable utilizar Python 3.11.
3. Activa tu entorno virtual e instala los requerimientos:
   ```bash
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

El archivo principal de datos (`dataset_incendios_final.csv`) no está bajo control de versiones debido a su tamaño. Debes ubicar tu copia local del dataset directamente dentro de la carpeta `data/`.

## Flujo de Trabajo

- **Fase de Machine Learning (`src/model`):**
  Aquí diseñaremos y entrenaremos el modelo predictivo, seleccionando variables y calibrando hiperparámetros. El objetivo es que el modelo pueda inferir cuándo las condiciones climáticas son idóneas para que ocurra un incendio.

- **Fase Web / Dashboard (`src/web`):**
  Aquí estará el código para montar la página interactiva. Se leerá el mapa de Ecuador y se dibujarán las predicciones del modelo sobre las capas cartográficas.
