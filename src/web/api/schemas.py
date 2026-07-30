from pydantic import BaseModel

class PredictionInput(BaseModel):
    latitude: float
    longitude: float
    precipitation: float
    ndvi: float
    mes: int
    canton: str
    temperature_anomaly: float = 0.0
