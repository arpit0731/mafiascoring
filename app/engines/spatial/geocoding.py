import httpx

class GeocodingService:
    BASE_URL = "https://nominatim.openstreetmap.org/reverse"

    async def get_address_details(self, lat: float, lon: float):
        """
        Reverse geocode coordinates to get address, pincode, and area.
        Using OpenStreetMap Nominatim API.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "format": "json",
            "addressdetails": 1
        }
        headers = {
            "User-Agent": "GeospatialValuationSystem/1.0"
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(self.BASE_URL, params=params, headers=headers)
                response.raise_for_status()
                data = response.json()
                
                address = data.get("address", {})
                return {
                    "full_address": data.get("display_name"),
                    "pincode": address.get("postcode"),
                    "area": address.get("suburb") or address.get("neighbourhood") or address.get("city_district"),
                    "city": address.get("city") or address.get("town") or address.get("village"),
                    "raw": data
                }
            except Exception as e:
                print(f"Geocoding Error: {e}")
                return None

geocoding_service = GeocodingService()
