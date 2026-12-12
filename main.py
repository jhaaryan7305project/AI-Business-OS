import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Must load .env BEFORE importing the route modules below - several of them
# (chat, report, smart_import) read GEMINI_API_KEY at import time, so if
# load_dotenv() runs after those imports, the key is never seen even if
# it's correctly set in .env.
from pathlib import Path
env_path = Path(__file__).resolve().parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

from routes import forecast, anomaly, health, chat, report, smart_import

app = FastAPI(title="Business OS AI Service", version="1.0.0")

origins = os.getenv("CLIENT_ORIGIN", "http://localhost:5000,http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "service": "business-os-ai-service"}


app.include_router(forecast.router)
app.include_router(anomaly.router)
app.include_router(health.router)
app.include_router(chat.router)
app.include_router(report.router)
app.include_router(smart_import.router)