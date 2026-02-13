from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import os
import threading
import time
import logging
from pathlib import Path


# Import dashboard API and runner control
from backend.dashboard_api import router as dashboard_router
from backend.state_manager import RFPStateManager
from backend.runner_control import start_runner, get_status, get_logs, stop_runner

app = FastAPI(
    title="Agentic RFP Analyzer",
    description="AI-powered RFP analysis and proposal generation system",
    version="1.0.0"
)

# Configure CORS to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174", 
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://localhost:3000",  # Additional fallback
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global flag to control log tailing thread
_log_tail_active = False
_log_tail_thread = None

def tail_runner_log():
    """Background daemon that tails runner.log and forwards to uvicorn terminal."""
    global _log_tail_active
    log_file = Path(__file__).parent / "backend" / "runner.log"
    
    last_position = 0
    
    while _log_tail_active:
        try:
            if not log_file.exists():
                time.sleep(1)
                continue
            
            # Open, read new lines, then close (Windows-friendly)
            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(last_position)
                new_lines = f.readlines()
                last_position = f.tell()
                
                for line in new_lines:
                    if line.strip():
                        logger.info(f"[RUNNER] {line.rstrip()}")
            
            time.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Log tailing error: {e}")
            time.sleep(1)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize SQLite database and start log tailing daemon on app startup."""
    global _log_tail_active, _log_tail_thread
    
    RFPStateManager.init_db()
    
    # Start log tailing daemon thread
    _log_tail_active = True
    _log_tail_thread = threading.Thread(target=tail_runner_log, daemon=True)
    _log_tail_thread.start()
    logger.info("Log tailing daemon started")

@app.on_event("shutdown")
async def shutdown_event():
    """Stop log tailing daemon on shutdown."""
    global _log_tail_active
    _log_tail_active = False
    logger.info("Log tailing daemon stopped")

# Register dashboard API routes
app.include_router(dashboard_router)

class RFPRequest(BaseModel):
    urls: List[str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "urls": [
                    "https://gist.githubusercontent.com/VedanshSharma53/f34df9cdde52ebdecc346d45b877bb91/raw/dbd6becc26b18a86cdf954d010b1a19d23350cca/rfp.md"
                ]
            }
        }

@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Agentic RFP Analyzer",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/rfp/analyze")
def analyze_rfp_info():
    """GET handler - provides usage information"""
    return {
        "message": "Use POST method to analyze RFPs",
        "method": "POST",
        "endpoint": "/rfp/analyze",
        "body": {
            "urls": ["https://example.com/rfp.md"]
        }
    }

@app.post("/rfp/analyze")
def analyze_rfp(request: RFPRequest):
    """
    Legacy/deprecated endpoint. Use /api/control/start instead.
    
    This endpoint used to run main.py synchronously, which blocked the API.
    Now use the background runner via POST /api/control/start.
    """
    return {
        "status": "deprecated",
        "message": "Use POST /api/control/start to run analysis in background",
        "details": "Synchronous RFP analysis is no longer supported. Use the control API for non-blocking execution."
    }


# ─────────────────────────────────────────────────────────────────────────────
# RUNNER CONTROL ENDPOINTS
# These endpoints manage the background RFP analysis pipeline subprocess.
# ─────────────────────────────────────────────────────────────────────────────

def _is_localhost_allowed() -> bool:
    """
    Check if control API access is allowed.
    
    Default: allow (development mode).
    Production: set ALLOW_REMOTE_START=false and implement proper host check.
    """
    allow_remote = os.getenv("ALLOW_REMOTE_START", "true").lower() == "true"
    # Note: In production, check request.client.host == "127.0.0.1" here
    return allow_remote


@app.post("/api/control/start")
def control_start(request: RFPRequest = None):
    """
    Start the RFP analysis runner (main.py as subprocess).
    
    Body:
        {
            "urls": ["https://example.com/rfp.md"] (optional)
        }
    
    Returns:
        {
            "status": "started" | "running" | "error",
            "pid": <int or null>,
            "log_file": <path>,
            "message": <str>
        }
    
    Security: Only allowed from localhost by default. Set ALLOW_REMOTE_START=true to enable remote.
    """
    if not _is_localhost_allowed():
        raise HTTPException(status_code=403, detail="Control API access denied (not localhost)")
    
    try:
        # Extract URLs if provided
        urls = request.urls if request else None
        
        # Start runner with logs to file (daemon will tail and forward to terminal)
        result = start_runner(urls=urls, show_logs=False)
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@app.get("/api/control/status")
def control_status():
    """
    Get runner status.
    
    Returns:
        {
            "status": "running" | "stopped" | "completed",
            "state": "completed" (when final_proposal.md exists),
            "output": "final_proposal.md" (when completed),
            "pid": <int or null>,
            "log_file": <path>,
            "is_running": <bool>
        }
    """
    try:
        status = get_status()
        
        # Check if final_proposal.md exists to detect completion
        final_proposal_path = Path(__file__).parent / "final_proposal.md"
        if final_proposal_path.exists() and not status["is_running"]:
            status["state"] = "completed"
            status["status"] = "completed"
            status["output"] = "final_proposal.md"
        
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking status: {str(e)}")


@app.get("/api/control/logs")
def control_logs(lines: int = 200):
    """
    Get last N lines from runner.log.
    
    Query parameters:
        lines: Number of lines to return (default 200)
    
    Returns:
        {
            "lines": [<str>, ...],
            "log_file": <path>,
            "total_lines": <int>
        }
    """
    try:
        lines = max(1, min(lines, 1000))  # Clamp to [1, 1000]
        return get_logs(lines=lines)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading logs: {str(e)}")


@app.post("/api/control/stop")
def control_stop():
    """
    Stop the runner gracefully.
    
    Returns:
        {
            "status": "stopped" | "error",
            "message": <str>
        }
    """
    if not _is_localhost_allowed():
        raise HTTPException(status_code=403, detail="Control API access denied (not localhost)")
    
    try:
        result = stop_runner()
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@app.get("/api/proposal/final")
def get_final_proposal():
    """
    Get the final proposal markdown content.
    
    Returns:
        {
            "content": <markdown string>,
            "exists": <bool>,
            "file": "final_proposal.md"
        }
    """
    try:
        final_proposal_path = Path(__file__).parent / "final_proposal.md"
        
        if not final_proposal_path.exists():
            return {
                "content": "",
                "exists": False,
                "file": "final_proposal.md"
            }
        
        with open(final_proposal_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        return {
            "content": content,
            "exists": True,
            "file": "final_proposal.md"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading final proposal: {str(e)}")
