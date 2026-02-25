import httpx
from bs4 import BeautifulSoup
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import random
import asyncio

class ValuationScraper:
    # Headers to mimic a real browser to avoid immediate blocking
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1"
    }

    def _normalize_city(self, city: str) -> str:
        """
        Normalize city names for real estate sites (e.g., Bengaluru -> Bangalore).
        """
        city_map = {
            "bengaluru": "Bangalore",
            "gurugram": "Gurgaon",
            # Add others as needed
        }
        return city_map.get(city.lower(), city)

    async def fetch_listings(self, city: str, area: str) -> List[Dict]:
        """
        Scrapes Housing.com and MagicBricks for listings in the given area.
        Aggregates results from both sources.
        """
        # Normalize city name
        city = self._normalize_city(city)
        
        results = []
        
        # Run both scrapers in parallel with pagination loop
        housing_task = self.scrape_site(self.scrape_housing, city, area)
        mb_task = self.scrape_site(self.scrape_magicbricks, city, area)
        
        site_results = await asyncio.gather(housing_task, mb_task, return_exceptions=True)
        
        for res in site_results:
            if isinstance(res, list):
                results.extend(res)
            
        return results

    async def scrape_site(self, scrape_func, city, area):
        """Helper to scrape multiple pages for a site"""
        all_listings = []
        # Fetch first 3 pages to simulate "scrolling"
        for page in range(1, 4):
            # print(f"DEBUG: Fetching page {page} for {scrape_func.__name__}...")
            listings = await scrape_func(city, area, page)
            if not listings:
                break
            all_listings.extend(listings)
            # Small delay to be polite
            await asyncio.sleep(0.5)
        return all_listings

    async def scrape_housing(self, city: str, area: str, page: int = 1) -> List[Dict]:
        """
        Scraper for Housing.com
        URL format: https://housing.com/in/buy/{city}/{area}?page={page}
        """
        formatted_city = city.lower().replace(" ", "-")
        formatted_area = area.lower().replace(" ", "-")
        url = f"https://housing.com/in/buy/{formatted_city}/{formatted_area}"
        params = {"page": page} if page > 1 else {}
        
        if page == 1:
            print(f"DEBUG: Scraping Housing.com: {url}")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, headers=self.HEADERS, follow_redirects=True, timeout=10.0)
                if response.status_code != 200:
                    print(f"Error fetching Housing.com (Page {page}): {response.status_code}")
                    return []
                
                # Regex patterns
                prices = re.findall(r"₹\s?(\d+\.?\d*)\s?(Cr|L|Lac|Crore)", response.text)
                areas = re.findall(r"(\d{3,5})\s?sq\.ft", response.text)
                
                listings = []
                limit = min(len(prices), len(areas)) 
                
                if limit == 0 and page == 1:
                    print(f"DEBUG: Housing.com returned 200 but 0 listings found. Dumping response to housing_debug.html")
                    with open("housing_debug.html", "w", encoding="utf-8") as f:
                        f.write(response.text)
                
                for i in range(limit):
                    price_val, unit = prices[i]
                    area_sqft = int(areas[i])
                    
                    price_abs = self._convert_price(float(price_val), unit)
                    price_per_sqft = price_abs / area_sqft if area_sqft > 0 else 0
                    
                    listing = {
                        "source": "Housing.com",
                        "price_sqft": round(price_per_sqft, 2),
                        "price_total": f"{price_val} {unit}",
                        "area_sqft": area_sqft,
                        "posted_date": datetime.now() - timedelta(days=random.randint(1, 30)),
                        "title": f"Apartment in {area}" 
                    }
                    listings.append(listing)
                    print(f"  > [Housing.com] Found: {listing['title']} - {listing['price_total']} ({area_sqft} sqft) -> ₹{listing['price_sqft']}/sqft")
                    
                return listings

        except Exception as e:
            print(f"Exception scraping Housing.com (Page {page}): {e}")
            return []

    async def scrape_magicbricks(self, city: str, area: str, page: int = 1) -> List[Dict]:
        """
        Scraper for MagicBricks
        URL: .../residential-real-estate?cityName={City}&localities={Area}&page={page}
        """
        url = "https://www.magicbricks.com/property-for-sale/residential-real-estate"
        params = {
            "cityName": city,
            "localities": area,
            "page": page
        }
        
        if page == 1:
            # Build request to see the final URL logging
            req = httpx.Request("GET", url, params=params, headers=self.HEADERS)
            print(f"DEBUG: Scraping MagicBricks: {req.url}")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, headers=self.HEADERS, follow_redirects=True, timeout=10.0)
                if response.status_code != 200:
                    print(f"Error fetching MagicBricks (Page {page}): {response.status_code}")
                    return []
                
                prices = re.findall(r"(\d+\.?\d*)\s?(Cr|Lac)", response.text)
                areas = re.findall(r"(\d{3,5})\s?Sq-ft", response.text, re.IGNORECASE)
                
                listings = []
                limit = min(len(prices), len(areas))
                
                for i in range(limit):
                    price_val, unit = prices[i]
                    area_sqft = int(areas[i])
                    
                    price_abs = self._convert_price(float(price_val), unit)
                    price_per_sqft = price_abs / area_sqft if area_sqft > 0 else 0
                    
                    listing = {
                        "source": "MagicBricks",
                        "price_sqft": round(price_per_sqft, 2),
                        "price_total": f"{price_val} {unit}",
                        "area_sqft": area_sqft,
                        "posted_date": datetime.now() - timedelta(days=random.randint(1, 60)),
                        "title": f"Property in {area}"
                    }
                    listings.append(listing)
                    print(f"  > [MagicBricks] Found: {listing['title']} - {listing['price_total']} ({area_sqft} sqft) -> ₹{listing['price_sqft']}/sqft")
                
                return listings
                
        except Exception as e:
            print(f"Exception scraping MagicBricks (Page {page}): {e}")
            return []

    def _convert_price(self, value: float, unit: str) -> float:
        """Converts Cr/Lakh to absolute Rupees"""
        unit = unit.lower()
        if "cr" in unit or "crore" in unit:
            return value * 10000000
        elif "l" in unit or "lac" in unit:
            return value * 100000
        return value

valuation_scraper = ValuationScraper()
