from datetime import datetime, timedelta
from typing import List, Optional
import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["forecast"])

class DailyPoint(BaseModel):
    date: str
    value: float

class ForecastRequest(BaseModel):
    history: List[DailyPoint]
    days_ahead: Optional[int] = 7

@router.post("/forecast")
def forecast(req: ForecastRequest):
    history = req.history
    n = len(history)
    if n < 3:
        return {"history": [h.dict() for h in history], "forecast": [], "method": "insufficient_data"}
    y = np.array([h.value for h in history], dtype=float)
    x = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    last_date = datetime.strptime(history[-1].date, "%Y-%m-%d")
    forecast_points = []
    for i in range(1, req.days_ahead + 1):
        predicted = max(0, slope * (n - 1 + i) + intercept)
        next_date = last_date + timedelta(days=i)
        forecast_points.append({"date": next_date.strftime("%Y-%m-%d"), "predicted": round(float(predicted), 2)})
    trend = "increasing" if slope > 0.5 else "decreasing" if slope < -0.5 else "flat"
    return {"history": [h.dict() for h in history], "forecast": forecast_points, "trend": trend, "daily_slope": round(float(slope), 2), "method": "linear_regression"}
