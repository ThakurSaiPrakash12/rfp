"""
Unit tests for tech_agent deterministic scoring logic.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.tech_agent import calculate_match_score, normalize_spec_value, THRESHOLD_ACCEPT, THRESHOLD_FLAG_FOR_REVIEW


def test_calculate_match_score_perfect_match():
    """Test 100% match when all required specs are met"""
    required_specs = [
        {"spec_name": "voltage_rating", "required_value": "600V", "is_required": True},
        {"spec_name": "conductor_material", "required_value": "copper", "is_required": True},
        {"spec_name": "temperature_rating", "required_value": "90C", "is_required": True},
    ]
    
    spec_matches = {
        "voltage_rating": True,
        "conductor_material": True,
        "temperature_rating": True
    }
    
    result = calculate_match_score(required_specs, spec_matches)
    
    assert result["match_percent"] == 100.0
    assert result["matched_required"] == 3
    assert result["total_required"] == 3
    assert result["decision"] == "ACCEPT"


def test_calculate_match_score_partial_match():
    """Test 66% match (FLAG_FOR_REVIEW)"""
    required_specs = [
        {"spec_name": "voltage_rating", "required_value": "600V", "is_required": True},
        {"spec_name": "conductor_material", "required_value": "copper", "is_required": True},
        {"spec_name": "temperature_rating", "required_value": "90C", "is_required": True},
    ]
    
    spec_matches = {
        "voltage_rating": True,
        "conductor_material": True,
        "temperature_rating": False  # Failed this one
    }
    
    result = calculate_match_score(required_specs, spec_matches)
    
    assert result["match_percent"] == 66.67
    assert result["matched_required"] == 2
    assert result["total_required"] == 3
    assert result["decision"] == "FLAG_FOR_REVIEW"


def test_calculate_match_score_reject():
    """Test low match percentage (REJECT)"""
    required_specs = [
        {"spec_name": "voltage_rating", "required_value": "600V", "is_required": True},
        {"spec_name": "conductor_material", "required_value": "copper", "is_required": True},
        {"spec_name": "temperature_rating", "required_value": "90C", "is_required": True},
    ]
    
    spec_matches = {
        "voltage_rating": False,
        "conductor_material": False,
        "temperature_rating": True  # Only 1 match
    }
    
    result = calculate_match_score(required_specs, spec_matches)
    
    assert result["match_percent"] == 33.33
    assert result["matched_required"] == 1
    assert result["total_required"] == 3
    assert result["decision"] == "REJECT"


def test_calculate_match_score_optional_specs_ignored():
    """Test that OPTIONAL specs don't affect scoring"""
    required_specs = [
        {"spec_name": "voltage_rating", "required_value": "600V", "is_required": True},
        {"spec_name": "conductor_material", "required_value": "copper", "is_required": True},
        {"spec_name": "color", "required_value": "black", "is_required": False},  # OPTIONAL
    ]
    
    spec_matches = {
        "voltage_rating": True,
        "conductor_material": True,
        "color": False  # Failed optional - should not affect score
    }
    
    result = calculate_match_score(required_specs, spec_matches)
    
    # Score should be 100% because only required specs count
    assert result["match_percent"] == 100.0
    assert result["matched_required"] == 2
    assert result["total_required"] == 2
    assert result["decision"] == "ACCEPT"


def test_normalize_spec_value():
    """Test spec normalization"""
    assert "flame retardant" in normalize_spec_value("fire resistant")
    assert "copper" in normalize_spec_value("Cu")
    assert "aluminum" in normalize_spec_value("Al")
    assert "90c" in normalize_spec_value("90°C")
    assert "90c" in normalize_spec_value("90 C")


if __name__ == "__main__":
    print("Running tech_agent tests...")
    test_calculate_match_score_perfect_match()
    print("✓ test_calculate_match_score_perfect_match")
    
    test_calculate_match_score_partial_match()
    print("✓ test_calculate_match_score_partial_match")
    
    test_calculate_match_score_reject()
    print("✓ test_calculate_match_score_reject")
    
    test_calculate_match_score_optional_specs_ignored()
    print("✓ test_calculate_match_score_optional_specs_ignored")
    
    test_normalize_spec_value()
    print("✓ test_normalize_spec_value")
    
    print("\n✅ All tech_agent tests passed!")
