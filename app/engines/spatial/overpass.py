import httpx
import json
from typing import Dict, List, Optional
import math

class OverpassClient:
    OVERPASS_URL = "https://overpass-api.de/api/interpreter"

    async def fetch_roads(self, lat: float, lon: float, radius: int = 100) -> List[Dict]:
        """
        Fetches nearby main roads to analyze connectivity and expansion risk.
        Radius is small (100m) to find immediate road access.
        """
        query = f"""
        [out:json][timeout:25];
        (
          way["highway"="trunk"](around:{radius},{lat},{lon});
          way["highway"="primary"](around:{radius},{lat},{lon});
          way["highway"="secondary"](around:{radius},{lat},{lon});
          way["highway"="tertiary"](around:{radius},{lat},{lon});
          way["highway"="residential"](around:{radius},{lat},{lon});
        );
        out tags;
        """
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.OVERPASS_URL, data={"data": query}, timeout=30.0)
                if response.status_code != 200:
                    print(f"Error querying Overpass (Roads): {response.status_code}")
                    return []
                
                data = response.json()
                elements = data.get("elements", [])
                
                roads = []
                seen_names = set()
                
                for el in elements:
                    tags = el.get("tags", {})
                    name = tags.get("name", "Unnamed Road")
                    highway_type = tags.get("highway")
                    
                    if name in seen_names: 
                        continue
                    seen_names.add(name)
                    
                    roads.append({
                        "name": name,
                        "type": highway_type,
                        "lanes": tags.get("lanes", "Unknown"),
                        "expansion_potential": "High" if highway_type in ["trunk", "primary", "secondary"] else "Low"
                    })
                    
                print(f"DEBUG: Found {len(roads)} nearby roads.")
                return roads
                
        except Exception as e:
            print(f"Exception in Overpass roads query: {e}")
            return []

    async def fetch_pois(self, lat: float, lon: float, radius: int = 10000) -> Dict[str, List[Dict]]:
        """
        Fetches Schools, Hospitals, and Transport hubs within `radius` meters.
        """
        # Overpass QL Query
        # node/way/relation with specific tags around the coordinate
        query = f"""
        [out:json][timeout:25];
        (
          node["amenity"="school"](around:{radius},{lat},{lon});
          way["amenity"="school"](around:{radius},{lat},{lon});
          relation["amenity"="school"](around:{radius},{lat},{lon});
          
          node["amenity"="college"](around:{radius},{lat},{lon});
          way["amenity"="college"](around:{radius},{lat},{lon});
          
          node["amenity"="hospital"](around:{radius},{lat},{lon});
          way["amenity"="hospital"](around:{radius},{lat},{lon});
          
          node["shop"="supermarket"](around:{radius},{lat},{lon});
          way["shop"="supermarket"](around:{radius},{lat},{lon});
          
          node["leisure"="park"](around:{radius},{lat},{lon});
          way["leisure"="park"](around:{radius},{lat},{lon});
          
          node["highway"="bus_stop"](around:{radius},{lat},{lon});
          
          node["railway"="station"](around:{radius},{lat},{lon});
          node["station"="subway"](around:{radius},{lat},{lon});
        );
        out center;
        """
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.OVERPASS_URL, data={"data": query}, timeout=30.0)
                if response.status_code != 200:
                    print(f"Error querying Overpass: {response.status_code}")
                    return {}
                
                data = response.json()
                elements = data.get("elements", [])
                print(f"DEBUG: Overpass returned {len(elements)} raw elements.")
                return self._process_results(elements, lat, lon)
                
        except Exception as e:
            print(f"Exception in Overpass query: {e}")
            return {}

    def _process_results(self, elements: List[Dict], target_lat: float, target_lon: float) -> Dict[str, List[Dict]]:
        """
        Groups results by category and calculates distance.
        """
        categorized = {
            "schools": [],
            "colleges": [],
            "hospitals": [],
            "transport": [],
            "supermarkets": [],
            "parks": []
        }
        
        for el in elements:
            tags = el.get("tags", {})
            cat = self._get_category(tags)
            
            if not cat:
                continue
                
            # Get coordinates (center for ways/relations)
            lat = el.get("lat") or el.get("center", {}).get("lat")
            lon = el.get("lon") or el.get("center", {}).get("lon")
            
            if not lat or not lon:
                continue
                
            dist_km = self._haversine(target_lat, target_lon, lat, lon)
            
            item = {
                "name": tags.get("name", "Unknown"),
                "distance_km": round(dist_km, 2),
                "type": tags.get("amenity") or tags.get("highway") or tags.get("railway")
            }
            
            categorized[cat].append(item)
            
        # Sort by distance
        for cat in categorized:
            categorized[cat].sort(key=lambda x: x["distance_km"])
            print(f"  > {cat.capitalize()}: {len(categorized[cat])} found. Nearest: {categorized[cat][0]['distance_km'] if categorized[cat] else 'N/A'} km")
            
        return categorized

    def _get_category(self, tags: Dict) -> Optional[str]:
        if tags.get("amenity") == "school": return "schools"
        if tags.get("amenity") == "college": return "colleges"
        if tags.get("amenity") == "hospital": return "hospitals"
        if tags.get("shop") == "supermarket": return "supermarkets"
        if tags.get("leisure") == "park": return "parks"
        if tags.get("highway") == "bus_stop" or tags.get("railway") == "station" or tags.get("station") == "subway": return "transport"
        return None

    def _haversine(self, lat1, lon1, lat2, lon2):
        """
        Calculate the great circle distance in kilometers between two points 
        on the earth (specified in decimal degrees)
        """
        # convert decimal degrees to radians 
        lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2]) 
        
        # haversine formula 
        dlon = lon2 - lon1 
        dlat = lat2 - lat1 
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a)) 
        r = 6371 # Radius of earth in kilometers
        return c * r

overpass_client = OverpassClient()
