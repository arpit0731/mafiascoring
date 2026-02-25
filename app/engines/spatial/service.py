from .overpass import overpass_client

class SpatialService:
    async def process(self, lat: float, lon: float):
        """
        Analyzes spatial context: Zoning and POIs (Schools, Hospitals, Transport).
        """
        # 1. Fetch POIs and Roads
        pois_task = overpass_client.fetch_pois(lat, lon, radius=10000)
        roads_task = overpass_client.fetch_roads(lat, lon, radius=100)
        
        # Execute in parallel
        import asyncio
        pois, roads = await asyncio.gather(pois_task, roads_task)
        
        # 2. Aggregate Stats
        summary = {
            "schools_count": len(pois.get("schools", [])),
            "hospitals_count": len(pois.get("hospitals", [])),
            "transport_hubs_count": len(pois.get("transport", [])),
            "nearest_hospital_km": pois["hospitals"][0]["distance_km"] if pois.get("hospitals") else None,
            "nearest_metro_rail_km": next((t["distance_km"] for t in pois.get("transport", []) if t["type"] == "station"), None)
        }
        
        return {
            "zoning": "Residential (Assumed)", # Real zoning requires shapefiles/PostGIS with data
            "poi_stats": summary,
            "road_network": {
                "nearby_roads": roads,
                "connectivity_score": "High" if len([r for r in roads if r["expansion_potential"] == "High"]) > 0 else "Medium"
            },
            "nearby_amenities": {
                "top_schools": pois.get("schools", [])[:5],
                "top_hospitals": pois.get("hospitals", [])[:5],
                "transport": pois.get("transport", [])[:5],
                "supermarkets": pois.get("supermarkets", [])[:5],
                "parks": pois.get("parks", [])[:5]
            }
        }

spatial_engine = SpatialService()
