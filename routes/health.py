from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])

class HealthRequest(BaseModel):
    sales_growth_pct: float = 0.0
    net_cash_flow: float = 0.0
    low_stock_ratio: float = 0.0

def clamp(value, low=0, high=100):
    return max(low, min(high, value))

@router.post("/health-score")
def health_score(req: HealthRequest):
    sales_sub = clamp(50 + req.sales_growth_pct)
    cash_sub = clamp(50 + (req.net_cash_flow / 1000))
    inventory_sub = clamp((1 - req.low_stock_ratio) * 100)
    score = round(0.4 * sales_sub + 0.3 * cash_sub + 0.3 * inventory_sub, 1)
    label = "healthy" if score >= 75 else "stable" if score >= 50 else "at risk" if score >= 30 else "critical"
    return {"score": score, "label": label, "breakdown": {"sales_growth_sub_score": round(sales_sub, 1), "cash_flow_sub_score": round(cash_sub, 1), "inventory_sub_score": round(inventory_sub, 1)}, "weights": {"sales_growth": 0.4, "cash_flow": 0.3, "inventory": 0.3}}
