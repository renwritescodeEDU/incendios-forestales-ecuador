from fastapi import APIRouter
from .schemas import PredictionInput
from . import services

router = APIRouter()

@router.get("/")
def health_check():
    return {"status": "ok", "message": "FireRisk ML API v3.0 (XGBoost Calibrado)"}

@router.get("/cantones")
def get_cantones_route():
    return services.get_cantones()

@router.get("/years")
def get_years_route():
    return [2018, 2019, 2020, 2021, 2022, 2023, 2024]

@router.get("/historical")
def get_historical_route(year: int = None, province: str = None, canton: str = None, limit: int = 3000):
    return services.get_historical_data(year, province, canton, limit)

@router.get("/stats")
def get_stats_route(year: int = None, province: str = None, canton: str = None):
    return services.get_stats(year, province, canton)

@router.post("/predict")
def predict_route(data: PredictionInput):
    return services.predict_fire_risk(
        canton=data.canton,
        precipitation=data.precipitation,
        ndvi=data.ndvi,
        mes=data.mes,
        temperature_anomaly=data.temperature_anomaly
    )
