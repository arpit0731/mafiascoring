from fastapi import FastAPI
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Connect to DBs
    print("Starting up Geospatial Valuation System...")
    yield
    # Shutdown: Disconnect
    print("Shutting down...")

app = FastAPI(
    title="Geospatial Property Valuation System",
    description="API for ingesting property data, running spatial/vision/valuation engines, and synthesizing results via LLM.",
    version="0.1.0",
    lifespan=lifespan
)

from app.api import ingestion
app.include_router(ingestion.router, prefix="/api/v1", tags=["Ingestion"])

@app.get("/")
def health_check():
    return {"status": "ok", "message": "System is running"}
