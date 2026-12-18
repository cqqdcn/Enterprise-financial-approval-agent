from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.core.config import settings
from app.db import init_schema


app = FastAPI(title='Enterprise Finance Approval Agent', version='1.0.0')
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(router)


@app.on_event('startup')
def startup() -> None:
    init_schema()


@app.get('/health')
def health():
    return {'status': 'ok', 'mock_mode': settings.mock_mode}
