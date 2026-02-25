from typing import List, Dict
from datetime import datetime

class ValuationCalculator:
    def calculate_weighted_cma(self, listings: List[Dict], target_lat=None, target_lon=None) -> Dict:
        """
        Implements the Weighted Comparative Market Analysis (CMA) formula.
        Price_final = Sum(Price * W_sim * W_rec) / Sum(W_sim * W_rec) * (1 - Margin)
        """
        if not listings:
            return {"estimated_price_sqft": 0, "listings_count": 0}

        weighted_price_sum = 0
        total_weight = 0
        margin_negotiation = 0.05  # 5% margin
        
        for listing in listings:
            price = listing["price_sqft"]
            posted_date = listing["posted_date"]
            
            # 1. Recency Weight (W_rec)
            # Newer listings get higher weight.
            days_old = (datetime.now() - posted_date).days
            if days_old <= 30:
                w_rec = 1.0
            elif days_old <= 90:
                w_rec = 0.8
            elif days_old <= 180:
                w_rec = 0.6
            else:
                w_rec = 0.4
            
            # 2. Similarity Weight (W_sim)
            # For now, we assume all scraped listings are relatively similar (0.8).
            # If we had feature data (e.g. pool, gym), we'd calculate this dynamically.
            w_sim = 0.8 
            
            weight = w_sim * w_rec
            weighted_price_sum += price * weight
            total_weight += weight
            
        if total_weight == 0:
            return {"estimated_price_sqft": 0, "listings_count": 0}
            
        avg_weighted_price = weighted_price_sum / total_weight
        final_price = avg_weighted_price * (1 - margin_negotiation)
        
        return {
            "estimated_price_sqft": round(final_price, 2),
            "listings_processed": len(listings),
            "calculation_method": "Weighted CMA"
        }

    def determine_price_direction(self, listings: List[Dict], cagr_rate: float = 0.08) -> Dict:
        """
        Determines if price is High/Low based on Absorption Rate and CAGR.
        Absorption Rate = New Listings (<30 days) / Old Listings (>90 days)
        """
        new_listings = 0
        old_listings = 0
        
        for l in listings:
            days_old = (datetime.now() - l["posted_date"]).days
            if days_old < 30:
                new_listings += 1
            elif days_old > 90:
                old_listings += 1
        
        # Avoid division by zero
        if old_listings == 0:
            absorption_rate = 2.0 # High absorption assumed if no old stock
        else:
            absorption_rate = new_listings / old_listings
            
        # Logic
        direction = "Stable"
        signal = "Neutral"
        
        if absorption_rate > 1.5:
            direction = "Upward"
            signal = "High Demand (Low Inventory)"
        elif absorption_rate < 0.5:
            direction = "Downward"
            signal = "Over-supply (High Inventory)"
            
        # CAGR Check
        bank_rate = 0.075
        if cagr_rate > bank_rate:
            growth_phase = "High Growth"
        else:
            growth_phase = "Moderate/Low Growth"
            
        return {
            "direction": direction,
            "signal": signal,
            "absorption_rate": round(absorption_rate, 2),
            "growth_phase": growth_phase
        }

valuation_calculator = ValuationCalculator()
