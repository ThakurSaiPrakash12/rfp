"""
Dashboard API Endpoints
Expose RFP processing state for frontend dashboard.

Endpoints:
- GET /api/rfp/dashboard - List all RFPs with stats
- GET /api/rfp/{rfp_id} - Get single RFP details
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from backend.state_manager import RFPStateManager

router = APIRouter(prefix="/api/rfp", tags=["dashboard"])


def _calculate_status(rfp_data: dict) -> str:
    """
    Determine RFP status based on current stage.
    
    Mapping:
    - discovery/sales_complete/technical_complete → in_progress
    - completed → ready
    - failed → needs_review or needs_review
    """
    stage = rfp_data.get("current_stage", "")
    error = rfp_data.get("error")
    
    if error:
        return "needs_review"
    
    if stage == "completed":
        return "ready"
    
    if stage in ["discovery", "sales", "sales_complete", "technical", "technical_complete"]:
        return "in_progress"
    
    return "new"


def _transform_rfp_to_frontend(rfp_data: dict) -> dict:
    """
    Transform database RFP format to frontend expected format.
    """
    sales_agent = rfp_data.get("sales_agent") or {}
    technical_agent = rfp_data.get("technical_agent") or {}
    pricing_agent = rfp_data.get("pricing_agent") or {}
    
    # Determine agent statuses
    sales_status = "completed" if sales_agent else "pending"
    technical_status = "completed" if technical_agent else "pending"
    pricing_status = "completed" if pricing_agent else "pending"
    
    # Calculate overall confidence
    scores = []
    if sales_agent and "confidence_score" in sales_agent:
        scores.append(sales_agent["confidence_score"])
    if technical_agent and "confidence_score" in technical_agent:
        scores.append(technical_agent["confidence_score"])
    if pricing_agent and "confidence_score" in pricing_agent:
        scores.append(pricing_agent["confidence_score"])
    
    overall_confidence = sum(scores) / len(scores) if scores else 0.0
    
    return {
        "rfp_id": rfp_data.get("rfp_id"),
        "source_url": rfp_data.get("source_url", ""),
        "discovered_at": rfp_data.get("discovered_at", ""),
        "status": _calculate_status(rfp_data),
        "current_stage": rfp_data.get("current_stage", ""),
        "overall_confidence": overall_confidence,
        
        "sales_agent": {
            "status": sales_status,
            "timestamp": sales_agent.get("timestamp"),
            "rfp_title": sales_agent.get("rfp_title", ""),
            "due_date": sales_agent.get("due_date"),
            "summary": sales_agent.get("summary", ""),
            "products_required": sales_agent.get("products_required", ""),
            "testing_requirements": sales_agent.get("testing_requirements", ""),
            "confidence_score": sales_agent.get("confidence_score"),
            "error": sales_agent.get("error")
        } if sales_agent else {
            "status": "pending",
            "timestamp": None,
            "rfp_title": "",
            "due_date": None,
            "summary": "",
            "products_required": "",
            "testing_requirements": "",
            "confidence_score": None,
            "error": None
        },
        
        "technical_agent": {
            "status": technical_status,
            "timestamp": technical_agent.get("timestamp"),
            "matched_skus": technical_agent.get("matched_skus", []),
            "unmapped_requirements": technical_agent.get("unmapped_requirements", []),
            "confidence_score": technical_agent.get("confidence_score"),
            "error": technical_agent.get("error")
        } if technical_agent else {
            "status": "pending",
            "timestamp": None,
            "matched_skus": [],
            "unmapped_requirements": [],
            "confidence_score": None,
            "error": None
        },
        
        "pricing_agent": {
            "status": pricing_status,
            "timestamp": pricing_agent.get("timestamp"),
            "line_items": pricing_agent.get("line_items", []),
            "total_base_cost": pricing_agent.get("total_base_cost", 0),
            "testing_costs": pricing_agent.get("testing_costs", 0),
            "logistics_costs": pricing_agent.get("logistics_costs", 0),
            "total_estimated_quote": pricing_agent.get("total_estimated_quote", 0),
            "assumptions": pricing_agent.get("assumptions", []),
            "confidence_score": pricing_agent.get("confidence_score"),
            "error": pricing_agent.get("error")
        } if pricing_agent else {
            "status": "pending",
            "timestamp": None,
            "line_items": [],
            "total_base_cost": 0,
            "testing_costs": 0,
            "logistics_costs": 0,
            "total_estimated_quote": 0,
            "assumptions": [],
            "confidence_score": None,
            "error": None
        }
    }


@router.get("/dashboard")
def get_rfp_dashboard():
    """
    Get all RFPs with processing status.
    
    Returns:
    {
        "rfps": [...],
        "processing_status": {
            "total": number,
            "new": number,
            "in_progress": number,
            "ready": number,
            "needs_review": number
        },
        "timestamp": ISO8601
    }
    """
    try:
        all_rfps = RFPStateManager.get_all_rfps()
        transformed_rfps = [_transform_rfp_to_frontend(rfp) for rfp in all_rfps]
        
        # Calculate statistics
        statuses = [_calculate_status(rfp) for rfp in all_rfps]
        
        stats = {
            "total": len(all_rfps),
            "new": statuses.count("new"),
            "in_progress": statuses.count("in_progress"),
            "ready": statuses.count("ready"),
            "needs_review": statuses.count("needs_review")
        }
        
        return {
            "rfps": transformed_rfps,
            "processing_status": stats,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve RFP dashboard: {str(e)}"
        )


@router.get("/{rfp_id}")
def get_rfp_detail(rfp_id: str):
    """
    Get RFP details including all agent results.
    
    Returns:
    {
        "rfp_id": string,
        "status": string,
        "sales_agent": {...},
        "technical_agent": {...},
        "pricing_agent": {...},
        ...
    }
    """
    try:
        rfp_data = RFPStateManager.get_rfp(rfp_id)
        
        if not rfp_data:
            raise HTTPException(
                status_code=404,
                detail=f"RFP {rfp_id} not found"
            )
        
        return _transform_rfp_to_frontend(rfp_data)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve RFP {rfp_id}: {str(e)}"
        )
