from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import brokers, consumer_groups, messages, metrics, topics
from app.api.websocket import router as ws_router

app = FastAPI(title="EventHorizon", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(topics.router)
app.include_router(messages.router)
app.include_router(consumer_groups.router)
app.include_router(brokers.router)
app.include_router(metrics.router)
app.include_router(ws_router)
