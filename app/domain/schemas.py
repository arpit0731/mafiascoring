from pydantic import BaseModel
from typing import Optional, List, Dict, Any

# Basic Input Schemas
class LocationData(BaseModel):
    latitude: float
    longitude: float
    address: Optional[str] = None

class CoordinateAnalysisRequest(BaseModel):
    latitude: float
    longitude: float

# Analysis Response Schema
class EngineResult(BaseModel):
    engine: str
    status: str
    data: Dict[str, Any]

class PropertyAnalysisResponse(BaseModel):
    property_id: str
    location: LocationData
    risk_score: float
    health_score: float
    summary: str
    details: List[EngineResult]
