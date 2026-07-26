curl -X POST http://localhost:8000/predict \
-H "Content-Type: application/json" \
-d '{"latitude":-1,"longitude":-78,"precipitation":5,"ndvi":6000,"mes":8,"canton":"QUITO","temperature_anomaly":3.0}'
