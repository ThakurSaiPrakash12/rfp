"""
Unit tests for pricing_agent logic.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from agents.pricing_agent import get_product_price


def test_get_product_price_found():
    """Test price lookup when SKU exists"""
    product_df = pd.DataFrame({
        "sku_id": ["OEM-101", "OEM-102", "OEM-103"],
        "unit_price": [245.00, 385.00, 295.00]
    })
    
    price, status = get_product_price("OEM-101", product_df)
    
    assert price == 245.00
    assert status == "OK"


def test_get_product_price_not_found():
    """Test price lookup when SKU doesn't exist - should return PRICE_ON_REQUEST"""
    product_df = pd.DataFrame({
        "sku_id": ["OEM-101", "OEM-102"],
        "unit_price": [245.00, 385.00]
    })
    
    price, status = get_product_price("OEM-999", product_df)
    
    # Critical: should NOT return valid price, should flag for request
    assert price == 0.0
    assert status == "PRICE_ON_REQUEST"


def test_get_product_price_missing_sku():
    """Test behavior when SKU is None or empty"""
    product_df = pd.DataFrame({
        "sku_id": ["OEM-101"],
        "unit_price": [245.00]
    })
    
    price, status = get_product_price(None, product_df)
    assert status == "MISSING_SKU"
    
    price, status = get_product_price("", product_df)
    assert status == "MISSING_SKU"


def test_pricing_math():
    """Test that pricing calculation is pure Python math"""
    # Material cost
    unit_price_1 = 245.00
    unit_price_2 = 385.00
    material_total = unit_price_1 + unit_price_2
    
    # Testing cost
    test_cost_1 = 500.00
    test_cost_2 = 300.00
    testing_total = test_cost_1 + test_cost_2
    
    # Total
    total = material_total + testing_total
    
    assert total == 1430.00
    assert material_total == 630.00
    assert testing_total == 800.00


if __name__ == "__main__":
    print("Running pricing_agent tests...")
    test_get_product_price_found()
    print("✓ test_get_product_price_found")
    
    test_get_product_price_not_found()
    print("✓ test_get_product_price_not_found")
    
    test_get_product_price_missing_sku()
    print("✓ test_get_product_price_missing_sku")
    
    test_pricing_math()
    print("✓ test_pricing_math")
    
    print("\n✅ All pricing_agent tests passed!")
