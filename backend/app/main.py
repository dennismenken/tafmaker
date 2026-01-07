import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.models.database import init_db
from app.api.routes import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup: Initialize database
    await init_db()
    
    # Ensure directories exist
    data_dir = os.environ.get("DATA_DIR", "/app/data")
    os.makedirs(f"{data_dir}/uploads", exist_ok=True)
    os.makedirs(f"{data_dir}/output", exist_ok=True)
    
    yield
    
    # Shutdown: cleanup if needed


app = FastAPI(
    title="TAFmaker API",
    description="API for creating TAF (Tonie Audio Format) files",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")

# Serve output files for download
data_dir = os.environ.get("DATA_DIR", "/app/data")
if os.path.exists(f"{data_dir}/output"):
    app.mount("/downloads", StaticFiles(directory=f"{data_dir}/output"), name="downloads")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

