from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    accounts,
    dashboard,
    evaluation,
    events,
    meta,
    plans,
    recommendations,
)
from app.db.base import Base
from app.db.session import engine
from app.scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    start_scheduler()
    yield


app = FastAPI(title="潮汐 TIDE · 短视频热点选题推荐系统", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    meta.router,
    events.router,
    accounts.router,
    recommendations.router,
    plans.router,
    evaluation.router,
    dashboard.router,
):
    app.include_router(router)


@app.get("/")
def index() -> dict:
    return {"name": "潮汐 TIDE", "docs": "/docs", "dashboard": "/dashboard", "health": "/api/health"}
