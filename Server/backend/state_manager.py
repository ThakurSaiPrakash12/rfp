"""
RFP State Management Layer
Persists RFP processing state to SQLite for API access.

DESIGN PRINCIPLES:
- Minimal, explicit state tracking
- Agent logic completely untouched
- State updated at agent boundaries (before/after execution)
- SQLite for reliable concurrent reads
- No modifications to original agent code
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path
import threading

# Database location
DB_PATH = Path(__file__).parent.parent / "rfp_state.db"


class RFPStateManager:
    """Thread-safe SQLite-based state manager for RFP processing."""
    
    _lock = threading.Lock()
    
    @staticmethod
    def init_db():
        """Initialize SQLite database with RFP state table."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rfp_processing (
                    rfp_id TEXT PRIMARY KEY,
                    source_url TEXT,
                    discovered_at TEXT,
                    current_stage TEXT,
                    overall_confidence REAL,
                    sales_agent_result TEXT,
                    technical_agent_result TEXT,
                    pricing_agent_result TEXT,
                    error TEXT,
                    last_updated TEXT
                )
            """)
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def create_or_get_rfp(rfp_id: str, source_url: str) -> Dict[str, Any]:
        """
        Create a new RFP record or get existing one.
        Called when RFP discovery starts.
        """
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            
            # Check if exists
            cursor.execute("SELECT * FROM rfp_processing WHERE rfp_id = ?", (rfp_id,))
            existing = cursor.fetchone()
            
            if not existing:
                cursor.execute("""
                    INSERT INTO rfp_processing 
                    (rfp_id, source_url, discovered_at, current_stage, last_updated)
                    VALUES (?, ?, ?, ?, ?)
                """, (rfp_id, source_url, now, "discovery", now))
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def update_stage(rfp_id: str, stage: str):
        """Update current stage of RFP processing."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            cursor.execute("""
                UPDATE rfp_processing 
                SET current_stage = ?, last_updated = ?
                WHERE rfp_id = ?
            """, (stage, now, rfp_id))
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def update_agent_start(rfp_id: str, stage: str):
        """Update state when agent starts (status = pending/running)."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            cursor.execute("""
                UPDATE rfp_processing 
                SET current_stage = ?, last_updated = ?
                WHERE rfp_id = ?
            """, (stage, now, rfp_id))
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def update_agent_complete(
        rfp_id: str,
        stage: str,
        result: Dict[str, Any],
        confidence_score: Optional[float] = None,
        error: Optional[str] = None
    ):
        """
        Update state when agent completes.
        Saves agent result to database.
        """
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            result_json = json.dumps(result)
            
            # Determine which column to update based on stage
            if stage == "sales":
                cursor.execute("""
                    UPDATE rfp_processing 
                    SET sales_agent_result = ?, current_stage = ?, 
                        overall_confidence = ?, last_updated = ?
                    WHERE rfp_id = ?
                """, (result_json, "sales_complete", confidence_score, now, rfp_id))
            
            elif stage == "technical":
                cursor.execute("""
                    UPDATE rfp_processing 
                    SET technical_agent_result = ?, current_stage = ?, 
                        overall_confidence = ?, last_updated = ?
                    WHERE rfp_id = ?
                """, (result_json, "technical_complete", confidence_score, now, rfp_id))
            
            elif stage == "pricing":
                cursor.execute("""
                    UPDATE rfp_processing 
                    SET pricing_agent_result = ?, current_stage = ?, 
                        overall_confidence = ?, error = ?, last_updated = ?
                    WHERE rfp_id = ?
                """, (result_json, "completed", confidence_score, error, now, rfp_id))
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def mark_error(rfp_id: str, error_msg: str, stage: str = "failed"):
        """Mark RFP as failed with error message."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            now = datetime.utcnow().isoformat()
            cursor.execute("""
                UPDATE rfp_processing 
                SET current_stage = ?, error = ?, last_updated = ?
                WHERE rfp_id = ?
            """, (stage, error_msg, now, rfp_id))
            
            conn.commit()
            conn.close()
    
    @staticmethod
    def get_rfp(rfp_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve RFP state by ID."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM rfp_processing WHERE rfp_id = ?", (rfp_id,))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            return _row_to_dict(row)
    
    @staticmethod
    def get_all_rfps() -> list[Dict[str, Any]]:
        """Retrieve all RFP states."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM rfp_processing ORDER BY discovered_at DESC")
            rows = cursor.fetchall()
            conn.close()
            
            return [_row_to_dict(row) for row in rows]
    
    @staticmethod
    def clear_all():
        """Clear all RFP records (for testing)."""
        with RFPStateManager._lock:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM rfp_processing")
            conn.commit()
            conn.close()


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert SQLite row to dictionary."""
    data = dict(row)
    
    # Parse JSON strings
    if data.get("sales_agent_result"):
        data["sales_agent"] = json.loads(data["sales_agent_result"])
        del data["sales_agent_result"]
    
    if data.get("technical_agent_result"):
        data["technical_agent"] = json.loads(data["technical_agent_result"])
        del data["technical_agent_result"]
    
    if data.get("pricing_agent_result"):
        data["pricing_agent"] = json.loads(data["pricing_agent_result"])
        del data["pricing_agent_result"]
    
    return data


# Initialize database on import
RFPStateManager.init_db()
