"""
Test runner - runs all unit tests.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def run_all_tests():
    """Run all unit tests"""
    print("="*70)
    print("RUNNING ALL TESTS")
    print("="*70)
    
    try:
        # Import and run test modules
        from tests import test_tech_agent, test_pricing_agent, test_sales_agent
        
        print("\n" + "="*70)
        print("TECH AGENT TESTS")
        print("="*70)
        test_tech_agent.test_calculate_match_score_perfect_match()
        print("✓ test_calculate_match_score_perfect_match")
        
        test_tech_agent.test_calculate_match_score_partial_match()
        print("✓ test_calculate_match_score_partial_match")
        
        test_tech_agent.test_calculate_match_score_reject()
        print("✓ test_calculate_match_score_reject")
        
        test_tech_agent.test_calculate_match_score_optional_specs_ignored()
        print("✓ test_calculate_match_score_optional_specs_ignored")
        
        test_tech_agent.test_normalize_spec_value()
        print("✓ test_normalize_spec_value")
        
        print("\n" + "="*70)
        print("PRICING AGENT TESTS")
        print("="*70)
        test_pricing_agent.test_get_product_price_found()
        print("✓ test_get_product_price_found")
        
        test_pricing_agent.test_get_product_price_not_found()
        print("✓ test_get_product_price_not_found")
        
        test_pricing_agent.test_get_product_price_missing_sku()
        print("✓ test_get_product_price_missing_sku")
        
        test_pricing_agent.test_pricing_math()
        print("✓ test_pricing_math")
        
        print("\n" + "="*70)
        print("SALES AGENT TESTS")
        print("="*70)
        test_sales_agent.test_is_rfp_within_date_window_valid()
        print("✓ test_is_rfp_within_date_window_valid")
        
        test_sales_agent.test_is_rfp_within_date_window_invalid()
        print("✓ test_is_rfp_within_date_window_invalid")
        
        test_sales_agent.test_is_rfp_within_date_window_none()
        print("✓ test_is_rfp_within_date_window_none")
        
        test_sales_agent.test_custom_window()
        print("✓ test_custom_window")
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED!")
        print("="*70)
        
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
