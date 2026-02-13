import pandas as pd
import os
from typing import List, Dict, Any, TypedDict, Optional
from pydantic import BaseModel, Field

class PricingAgentState(TypedDict):
    selected_rfp: Dict[str, Any]
    technical_proposal: List[Dict[str, Any]]
    final_proposal: Optional[Dict[str, Any]]
    error: Optional[str]

# Centralized pricing data paths
PRODUCT_PRICING_PATH = "data/product_pricing.csv"
SERVICE_PRICING_PATH = "data/service_pricing.csv"

def load_pricing_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Centralized CSV loading with validation.
    Raises explicit errors if files are missing.
    """
    if not os.path.exists(PRODUCT_PRICING_PATH):
        raise FileNotFoundError(f"Product pricing file not found: {PRODUCT_PRICING_PATH}")
    
    if not os.path.exists(SERVICE_PRICING_PATH):
        raise FileNotFoundError(f"Service pricing file not found: {SERVICE_PRICING_PATH}")
    
    try:
        product_df = pd.read_csv(PRODUCT_PRICING_PATH)
        service_df = pd.read_csv(SERVICE_PRICING_PATH)
        
        # Validate required columns
        if "sku_id" not in product_df.columns or "unit_price" not in product_df.columns:
            raise ValueError("product_pricing.csv must have 'sku_id' and 'unit_price' columns")
        
        if "test_name" not in service_df.columns or "cost" not in service_df.columns:
            raise ValueError("service_pricing.csv must have 'test_name' and 'cost' columns")
        
        return product_df, service_df
    
    except Exception as e:
        raise Exception(f"Failed to load pricing data: {e}")


def get_product_price(sku: str, product_df: pd.DataFrame) -> tuple[float, str]:
    """
    Get price for a SKU. Returns (price, status).
    - If found: (price, "OK")
    - If not found: (0.0, "PRICE_ON_REQUEST")
    """
    if not sku:
        return 0.0, "MISSING_SKU"
    
    price_row = product_df[product_df['sku_id'] == sku]
    
    if not price_row.empty:
        unit_price = float(price_row.iloc[0]['unit_price'])
        return unit_price, "OK"
    else:
        # SKU not in pricing database
        return 0.0, "PRICE_ON_REQUEST"

def pricing_agent(state: PricingAgentState) -> PricingAgentState:
    """
    Pricing Agent Node (REFACTORED FOR SAFETY AND CORRECTNESS):
    
    CRITICAL RULES:
    1. REJECTED items (decision=REJECT) must NOT be included in totals
       OR must be marked as "Indicative pricing only - technical non-compliance"
    2. Quantity is applied here (unit_price * quantity_meters)
    3. Missing SKU price produces "PRICE_ON_REQUEST" warning
    4. All pricing is 100% deterministic Python math
    """
    print("Pricing Agent: Starting pricing calculation...")
    
    tech_proposal = state.get("technical_proposal", [])
    rfp_data = state.get("selected_rfp", {})
    testing_reqs_text = rfp_data.get("testing_requirements", "").lower()
    
    if not tech_proposal:
        return {**state, "error": "No technical proposal to price."}

    # Load pricing data with validation
    try:
        product_df, service_df = load_pricing_data()
    except Exception as e:
        return {**state, "error": str(e)}

    # 1. Calculate Material Costs (100% Python math)
    line_items = []
    total_material_cost = 0.0
    total_indicative_cost = 0.0  # Separate tracking for non-compliant items
    warnings = []
    
    for item in tech_proposal:
        sku = item.get("recommended_sku")
        rfp_item_name = item.get("rfp_item")
        decision = item.get("decision", "UNKNOWN")
        quantity_meters = item.get("quantity_meters", None)
        
        if not sku:
            # No SKU recommended (e.g., no candidates found)
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} - No Product Recommended",
                "cost": 0.0,
                "status": "NOT_AVAILABLE",
                "decision": decision
            })
            warnings.append(f"No product recommendation for: {rfp_item_name}")
            continue
        
        # Get base unit price using centralized function
        unit_price, status = get_product_price(sku, product_df)
        
        # Apply quantity if available (CRITICAL: quantity used ONLY for pricing, not matching)
        if quantity_meters and quantity_meters > 0:
            total_price = unit_price * quantity_meters
            description_suffix = f" ({quantity_meters} meters)"
        else:
            total_price = unit_price
            description_suffix = ""
        
        # CRITICAL: Handle REJECTED items differently
        if decision == "REJECT":
            # Rejected items are priced but marked as indicative only
            if status == "OK":
                line_items.append({
                    "type": "Material",
                    "description": f"{rfp_item_name} (SKU: {sku}){description_suffix} - INDICATIVE ONLY (REJECTED)",
                    "cost": total_price,
                    "status": "REJECTED_INDICATIVE",
                    "decision": decision
                })
                total_indicative_cost += total_price
                warnings.append(f"REJECTED: {rfp_item_name} - Technical non-compliance. Pricing is indicative only.")
            else:
                line_items.append({
                    "type": "Material",
                    "description": f"{rfp_item_name} (SKU: {sku}){description_suffix} - PRICE ON REQUEST (REJECTED)",
                    "cost": 0.0,
                    "status": "REJECTED_PRICE_ON_REQUEST",
                    "decision": decision
                })
                warnings.append(f"REJECTED: {rfp_item_name} - Price not available for non-compliant SKU: {sku}")
        
        elif decision in ["ACCEPT", "FLAG_FOR_REVIEW"]:
            # Accepted or flagged items are included in normal pricing
            if status == "OK":
                line_items.append({
                    "type": "Material",
                    "description": f"{rfp_item_name} (SKU: {sku}){description_suffix}",
                    "cost": total_price,
                    "status": "OK",
                    "decision": decision
                })
                total_material_cost += total_price
                
                if decision == "FLAG_FOR_REVIEW":
                    warnings.append(f"FLAGGED FOR REVIEW: {rfp_item_name} - Partial spec match. Manual review recommended.")
                    
            elif status == "PRICE_ON_REQUEST":
                line_items.append({
                    "type": "Material",
                    "description": f"{rfp_item_name} (SKU: {sku}){description_suffix} - PRICE ON REQUEST",
                    "cost": 0.0,
                    "status": "PRICE_ON_REQUEST",
                    "decision": decision
                })
                warnings.append(f"Price not available for SKU: {sku}")
            else:
                line_items.append({
                    "type": "Material",
                    "description": f"{rfp_item_name} - MISSING SKU",
                    "cost": 0.0,
                    "status": "ERROR",
                    "decision": decision
                })
                warnings.append(f"Missing SKU for: {rfp_item_name}")
        
        else:
            # Unknown decision state - treat as error
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} (SKU: {sku}){description_suffix} - UNKNOWN STATUS",
                "cost": 0.0,
                "status": "ERROR",
                "decision": decision
            })
            warnings.append(f"Unknown decision status for: {rfp_item_name}")

    # 2. Calculate Testing Costs (Deterministic Keyword Matching)
    total_testing_cost = 0.0
    matched_tests = []
    
    if testing_reqs_text:
        print("Pricing Agent: Mapping testing requirements using keyword matching...")
        
        for _, row in service_df.iterrows():
            test_name = row['test_name']
            cost = float(row['cost'])
            
            # Extract keywords from test name
            # Remove common words like "Test", make lowercase, split
            keywords = [
                k for k in test_name.lower().replace("test", "").split() 
                if len(k) > 2  # Only significant keywords
            ]
            
            # Check if ALL keywords exist in the requirement text
            # This is strict to avoid false positives
            if keywords and all(k in testing_reqs_text for k in keywords):
                line_items.append({
                    "type": "Service",
                    "description": f"Testing: {test_name}",
                    "cost": cost,
                    "status": "OK"
                })
                total_testing_cost += cost
                matched_tests.append(test_name)
                print(f"   -> Matched: {test_name}")
        
        if not matched_tests:
            warnings.append("No testing services matched. Manual review required.")

    total_project_cost = total_material_cost + total_testing_cost
    
    final_proposal = {
        "rfp_title": rfp_data.get("rfp_title"),
        "summary": rfp_data.get("summary"),
        "line_items": line_items,
        "total_material_cost": total_material_cost,
        "total_indicative_cost": total_indicative_cost,  # NEW: Track rejected item prices separately
        "total_testing_cost": total_testing_cost,
        "total_project_cost": total_project_cost,
        "currency": "USD",
        "warnings": warnings,  # Explicit warnings
        "matched_tests": matched_tests  # Transparency
    }
    
    print(f"Pricing Agent: Compliant items cost: ${total_material_cost:.2f}")
    if total_indicative_cost > 0:
        print(f"Pricing Agent: Rejected items (indicative): ${total_indicative_cost:.2f}")
    if warnings:
        print(f"Pricing Agent: {len(warnings)} warning(s) - see final report")
    
    return {**state, "final_proposal": final_proposal}
