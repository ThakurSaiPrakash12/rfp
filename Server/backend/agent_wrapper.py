"""
Agent State Wrapper
Wraps agent execution to capture state transitions without modifying agent logic.

DESIGN:
- Captures state before agent runs (pending)
- Captures state after agent completes (completed/failed)
- Extracts results from agent output
- Updates database transparently
- Agent code completely untouched
"""

from typing import Any, Dict, Optional
from backend.state_manager import RFPStateManager
import uuid


def get_or_generate_rfp_id(state: Dict[str, Any]) -> str:
    """
    Get RFP ID from state or generate one.
    RFP ID is stable across all agents for same URL.
    """
    if "_rfp_id" in state:
        return state["_rfp_id"]
    
    # Generate stable ID from first URL
    urls = state.get("urls", [])
    if urls:
        # Use hash of URL for stable ID
        import hashlib
        url_hash = hashlib.md5(urls[0].encode()).hexdigest()[:8]
        rfp_id = f"rfp-{url_hash}"
        state["_rfp_id"] = rfp_id
        return rfp_id
    
    # Fallback
    rfp_id = f"rfp-{uuid.uuid4().hex[:8]}"
    state["_rfp_id"] = rfp_id
    return rfp_id


def wrap_sales_agent(original_agent):
    """
    Wrap sales agent to track state.
    Captures: RFP metadata, confidence score.
    """
    def wrapped_sales_agent(state: Dict[str, Any]) -> Dict[str, Any]:
        rfp_id = get_or_generate_rfp_id(state)
        source_url = state.get("urls", [""])[0]
        
        # Initialize RFP record
        RFPStateManager.create_or_get_rfp(rfp_id, source_url)
        RFPStateManager.update_agent_start(rfp_id, "sales")
        
        try:
            # Call original agent
            result = original_agent(state)
            
            # Extract results for state storage
            selected_rfp = result.get("selected_rfp", {})
            confidence = selected_rfp.get("confidence_score", 0.0)
            
            # Prepare agent result for storage
            agent_result = {
                "status": "completed",
                "timestamp": datetime_now_iso(),
                "rfp_title": selected_rfp.get("rfp_title", ""),
                "due_date": selected_rfp.get("due_date"),
                "summary": selected_rfp.get("summary", ""),
                "products_required": selected_rfp.get("products_required", ""),
                "testing_requirements": selected_rfp.get("testing_requirements", ""),
                "confidence_score": confidence,
                "error": None
            }
            
            RFPStateManager.update_agent_complete(
                rfp_id, "sales", agent_result, confidence
            )
            
            return result
        
        except Exception as e:
            error_msg = str(e)
            RFPStateManager.mark_error(rfp_id, error_msg, "sales_failed")
            raise
    
    return wrapped_sales_agent


def wrap_tech_agent(original_agent):
    """
    Wrap technical agent to track state.
    Captures: SKU matches, unmapped requirements, confidence.
    """
    def wrapped_tech_agent(state: Dict[str, Any]) -> Dict[str, Any]:
        rfp_id = get_or_generate_rfp_id(state)
        RFPStateManager.update_agent_start(rfp_id, "technical")
        
        try:
            # Call original agent
            result = original_agent(state)
            
            # Extract results for state storage
            technical_proposal = result.get("technical_proposal", [])
            
            # Calculate confidence from SKU matches
            if technical_proposal:
                match_scores = [
                    item.get("spec_match_percent", 0) / 100
                    for item in technical_proposal
                ]
                confidence = sum(match_scores) / len(match_scores) if match_scores else 0
            else:
                confidence = 0.0
            
            # Prepare agent result for storage
            agent_result = {
                "status": "completed",
                "timestamp": datetime_now_iso(),
                "matched_skus": [
                    {
                        "sku_id": item.get("recommended_sku", ""),
                        "product_name": item.get("product_name", ""),
                        "rfp_requirement": item.get("rfp_item", ""),
                        "confidence_score": (item.get("spec_match_percent", 0) / 100),
                        "justification": item.get("justification", ""),
                        "gap_analysis": item.get("gap", ""),
                        "is_new_mto": item.get("is_mto", False)
                    }
                    for item in technical_proposal
                ],
                "unmapped_requirements": result.get("unmapped_requirements", []),
                "confidence_score": confidence,
                "error": None
            }
            
            RFPStateManager.update_agent_complete(
                rfp_id, "technical", agent_result, confidence
            )
            
            return result
        
        except Exception as e:
            error_msg = str(e)
            RFPStateManager.mark_error(rfp_id, error_msg, "technical_failed")
            raise
    
    return wrapped_tech_agent


def wrap_pricing_agent(original_agent):
    """
    Wrap pricing agent to track state.
    Captures: Line items, total quote, assumptions, confidence.
    """
    def wrapped_pricing_agent(state: Dict[str, Any]) -> Dict[str, Any]:
        rfp_id = get_or_generate_rfp_id(state)
        RFPStateManager.update_agent_start(rfp_id, "pricing")
        
        try:
            # Call original agent
            result = original_agent(state)
            
            # Extract results for state storage
            final_proposal = result.get("final_proposal", {})
            
            # Prepare agent result for storage
            agent_result = {
                "status": "completed",
                "timestamp": datetime_now_iso(),
                "line_items": final_proposal.get("line_items", []),
                "total_base_cost": final_proposal.get("total_base_cost", 0),
                "testing_costs": final_proposal.get("testing_costs", 0),
                "logistics_costs": final_proposal.get("logistics_costs", 0),
                "total_estimated_quote": final_proposal.get("total_estimated_quote", 0),
                "assumptions": final_proposal.get("assumptions", []),
                "confidence_score": final_proposal.get("confidence_score", 0.85),
                "error": None
            }
            
            RFPStateManager.update_agent_complete(
                rfp_id, "pricing", agent_result, 
                final_proposal.get("confidence_score", 0.85)
            )
            
            return result
        
        except Exception as e:
            error_msg = str(e)
            RFPStateManager.update_agent_complete(
                rfp_id, "pricing", 
                {"status": "failed", "error": error_msg},
                error=error_msg
            )
            raise
    
    return wrapped_pricing_agent


def datetime_now_iso():
    """Return current timestamp in ISO format."""
    from datetime import datetime
    return datetime.utcnow().isoformat() + "Z"
