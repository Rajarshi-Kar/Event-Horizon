from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, brokers, cluster, consumer_groups, messages, metrics, topics
from app.api.websocket import router as ws_router
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(title="EventHorizon", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(topics.router)
app.include_router(messages.router)
app.include_router(consumer_groups.router)
app.include_router(brokers.router)
app.include_router(cluster.router)
app.include_router(metrics.router)
app.include_router(ws_router)
