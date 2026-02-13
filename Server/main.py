from dotenv import load_dotenv
import os
import sys
import json
import time
from agents.orchestrator import build_graph, print_report, save_report
from tools.mock_data import setup_vector_db
from backend.state_manager import RFPStateManager

# Set UTF-8 encoding for Windows compatibility
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Load environment variables
load_dotenv()

def run_workflow(urls: list[str]) -> dict:
    """
    Execute the complete RFP analysis workflow with database integration.
    
    Args:
        urls: List of RFP URLs to analyze
        
    Returns:
        Final state dictionary containing analysis results
    """
    print("="*60)
    print("[*] Initializing Agentic RFP Response System...")
    print("="*60)
    
    # Initialize database
    RFPStateManager.init_db()
    
    # Create RFP entry in database
    rfp_id = f"rfp-{int(time.time())}"
    source_url = urls[0] if urls else "unknown"
    RFPStateManager.create_or_get_rfp(rfp_id, source_url)
    print(f"[+] Created RFP: {rfp_id}")
    
    # 1. Setup Vector DB
    print("\n[1/4] Checking Vector Database...")
    setup_vector_db()
    print("✓ Vector DB initialized with electrical cable products")
    
    # 2. Build Agent Graph
    print(f"\n[2/4] Building Agent Graph...")
    app = build_graph()
    print("✓ Agent graph ready (Sales → Technical → Pricing)")
    
    # 3. Run Workflow
    print(f"\n[3/4] Running Workflow...")
    print(f"   Processing {len(urls)} RFP source(s)...")
    for idx, url in enumerate(urls, 1):
        print(f"   [{idx}] {url}")
    print()
    
    initial_state = {"urls": urls}
    
    print("[~] Starting agent execution...")
    
    # Update stage: Sales Agent
    RFPStateManager.update_stage(rfp_id, "sales")
    RFPStateManager.update_agent_start(rfp_id, "sales")
    
    final_state = app.invoke(initial_state)
    
    # Extract results from final state
    sales_result = final_state.get("sales", {})
    technical_result = final_state.get("technical", {})
    pricing_result = final_state.get("pricing", {})
    
    # Update database with results
    if sales_result:
        RFPStateManager.update_agent_complete(rfp_id, "sales", sales_result)
        RFPStateManager.update_stage(rfp_id, "sales_complete")
    
    if technical_result:
        RFPStateManager.update_agent_start(rfp_id, "technical")
        RFPStateManager.update_agent_complete(rfp_id, "technical", technical_result)
        RFPStateManager.update_stage(rfp_id, "technical_complete")
    
    if pricing_result:
        RFPStateManager.update_agent_start(rfp_id, "pricing")
        RFPStateManager.update_agent_complete(rfp_id, "pricing", pricing_result)
        RFPStateManager.update_stage(rfp_id, "completed")
    
    print("\n[4/4] Workflow Complete. Generating Report...")
    print_report(final_state)
    save_report(final_state, "final_proposal.md")
    
    print("\n" + "="*60)
    print(f"[OK] RFP Analysis Complete! ID: {rfp_id}")
    print("="*60)
    
    return final_state

def main():
    """CLI entry point"""
    # Check if URLs are provided via command line
    if len(sys.argv) > 1:
        # URLs provided as command line arguments
        urls = sys.argv[1:]
    else:
        # Check if URLs are provided via stdin (JSON format)
        try:
            stdin_data = sys.stdin.read().strip()
            if stdin_data:
                data = json.loads(stdin_data)
                urls = data.get("urls", [])
            else:
                urls = []
        except (json.JSONDecodeError, KeyError):
            urls = []
    
    # Fallback to default URL if none provided
    if not urls:
        print("[i] No URLs provided, using default test RFP...")
        urls = [
            "https://gist.githubusercontent.com/VedanshSharma53/f34df9cdde52ebdecc346d45b877bb91/raw/dbd6becc26b18a86cdf954d010b1a19d23350cca/rfp.md"
        ]
    
    try:
        run_workflow(urls)
    except Exception as e:
        print(f"\n[ERROR] Execution Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
