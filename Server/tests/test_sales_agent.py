"""
Unit tests for sales_agent date filtering logic.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from datetime import datetime, timedelta
from agents.sales_agent import is_rfp_within_date_window, RFP_DUE_DATE_WINDOW_DAYS


def test_is_rfp_within_date_window_valid():
    """Test that RFPs within 90 days are accepted"""
    today = datetime.now()
    
    # Tomorrow - should be valid
    tomorrow = today + timedelta(days=1)
    assert is_rfp_within_date_window(tomorrow) == True
    
    # 45 days from now - should be valid
    mid_window = today + timedelta(days=45)
    assert is_rfp_within_date_window(mid_window) == True
    
    # Exactly 90 days - should be valid (edge case)
    exactly_90 = today + timedelta(days=90)
    assert is_rfp_within_date_window(exactly_90) == True


def test_is_rfp_within_date_window_invalid():
    """Test that RFPs outside 90 day window are rejected"""
    today = datetime.now()
    
    # Yesterday - should be invalid (past)
    yesterday = today - timedelta(days=1)
    assert is_rfp_within_date_window(yesterday) == False
    
    # 91 days from now - should be invalid (too far future)
    too_far = today + timedelta(days=91)
    assert is_rfp_within_date_window(too_far) == False
    
    # 6 months ago - should be invalid
    six_months_ago = today - timedelta(days=180)
    assert is_rfp_within_date_window(six_months_ago) == False


def test_is_rfp_within_date_window_none():
    """Test that None date is rejected"""
    assert is_rfp_within_date_window(None) == False


def test_custom_window():
    """Test that custom window parameter works"""
    today = datetime.now()
    
    # 45 days from now with 30-day window - should be invalid
    date_45_days = today + timedelta(days=45)
    assert is_rfp_within_date_window(date_45_days, window_days=30) == False
    
    # 15 days from now with 30-day window - should be valid
    date_15_days = today + timedelta(days=15)
    assert is_rfp_within_date_window(date_15_days, window_days=30) == True


if __name__ == "__main__":
    print("Running sales_agent tests...")
    test_is_rfp_within_date_window_valid()
    print("✓ test_is_rfp_within_date_window_valid")
    
    test_is_rfp_within_date_window_invalid()
    print("✓ test_is_rfp_within_date_window_invalid")
    
    test_is_rfp_within_date_window_none()
    print("✓ test_is_rfp_within_date_window_none")
    
    test_custom_window()
    print("✓ test_custom_window")
    
    print("\n✅ All sales_agent tests passed!")
