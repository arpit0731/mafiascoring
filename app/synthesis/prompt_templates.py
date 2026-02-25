RISK_ASSESSMENT_PROMPT = """
You are an expert Credit Manager and Property Valuer. 
Analyze the following property data collected from various automated engines and provide a detailed risk assessment.

Property Location: {address} (Lat: {lat}, Lon: {lon})

--- Data from Spatial Engine ---
{spatial_data}

--- Data from Vision Engine ---
{vision_data}

--- Data from Valuation Engine ---
{valuation_data}

--- Historical/Policy Context (RAG) ---
{context_data}

Based on this, generate:
1. A Weighted Risk Score (0-100, where 100 is high risk).
2. A Property Health Score (0-10, where 10 is excellent condition).
3. A concise executive summary for a Credit Manager.
4. Red flags if any.

Output as JSON.
"""
