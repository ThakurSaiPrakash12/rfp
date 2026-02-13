"""
Main entry point for the RFP Response System with Human-in-the-Loop Pricing.
"""

from dotenv import load_dotenv
import os
from agents.orchestrator import build_graph_with_hitl, generate_report_content, save_report
from agents.pricing_agent_hitl import resume_pricing_with_feedback
from tools.mock_data import setup_vector_db
from langgraph.types import Command

load_dotenv()


def main():
    print("🚀 Initializing Agentic RFP Response System (with Human-in-the-Loop)...")
    
    # 1. Setup Vector DB
    print("\n[1/5] Checking Vector Database...")
    try:
        setup_vector_db()
    except Exception as e:
        print(f"Warning: Vector DB setup failed. Error: {e}")

    # 2. Define URLs
    urls = [
        # "https://drive.google.com/file/d/18bx0I8zOce5JB9_6wul214ojdg23Viuj/view?usp=sharing",  paste the request for proposal link here, 
        # when the frontend is done the url can be hydrated from the url itself and then given to agent for proposal creation.
    ]
    
    # 3. Build graphs
    print("\n[2/5] Building Agent Graphs...")
    sales_tech_app, pricing_app = build_graph_with_hitl()
    
    # 4. Run Sales and Tech agents
    print("\n[3/5] Running Sales & Technical Agents...")
    initial_state = {"urls": urls}
    
    try:
        sales_tech_result = sales_tech_app.invoke(initial_state)
        
        if sales_tech_result.get("error"):
            print(f"\n❌ Error: {sales_tech_result['error']}")
            return
        
        if not sales_tech_result.get("selected_rfp"):
            print("\n❌ No RFP selected. Exiting.")
            return
            
        print(f"\n✅ RFP Selected: {sales_tech_result['selected_rfp'].get('rfp_title')}")
        print(f"✅ Technical Proposal Items: {len(sales_tech_result.get('technical_proposal', []))}")
        
    except Exception as e:
        print(f"\n❌ Sales/Tech Execution Error: {e}")
        return

    # 5. Run Pricing with Human-in-the-Loop
    print("\n[4/5] Starting Pricing Agent with Human-in-the-Loop...")
    
    thread_id = "pricing-session-1"
    config = {"configurable": {"thread_id": thread_id}}
    
    pricing_state = {
        "selected_rfp": sales_tech_result["selected_rfp"],
        "technical_proposal": sales_tech_result["technical_proposal"]
    }
    
    try:
        # Start pricing workflow - will pause at human_review node
        current_state = None
        for event in pricing_app.stream(pricing_state, config, stream_mode="values"):
            current_state = event
        
        # Interactive loop for human feedback
        while True:
            # Check if we have a final proposal (workflow completed)
            if current_state and current_state.get("final_proposal"):
                print("\n✅ Pricing finalized!")
                break
            
            # Get human input
            print("\n" + "="*60)
            user_input = input("Your feedback (or 'approve' to finalize): ").strip()
            
            if not user_input:
                user_input = "approve"
            
            # Resume workflow with human input
            for event in pricing_app.stream(
                Command(resume=user_input), 
                config, 
                stream_mode="values"
            ):
                current_state = event
        
        # 6. Generate final report
        print("\n[5/5] Generating Final Report...")
        
        # Merge states for report generation
        final_state = {
            **sales_tech_result,
            "final_proposal": current_state.get("final_proposal")
        }
        
        # Print and save report
        report_content = generate_report_content(final_state)
        print(report_content)
        save_report(final_state, "final_proposal_hitl.md")
        
    except Exception as e:
        print(f"\n❌ Pricing Execution Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
