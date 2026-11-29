import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import chat, leads, products, calls, telephony, sarvam_webhook
from app.db import init_db

app = FastAPI(
    title="FurniCall AI API",
    version="0.3.0",
    description="Multilingual furniture sales agent with Sarvam Voice Agents CRM sync and Exotel telephony",
)

origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup() -> None:
    init_db()

app.include_router(chat.router, prefix="/api")
app.include_router(leads.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(calls.router, prefix="/api")
app.include_router(telephony.router, prefix="/api")
app.include_router(sarvam_webhook.router, prefix="/api")

@app.get("/health")
def health():
    return {"status": "ok", "service": "FurniCall AI"}
