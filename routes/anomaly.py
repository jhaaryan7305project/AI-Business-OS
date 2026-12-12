from typing import List
import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["anomaly"])

class SeriesPoint(BaseModel):
    date: str
    value: float

class AnomalyRequest(BaseModel):
    series: List[SeriesPoint]
    threshold: float = 2.0

@router.post("/anomaly")
def detect_anomaly(req: AnomalyRequest):
    values = np.array([p.value for p in req.series], dtype=float)
    if len(values) < 5 or values.std() == 0:
        return {"points": [{**p.dict(), "is_anomaly": False, "z_score": 0.0} for p in req.series]}
    mean = values.mean()
    std = values.std()
    z_scores = (values - mean) / std
    points = []
    for p, z in zip(req.series, z_scores):
        points.append({"date": p.date, "value": p.value, "z_score": round(float(z), 2), "is_anomaly": bool(abs(z) > req.threshold)})
    return {"points": points, "mean": round(float(mean), 2), "std_dev": round(float(std), 2), "anomaly_count": sum(1 for p in points if p["is_anomaly"])}
