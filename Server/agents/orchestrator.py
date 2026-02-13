from typing import List, Dict, Any, TypedDict, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from agents.sales_agent import sales_agent
from agents.tech_agent import tech_agent
from agents.pricing_agent import pricing_agent
from agents.pricing_agent_hitl import (
    pricing_agent_enhanced,
    build_pricing_graph_with_hitl,
    run_pricing_with_hitl,
    resume_pricing_with_feedback
)
from backend.agent_wrapper import (
    wrap_sales_agent,
    wrap_tech_agent,
    wrap_pricing_agent
)

# Define the unified state
class AgentState(TypedDict):
    urls: List[str]
    selected_rfp: Optional[Dict[str, Any]]
    technical_proposal: Optional[List[Dict[str, Any]]]
    final_proposal: Optional[Dict[str, Any]]
    error: Optional[str]

def build_graph(use_enhanced_pricing: bool = True):
    
    workflow = StateGraph(AgentState)

    # Add Nodes with state tracking wrappers
    workflow.add_node("sales_agent", wrap_sales_agent(sales_agent))
    workflow.add_node("tech_agent", wrap_tech_agent(tech_agent))
    
    # Use enhanced pricing agent by default (includes historical context)
    if use_enhanced_pricing:
        workflow.add_node("pricing_agent", wrap_pricing_agent(pricing_agent_enhanced))
    else:
        workflow.add_node("pricing_agent", wrap_pricing_agent(pricing_agent))

    # Define Conditional Logic
    def check_rfp_found(state: AgentState):
        if state.get("error") or not state.get("selected_rfp"):
            return "end"
        return "continue"

    # Add Edges
    workflow.set_entry_point("sales_agent")
    
    workflow.add_conditional_edges(
        "sales_agent",
        check_rfp_found,
        {
            "continue": "tech_agent",
            "end": END
        }
    )
    
    workflow.add_edge("tech_agent", "pricing_agent")
    workflow.add_edge("pricing_agent", END)

    return workflow.compile()


def build_graph_with_hitl():

    # Build sales + tech workflow (without pricing)
    sales_tech_workflow = StateGraph(AgentState)
    sales_tech_workflow.add_node("sales_agent", wrap_sales_agent(sales_agent))
    sales_tech_workflow.add_node("tech_agent", wrap_tech_agent(tech_agent))
    
    def check_rfp_found(state: AgentState):
        if state.get("error") or not state.get("selected_rfp"):
            return "end"
        return "continue"
    
    sales_tech_workflow.set_entry_point("sales_agent")
    sales_tech_workflow.add_conditional_edges(
        "sales_agent",
        check_rfp_found,
        {"continue": "tech_agent", "end": END}
    )
    sales_tech_workflow.add_edge("tech_agent", END)
    
    sales_tech_app = sales_tech_workflow.compile()
    
    # Build HITL pricing workflow
    pricing_app = build_pricing_graph_with_hitl()
    
    return sales_tech_app, pricing_app

def generate_report_content(final_state: AgentState) -> str:
    """
    Generates the report string from the final state.
    
    CRITICAL: Shows complete transparency for demo/judge scrutiny:
    - Extracted canonical specs (NOT quantity/cost)
    - Spec-by-spec comparison with boolean match results
    - Match score calculation (matched_required / total_required * 100)
    - Decision thresholds (ACCEPT >= 80%, FLAG 60-79%, REJECT < 60%)
    - Warnings for rejected/non-compliant items
    - Separate tracking of compliant vs indicative pricing
    """
    if final_state.get("error"):
        return f"❌ Process Failed: {final_state['error']}"

    proposal = final_state.get("final_proposal")
    tech_prop = final_state.get("technical_proposal")
    rfp_data = final_state.get("selected_rfp")
    
    if not proposal:
        return "❌ No proposal generated."

    lines = []
    lines.append("="*70)
    lines.append(f"📄 FINAL PROPOSAL: {proposal.get('rfp_title')}")
    lines.append("="*70)
    
    # Show selected RFP info
    if rfp_data:
        lines.append(f"\n📌 Selected RFP: {rfp_data.get('rfp_title')}")
        lines.append(f"   Due Date: {rfp_data.get('due_date', 'N/A')}")
        lines.append(f"   URL: {rfp_data.get('url', 'N/A')}")
    
    lines.append(f"\n📝 Summary:\n{proposal.get('summary')}\n")
    
    lines.append("-" * 70)
    lines.append("🔧 TECHNICAL SOLUTION")
    lines.append("-" * 70)
    
    if tech_prop:
        for idx, item in enumerate(tech_prop, 1):
            lines.append(f"\n🔹 Item {idx}: {item['rfp_item']}")
            
            # Show quantity if extracted (but clarify it's NOT a spec)
            if item.get('quantity_meters'):
                lines.append(f"   Quantity Required: {item['quantity_meters']} meters (for pricing only)")
            
            if item.get('recommended_sku'):
                lines.append(f"   Recommended: {item['recommended_sku']} ({item.get('product_name', 'N/A')})")
                
                # Show deterministic scoring details with threshold explanation
                match_pct = item.get('spec_match_percent', 0)
                decision = item.get('decision', 'UNKNOWN')
                matched = item.get('matched_required', 0)
                total = item.get('total_required', 0)
                
                lines.append(f"\n   ⚖️  MATCH SCORE CALCULATION:")
                if total > 0:
                    lines.append(f"   Matched {matched}/{total} required specs = {match_pct}%")
                    lines.append(f"   Formula: ({matched} / {total}) × 100 = {match_pct}%")
                else:
                    lines.append(f"   No required specs defined = {match_pct}%")
                
                lines.append(f"\n   📊 DECISION THRESHOLDS:")
                lines.append(f"   - ACCEPT:           >= 80% ✓" if match_pct >= 80 else f"   - ACCEPT:           >= 80%")
                lines.append(f"   - FLAG_FOR_REVIEW:  60-79% ⚠" if 60 <= match_pct < 80 else f"   - FLAG_FOR_REVIEW:  60-79%")
                lines.append(f"   - REJECT:           < 60% ✗" if match_pct < 60 else f"   - REJECT:           < 60%")
                
                lines.append(f"\n   🎯 FINAL DECISION: {decision}")
                lines.append(f"   Reasoning: {item.get('reasoning', 'N/A')}")
                
                # Show comparison table if available
                if item.get('comparison_table'):
                    lines.append(f"\n   📋 SPEC COMPARISON (Canonical Specs Only):")
                    for table_line in item['comparison_table'].split('\n'):
                        if table_line.strip():
                            lines.append(f"   {table_line}")
            else:
                lines.append(f"   Status: No product recommended")
                lines.append(f"   Decision: {item.get('decision', 'UNKNOWN')}")
                lines.append(f"   Reason: {item.get('reasoning', 'No candidates found')}")
    
    lines.append("\n" + "-" * 70)
    lines.append("💰 COMMERCIAL PROPOSAL")
    lines.append("-" * 70)
    
    # Show pricing breakdown with decision status
    lines.append(f"{'Description':<50} | {'Decision':<10} | {'Cost':>10}")
    lines.append("-" * 75)
    
    for line_item in proposal.get("line_items", []):
        desc = line_item['description']
        cost = line_item['cost']
        decision = line_item.get('decision', 'N/A')
        
        # Truncate description if too long
        if len(desc) > 50:
            desc = desc[:47] + "..."
        
        # Show decision for transparency
        decision_display = decision[:10] if decision != 'N/A' else ''
        lines.append(f"{desc:<50} | {decision_display:<10} | ${cost:>10.2f}")
    
    lines.append("-" * 75)
    lines.append(f"{'Compliant Material Subtotal':<50} | {'':<10} | ${proposal.get('total_material_cost', 0):>10.2f}")
    
    # Show indicative pricing separately
    if proposal.get('total_indicative_cost', 0) > 0:
        lines.append(f"{'Rejected Items (Indicative Only)':<50} | {'':<10} | ${proposal.get('total_indicative_cost', 0):>10.2f}")
    
    lines.append(f"{'Testing Subtotal':<50} | {'':<10} | ${proposal.get('total_testing_cost', 0):>10.2f}")
    lines.append("=" * 75)
    lines.append(f"{'TOTAL PROJECT COST (Compliant Items)':<50} | {'':<10} | ${proposal['total_project_cost']:>10.2f}")
    
    # Show warnings if any (CRITICAL for judge scrutiny)
    warnings = proposal.get('warnings', [])
    if warnings:
        lines.append("\n" + "-" * 70)
        lines.append("⚠️  WARNINGS & NON-COMPLIANCE NOTICES")
        lines.append("-" * 70)
        for warning in warnings:
            lines.append(f"  • {warning}")
    
    # Show matched tests for transparency
    matched_tests = proposal.get('matched_tests', [])
    if matched_tests:
        lines.append("\n" + "-" * 70)
        lines.append("✓ MATCHED TESTING SERVICES")
        lines.append("-" * 70)
        for test in matched_tests:
            lines.append(f"  • {test}")
    
    lines.append("\n" + "=" * 70)
    lines.append("📌 KEY NOTES:")
    lines.append("  • Match scores based ONLY on canonical technical specs")
    lines.append("  • Quantity/length used for pricing, NOT for technical matching")
    lines.append("  • Rejected items marked as 'Indicative Only' - not included in totals")
    lines.append("  • All scoring is deterministic (no LLM-based decisions)")
    lines.append("=" * 70 + "\n")
    
    return "\n".join(lines)

def print_report(final_state: AgentState):
    """Prints the consolidated report."""
    print(generate_report_content(final_state))

def save_report(final_state: AgentState, filename: str = "final_proposal.md"):
    """Saves the consolidated report to a file."""
    content = generate_report_content(final_state)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"\n✅ Report successfully saved to: {filename}")
