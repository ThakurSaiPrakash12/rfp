"""
Enhanced Pricing Agent with Human-in-the-Loop (HITL) capability.
Uses LangGraph interrupt mechanism to allow user feedback during pricing.
"""
import pandas as pd
from typing import List, Dict, Any, TypedDict, Optional, Annotated
# from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from tools.rfp_history import search_previous_rfps, get_pricing_context


class PricingState(TypedDict):
    """State for the pricing agent with HITL"""
    selected_rfp: Dict[str, Any]
    technical_proposal: List[Dict[str, Any]]
    
    # Pricing calculation state
    line_items: Optional[List[Dict[str, Any]]]
    total_material_cost: Optional[float]
    total_testing_cost: Optional[float]
    
    # Historical context
    historical_context: Optional[Dict[str, Any]]
    market_analysis: Optional[Dict[str, Any]]
    
    # Human feedback
    human_feedback: Optional[str]
    revision_requested: Optional[bool]
    revision_count: Optional[int]
    
    # Final output
    final_proposal: Optional[Dict[str, Any]]
    error: Optional[str]


class TestMapping(BaseModel):
    required_tests: List[str] = Field(description="List of test names from the available catalog")


class PricingAdjustment(BaseModel):
    """Model for LLM-based pricing adjustments"""
    adjusted_items: List[Dict[str, Any]] = Field(description="Adjusted line items with new costs")
    adjustment_rationale: str = Field(description="Explanation of adjustments made")
    recommended_margin: float = Field(description="Recommended profit margin percentage")


def load_pricing_data():
    """Load product and service pricing data."""
    try:
        product_df = pd.read_csv("data/product_pricing.csv")
        service_df = pd.read_csv("data/service_pricing.csv")
        return product_df, service_df
    except Exception as e:
        raise RuntimeError(f"Failed to load pricing data: {e}")


def search_history_node(state: PricingState) -> PricingState:
    """
    Node 1: Search previous RFPs for historical context and market analysis.
    """
    print("Pricing Agent [HITL]: Searching historical RFPs...")
    
    rfp_data = state.get("selected_rfp", {})
    
    historical_context = get_pricing_context(rfp_data)
    
    market_analysis = historical_context.get("market_analysis", {})
    
    print(f"Pricing Agent [HITL]: Found {len(historical_context.get('similar_rfps', []))} similar historical RFPs")
    print(f"Pricing Agent [HITL]: Historical win rate: {market_analysis.get('win_rate', 0):.1f}%")
    print(f"Pricing Agent [HITL]: Average historical margin: {market_analysis.get('average_margin', 15):.1f}%")
    
    return {
        **state,
        "historical_context": historical_context,
        "market_analysis": market_analysis,
        "revision_count": 0
    }


def calculate_base_pricing_node(state: PricingState) -> PricingState:
    """
    Node 2: Calculate base pricing from technical proposal.
    """
    print("Pricing Agent [HITL]: Calculating base pricing...")
    
    tech_proposal = state.get("technical_proposal", [])
    rfp_data = state.get("selected_rfp", {})
    testing_reqs_text = rfp_data.get("testing_requirements", "")
    market_analysis = state.get("market_analysis", {})
    
    if not tech_proposal:
        return {**state, "error": "No technical proposal to price."}
    
    try:
        product_df, service_df = load_pricing_data()
    except Exception as e:
        return {**state, "error": str(e)}
    
    # Calculate Material Costs
    line_items = []
    total_material_cost = 0.0
    
    for item in tech_proposal:
        sku = item.get("recommended_sku")
        rfp_item_name = item.get("rfp_item")
        
        price_row = product_df[product_df['sku_id'] == sku]
        if not price_row.empty:
            unit_price = float(price_row.iloc[0]['unit_price'])
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} (SKU: {sku})",
                "base_cost": unit_price,
                "cost": unit_price,
                "adjustable": True
            })
            total_material_cost += unit_price
        else:
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} (SKU: {sku}) - Price Not Found",
                "base_cost": 0.0,
                "cost": 0.0,
                "adjustable": False
            })
    
    # Calculate Testing Costs
    total_testing_cost = 0.0
    if testing_reqs_text:
        print("Pricing Agent [HITL]: Mapping testing requirements...")
        available_tests = service_df['test_name'].tolist()
        
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
        parser = JsonOutputParser(pydantic_object=TestMapping)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a Pricing Specialist. Map the text requirements to available services.
            
            Available Tests:
            {available_tests}
            
            Requirements:
            {requirements}
            
            Return ONLY exact names of tests from the available list.
            {format_instructions}
            """),
            ("user", "Map the tests.")
        ])
        
        try:
            chain = prompt | llm | parser
            result = chain.invoke({
                "available_tests": "\n".join(available_tests),
                "requirements": testing_reqs_text,
                "format_instructions": parser.get_format_instructions()
            })
            
            for test_name in result.get("required_tests", []):
                cost_row = service_df[service_df['test_name'] == test_name]
                if not cost_row.empty:
                    cost = float(cost_row.iloc[0]['cost'])
                    line_items.append({
                        "type": "Service",
                        "description": f"Testing: {test_name}",
                        "base_cost": cost,
                        "cost": cost,
                        "adjustable": True
                    })
                    total_testing_cost += cost
        except Exception as e:
            print(f"Pricing Agent [HITL]: Error mapping tests: {e}")
    
    return {
        **state,
        "line_items": line_items,
        "total_material_cost": total_material_cost,
        "total_testing_cost": total_testing_cost
    }



def human_review_node(state: PricingState) -> Command:
    
    print("\n" + "="*60)
    print("🔄 HUMAN REVIEW REQUIRED - Pricing Proposal Draft")
    print("="*60)
    
    rfp_data = state.get("selected_rfp", {})
    line_items = state.get("line_items", [])
    market_analysis = state.get("market_analysis", {})
    historical_context = state.get("historical_context", {})
    revision_count = state.get("revision_count", 0)
    
    total_cost = sum(item.get("cost", 0) for item in line_items)
    recommended_margin = market_analysis.get("average_margin", 15.0)
    
    print(f"\n📄 RFP: {rfp_data.get('rfp_title', 'Unknown')}")
    print(f"\n💰 Current Pricing Summary:")
    print(f"   Material Cost: ${state.get('total_material_cost', 0):.2f}")
    print(f"   Testing Cost: ${state.get('total_testing_cost', 0):.2f}")
    print(f"   Total Base Cost: ${total_cost:.2f}")
    print(f"   Recommended Margin: {recommended_margin:.1f}%")
    print(f"   Suggested Final Price: ${total_cost * (1 + recommended_margin/100):.2f}")
    
    print(f"\n📊 Market Analysis:")
    print(f"   Historical Win Rate: {market_analysis.get('win_rate', 0):.1f}%")
    print(f"   Similar RFPs Found: {len(historical_context.get('similar_rfps', []))}")
    
    if market_analysis.get("pricing_recommendations"):
        print(f"\n💡 Recommendations:")
        for rec in market_analysis.get("pricing_recommendations", [])[:3]:
            print(f"   • {rec}")
    
    if market_analysis.get("risk_factors"):
        print(f"\n⚠️ Risk Factors:")
        for risk in market_analysis.get("risk_factors", [])[:3]:
            print(f"   • {risk}")
    
    print(f"\n📝 Line Items ({len(line_items)}):")
    for item in line_items[:5]:  # Show first 5
        print(f"   • {item['description']}: ${item['cost']:.2f}")
    if len(line_items) > 5:
        print(f"   ... and {len(line_items) - 5} more items")
    
    print("\n" + "-"*60)
    print("Revision #:", revision_count)
    print("-"*60)
    
    # Use LangGraph interrupt to pause for human input
    human_input = interrupt({
        "prompt": "Review the pricing proposal above. Enter your feedback/instructions (or 'approve' to finalize):",
        "draft_total": total_cost,
        "recommended_margin": recommended_margin,
        "line_items_count": len(line_items)
    })
    
    # Process human response
    if human_input and human_input.lower().strip() != "approve":
        return Command(
            goto="apply_adjustments",
            update={
                "human_feedback": human_input,
                "revision_requested": True,
                "revision_count": revision_count + 1
            }
        )
    else:
        return Command(
            goto="finalize_proposal",
            update={
                "human_feedback": None,
                "revision_requested": False
            }
        )


def apply_adjustments_node(state: PricingState) -> PricingState:
    """
    Node 4: Apply adjustments based on human feedback using LLM.
    """
    print("Pricing Agent [HITL]: Applying adjustments based on feedback...")
    
    human_feedback = state.get("human_feedback", "")
    line_items = state.get("line_items", [])
    market_analysis = state.get("market_analysis", {})
    
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    
    adjustment_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a Pricing Specialist. Adjust the pricing based on human feedback.
        
        Current Line Items:
        {line_items}
        
        Market Analysis:
        - Average Historical Margin: {avg_margin}%
        - Win Rate: {win_rate}%
        - Recommendations: {recommendations}
        
        Human Feedback:
        {feedback}
        
        Return adjusted pricing as JSON with:
        - adjusted_items: list of items with updated 'cost' field (keep same structure, update costs)
        - adjustment_rationale: explanation of changes made
        - recommended_margin: suggested profit margin percentage
        
        Apply reasonable adjustments based on the feedback. If feedback mentions:
        - "lower" or "reduce" - decrease prices by 5-15%
        - "higher" or "increase" - increase prices by 5-15%
        - "competitive" - align with market average
        - Specific percentages - apply those
        - Specific items - adjust only those items
        """),
        ("user", "Apply the adjustments.")
    ])
    
    try:
        parser = JsonOutputParser()
        chain = adjustment_prompt | llm | parser
        
        result = chain.invoke({
            "line_items": str(line_items),
            "avg_margin": market_analysis.get("average_margin", 15),
            "win_rate": market_analysis.get("win_rate", 0),
            "recommendations": str(market_analysis.get("pricing_recommendations", [])),
            "feedback": human_feedback
        })
        
        adjusted_items = result.get("adjusted_items", line_items)
        rationale = result.get("adjustment_rationale", "No changes made")
        new_margin = result.get("recommended_margin", market_analysis.get("average_margin", 15))
        
        print(f"Pricing Agent [HITL]: {rationale}")
        
        # Recalculate totals
        new_material_cost = sum(
            item.get("cost", 0) for item in adjusted_items if item.get("type") == "Material"
        )
        new_testing_cost = sum(
            item.get("cost", 0) for item in adjusted_items if item.get("type") == "Service"
        )
        
        # Update market analysis with new margin
        updated_market = {**market_analysis, "average_margin": new_margin}
        
        return {
            **state,
            "line_items": adjusted_items,
            "total_material_cost": new_material_cost,
            "total_testing_cost": new_testing_cost,
            "market_analysis": updated_market
        }
        
    except Exception as e:
        print(f"Pricing Agent [HITL]: Error applying adjustments: {e}")
        return state



def finalize_proposal_node(state: PricingState) -> PricingState:
    """
    Node 5: Finalize the proposal after human approval.
    """
    print("Pricing Agent [HITL]: Finalizing proposal...")
    
    rfp_data = state.get("selected_rfp", {})
    line_items = state.get("line_items", [])
    market_analysis = state.get("market_analysis", {})
    historical_context = state.get("historical_context", {})
    
    total_material_cost = state.get("total_material_cost", 0)
    total_testing_cost = state.get("total_testing_cost", 0)
    total_base_cost = total_material_cost + total_testing_cost
    
    margin = market_analysis.get("average_margin", 15.0)
    total_with_margin = total_base_cost * (1 + margin / 100)
    
    final_proposal = {
        "rfp_title": rfp_data.get("rfp_title"),
        "summary": rfp_data.get("summary"),
        "line_items": line_items,
        "total_material_cost": total_material_cost,
        "total_testing_cost": total_testing_cost,
        "total_base_cost": total_base_cost,
        "applied_margin_percent": margin,
        "total_project_cost": total_with_margin,
        "currency": "USD",
        "historical_context": {
            "similar_rfps_analyzed": len(historical_context.get("similar_rfps", [])),
            "historical_win_rate": market_analysis.get("win_rate", 0),
            "pricing_recommendations": market_analysis.get("pricing_recommendations", [])
        },
        "revision_count": state.get("revision_count", 0)
    }
    
    print(f"Pricing Agent [HITL]: Final cost with {margin:.1f}% margin: ${total_with_margin:.2f}")
    
    return {**state, "final_proposal": final_proposal}


def build_pricing_graph_with_hitl():
    """
    Builds the pricing agent graph with human-in-the-loop capability.
    """
    workflow = StateGraph(PricingState)
    
    # Add nodes
    workflow.add_node("search_history", search_history_node)
    workflow.add_node("calculate_base_pricing", calculate_base_pricing_node)
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("apply_adjustments", apply_adjustments_node)
    workflow.add_node("finalize_proposal", finalize_proposal_node)
    
    # Define edges
    workflow.set_entry_point("search_history")
    workflow.add_edge("search_history", "calculate_base_pricing")
    workflow.add_edge("calculate_base_pricing", "human_review")
    # human_review uses Command to route to either apply_adjustments or finalize_proposal
    workflow.add_edge("apply_adjustments", "human_review")  # Loop back for another review
    workflow.add_edge("finalize_proposal", END)
    
    # Compile with memory for state persistence across interrupts
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


def run_pricing_with_hitl(
    selected_rfp: Dict[str, Any],
    technical_proposal: List[Dict[str, Any]],
    thread_id: str = "pricing-session-1"
) -> Dict[str, Any]:
    """
    Run the pricing agent with human-in-the-loop.
    
    Args:
        selected_rfp: The RFP data from sales agent
        technical_proposal: The technical proposal from tech agent
        thread_id: Unique identifier for this pricing session
    
    Returns:
        Final proposal dict
    """
    app = build_pricing_graph_with_hitl()
    
    initial_state = {
        "selected_rfp": selected_rfp,
        "technical_proposal": technical_proposal
    }
    
    config = {"configurable": {"thread_id": thread_id}}
    
    # Run until interrupt
    result = None
    for event in app.stream(initial_state, config, stream_mode="values"):
        result = event
    
    return result


def resume_pricing_with_feedback(
    app,
    thread_id: str,
    human_input: str
) -> Dict[str, Any]:
    """
    Resume the pricing workflow after human provides feedback.
    
    Args:
        app: The compiled pricing graph
        thread_id: The session thread ID
        human_input: Human feedback or 'approve'
    
    Returns:
        Updated state or final proposal
    """
    config = {"configurable": {"thread_id": thread_id}}
    
    # Resume with human input
    result = None
    for event in app.stream(Command(resume=human_input), config, stream_mode="values"):
        result = event
    
    return result


# Standalone pricing function (non-HITL) for backward compatibility
def pricing_agent_enhanced(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enhanced pricing agent that includes historical context but runs without HITL.
    Drop-in replacement for the original pricing_agent.
    """
    print("Pricing Agent [Enhanced]: Starting pricing calculation with historical context...")
    
    tech_proposal = state.get("technical_proposal", [])
    rfp_data = state.get("selected_rfp", {})
    
    if not tech_proposal:
        return {**state, "error": "No technical proposal to price."}
    
    # Get historical context
    historical_context = get_pricing_context(rfp_data)
    market_analysis = historical_context.get("market_analysis", {})
    
    print(f"Pricing Agent [Enhanced]: Historical margin: {market_analysis.get('average_margin', 15):.1f}%")
    
    # Calculate base pricing (same as original)
    try:
        product_df, service_df = load_pricing_data()
    except Exception as e:
        return {**state, "error": str(e)}
    
    line_items = []
    total_material_cost = 0.0
    
    for item in tech_proposal:
        sku = item.get("recommended_sku")
        rfp_item_name = item.get("rfp_item")
        
        price_row = product_df[product_df['sku_id'] == sku]
        if not price_row.empty:
            unit_price = float(price_row.iloc[0]['unit_price'])
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} (SKU: {sku})",
                "cost": unit_price
            })
            total_material_cost += unit_price
        else:
            line_items.append({
                "type": "Material",
                "description": f"{rfp_item_name} (SKU: {sku}) - Price Not Found",
                "cost": 0.0
            })
    
    # Testing costs
    total_testing_cost = 0.0
    testing_reqs_text = rfp_data.get("testing_requirements", "")
    
    if testing_reqs_text:
        available_tests = service_df['test_name'].tolist()
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
        parser = JsonOutputParser(pydantic_object=TestMapping)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Map requirements to available tests. Return exact test names.
            Available: {available_tests}
            Requirements: {requirements}
            {format_instructions}"""),
            ("user", "Map tests.")
        ])
        
        try:
            chain = prompt | llm | parser
            result = chain.invoke({
                "available_tests": "\n".join(available_tests),
                "requirements": testing_reqs_text,
                "format_instructions": parser.get_format_instructions()
            })
            
            for test_name in result.get("required_tests", []):
                cost_row = service_df[service_df['test_name'] == test_name]
                if not cost_row.empty:
                    cost = float(cost_row.iloc[0]['cost'])
                    line_items.append({
                        "type": "Service",
                        "description": f"Testing: {test_name}",
                        "cost": cost
                    })
                    total_testing_cost += cost
        except Exception as e:
            print(f"Pricing Agent [Enhanced]: Error mapping tests: {e}")
    
    # Apply historical margin
    margin = market_analysis.get("average_margin", 15.0)
    total_base = total_material_cost + total_testing_cost
    total_with_margin = total_base * (1 + margin / 100)
    
    final_proposal = {
        "rfp_title": rfp_data.get("rfp_title"),
        "summary": rfp_data.get("summary"),
        "line_items": line_items,
        "total_material_cost": total_material_cost,
        "total_testing_cost": total_testing_cost,
        "total_base_cost": total_base,
        "applied_margin_percent": margin,
        "total_project_cost": total_with_margin,
        "currency": "USD",
        "historical_context": {
            "similar_rfps_analyzed": len(historical_context.get("similar_rfps", [])),
            "historical_win_rate": market_analysis.get("win_rate", 0),
            "pricing_recommendations": market_analysis.get("pricing_recommendations", [])
        }
    }
    
    print(f"Pricing Agent [Enhanced]: Total with {margin:.1f}% margin: ${total_with_margin:.2f}")
    
    return {**state, "final_proposal": final_proposal}
