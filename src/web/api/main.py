from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from . import services
from .routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load ML Model and datasets into memory strictly ONCE at startup
    services.init_services()
    yield
    # Clean up on shutdown if needed

app = FastAPI(title="Ecuador FireRisk API", version="3.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(router)
