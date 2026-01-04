from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware

from app.routers.user_router import router as user_router
from app.helpers.local_cache.endpoints import router as cache_router
from app.routers.admin_router import router as admin_router
from app.routers.company_router import router as company_router
from app.routers.vehicle_router import router as vehicle_router
from app.routers.job_router import router as job_router
from app.routers.game_router import router as game_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware)

app.include_router(user_router)
app.include_router(company_router)
app.include_router(vehicle_router)
app.include_router(job_router)
app.include_router(game_router)
app.include_router(cache_router)
app.include_router(admin_router)
