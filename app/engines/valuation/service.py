from .scraper import valuation_scraper
from .calculator import valuation_calculator

class ValuationService:
    async def process(self, lat: float, lon: float, city: str = "Bangalore", area: str = "Whitefield"):
        """
        Orchestrates the valuation process:
        1. Access Data (Scrape)
        2. Calculate (CMA + Directions)
        """
        # 1. Scrape Data
        listings = await valuation_scraper.fetch_listings(city, area)
        
        # Fallback if scraping fails completely (prevent crash)
        if not listings:
            print(f"WARNING: No listings found for {area}, {city}. Using fallback data for calculation.")
            # We can either return 0 or mock data. Let's return 0 to be honest about the scraper.
            # Or if user strictly wants values, we could re-enable the mock generator here.
            pass
        
        # 2. Run Calculations
        cma_result = valuation_calculator.calculate_weighted_cma(listings)
        direction_result = valuation_calculator.determine_price_direction(listings)
        
        # Convert datetimes to strings for JSON serialization
        comparables = []
        for l in listings[:3]:
            comp = l.copy()
            if "posted_date" in comp:
                comp["posted_date"] = comp["posted_date"].isoformat()
            comparables.append(comp)

        return {
            "estimated_value_sqft": cma_result["estimated_price_sqft"],
            "listings_analyzed": cma_result["listings_processed"],
            "market_trend": direction_result["direction"],
            "market_signal": direction_result["signal"],
            "growth_phase": direction_result["growth_phase"],
            "comparables": comparables
        }

valuation_engine = ValuationService()
