from fastapi import APIRouter, UploadFile, File, HTTPException
from app.domain.schemas import PropertyAnalysisResponse, EngineResult, LocationData, CoordinateAnalysisRequest
from app.synthesis.service import synthesis_service
from app.engines.spatial.service import spatial_engine
from app.engines.vision.service import vision_engine
from app.engines.valuation.service import valuation_engine
from app.engines.spatial.geocoding import geocoding_service
from app.core.utils.exif import get_exif_data, get_lat_lon
import uuid

router = APIRouter()

@router.post("/analyze", response_model=PropertyAnalysisResponse)
async def analyze_property(
    image: UploadFile = File(...)
):
    """
    Ingest property image, extract GPS, get address, and run analysis.
    """
    try:
        # 1. Extract Metadata (EXIF)
        exif_data = get_exif_data(image.file)
        lat, lon = get_lat_lon(exif_data)

        if not lat or not lon:
            # Fallback or Error? For this specific requirement, we error.
            # In production, we might allow fallback to user input, but user asked for "only image".
            raise HTTPException(status_code=400, detail="Could not extract GPS coordinates from image. Please ensure Location is enabled in your camera settings.")

        # 2. Reverse Geocoding
        address_info = await geocoding_service.get_address_details(lat, lon)
        full_address = address_info.get("full_address", "Unknown Location") if address_info else "Unknown Location"
        pincode = address_info.get("pincode") if address_info else None
        
        # Rewind file pointer for vision engine
        await image.seek(0)

        # 3. Call Engines
        spatial_data = await spatial_engine.process(lat, lon)
        vision_data = await vision_engine.process(image)
        
        # Extract City/Area for Valuation
        raw_city = address_info.get("city", "Bangalore") if address_info else "Bangalore"
        # Simple normalization: Bengaluru -> Bangalore
        city = raw_city.replace("Bengaluru", "Bangalore")
        area = address_info.get("area", "Whitefield") if address_info else "Whitefield"
        
        valuation_data = await valuation_engine.process(lat, lon, city=city, area=area)
        
        # 4. Synthesis
        location_info = {
            "latitude": lat, 
            "longitude": lon, 
            "address": full_address,
            "pincode": pincode,
            "area": address_info.get("area") if address_info else None
        }
        
        synthesis_result = await synthesis_service.generate_scorecard(
            location=location_info,
            spatial=spatial_data,
            vision=vision_data,
            valuation=valuation_data
        )
        
        return PropertyAnalysisResponse(
            property_id=str(uuid.uuid4()),
            location=LocationData(
                latitude=lat, 
                longitude=lon, 
                address=full_address
            ),
            risk_score=synthesis_result["risk_score"],
            health_score=synthesis_result["health_score"],
            summary=synthesis_result["summary"],
            details=[
                EngineResult(engine="Spatial", status="Success", data=spatial_data),
                EngineResult(engine="Vision", status="Success", data=vision_data),
                EngineResult(engine="Valuation", status="Success", data=valuation_data),
                EngineResult(engine="Geocoding", status="Success", data=address_info or {}),
            ]
        )
    except HTTPException as he:
        raise he
@router.post("/analyze/coordinates", response_model=PropertyAnalysisResponse)
async def analyze_coordinates(
    request: CoordinateAnalysisRequest
):
    """
    Ingest GPS coordinates only, skip Vision Engine, and run analysis.
    """
    try:
        lat = request.latitude
        lon = request.longitude

        # 1. Reverse Geocoding
        address_info = await geocoding_service.get_address_details(lat, lon)
        full_address = address_info.get("full_address", "Unknown Location") if address_info else "Unknown Location"
        pincode = address_info.get("pincode") if address_info else None

        # 2. Call Engines (Skip Vision)
        spatial_data = await spatial_engine.process(lat, lon)
        vision_data = {"info": "Skipped (No Image Provided)"} # Placeholder for synthesis
        
        # Extract City/Area for Valuation
        raw_city = address_info.get("city", "Bangalore") if address_info else "Bangalore"
        # Simple normalization: Bengaluru -> Bangalore
        city = raw_city.replace("Bengaluru", "Bangalore")
        area = address_info.get("area", "Whitefield") if address_info else "Whitefield"
        
        valuation_data = await valuation_engine.process(lat, lon, city=city, area=area)
        
        # 3. Synthesis
        location_info = {
            "latitude": lat, 
            "longitude": lon, 
            "address": full_address,
            "pincode": pincode,
            "area": address_info.get("area") if address_info else None
        }
        
        synthesis_result = await synthesis_service.generate_scorecard(
            location=location_info,
            spatial=spatial_data,
            vision=vision_data,
            valuation=valuation_data
        )
        
        return PropertyAnalysisResponse(
            property_id=str(uuid.uuid4()),
            location=LocationData(
                latitude=lat, 
                longitude=lon, 
                address=full_address
            ),
            risk_score=synthesis_result["risk_score"],
            health_score=synthesis_result["health_score"],
            summary=synthesis_result["summary"],
            details=[
                EngineResult(engine="Spatial", status="Success", data=spatial_data),
                EngineResult(engine="Vision", status="Skipped", data=vision_data),
                EngineResult(engine="Valuation", status="Success", data=valuation_data),
                EngineResult(engine="Geocoding", status="Success", data=address_info or {}),
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
