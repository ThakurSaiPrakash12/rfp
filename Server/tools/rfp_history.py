
import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
import pypdf
from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

# Directory containing previous RFP PDFs
PREVIOUS_RFPS_DIR = Path("previous_rfps")


class RFPHistoryEntry(BaseModel):
    """Structure for extracted RFP history data"""
    rfp_name: str = Field(description="Name/title of the historical RFP")
    client_name: Optional[str] = Field(description="Client name if available")
    total_value: Optional[float] = Field(description="Total contract value")
    pricing_strategy: str = Field(description="Pricing strategy used")
    margin_percentage: Optional[float] = Field(description="Profit margin percentage")
    outcome: str = Field(description="Whether the bid was won/lost/pending")
    key_learnings: str = Field(description="Key learnings from this RFP")
    similar_products: List[str] = Field(description="List of similar products in this RFP")


class MarketAnalysis(BaseModel):
    """Market analysis based on historical RFPs"""
    average_margin: float = Field(description="Average margin from historical RFPs")
    win_rate: float = Field(description="Historical win rate percentage")
    pricing_recommendations: List[str] = Field(description="Pricing recommendations based on history")
    competitive_insights: str = Field(description="Competitive insights from past bids")
    risk_factors: List[str] = Field(description="Risk factors to consider")


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extracts text from a PDF file."""
    try:
        with open(pdf_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        print(f"Error extracting text from {pdf_path}: {e}")
        return ""


def get_all_previous_rfps() -> List[Dict[str, Any]]:
    """
    Loads all previous RFP PDFs from the previous_rfps directory.
    Returns a list of dicts with filename and extracted text.
    """
    rfps = []
    
    if not PREVIOUS_RFPS_DIR.exists():
        print(f"Creating {PREVIOUS_RFPS_DIR} directory...")
        PREVIOUS_RFPS_DIR.mkdir(parents=True, exist_ok=True)
        return rfps
    
    for file_path in PREVIOUS_RFPS_DIR.glob("*.pdf"):
        text = extract_text_from_pdf(str(file_path))
        if text:
            rfps.append({
                "filename": file_path.name,
                "filepath": str(file_path),
                "content": text
            })
    
    return rfps


def search_previous_rfps(
    current_rfp_summary: str,
    products_required: str,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Searches previous RFPs for similar projects and extracts relevant pricing history,
    market analysis, and strategic insights.
    
    Args:
        current_rfp_summary: Summary of the current RFP
        products_required: Products required in the current RFP
        limit: Maximum number of similar RFPs to return
    
    Returns:
        Dict containing:
        - similar_rfps: List of similar historical RFPs with extracted data
        - market_analysis: Aggregated market analysis
        - pricing_recommendations: Strategic pricing recommendations
    """
    print("RFP History: Searching previous RFPs for similar projects...")
    
    previous_rfps = get_all_previous_rfps()
    
    if not previous_rfps:
        print("RFP History: No previous RFPs found. Using default market assumptions.")
        return {
            "similar_rfps": [],
            "market_analysis": {
                "average_margin": 15.0,  # Default 15% margin
                "win_rate": 0.0,
                "pricing_recommendations": [
                    "No historical data available - recommend conservative pricing",
                    "Consider market research for competitive positioning"
                ],
                "competitive_insights": "No historical data to analyze",
                "risk_factors": ["No historical baseline for comparison"]
            },
            "pricing_recommendations": ["Use standard industry margins (15-20%)"]
        }
    
    # Use embeddings to find similar RFPs
    embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    query_text = f"{current_rfp_summary} {products_required}"
    query_embedding = embeddings_model.embed_query(query_text)
    
    # Embed all previous RFPs and calculate similarity
    rfp_embeddings = []
    for rfp in previous_rfps:
        # Use first 5000 chars for embedding
        rfp_text = rfp["content"][:5000]
        embedding = embeddings_model.embed_query(rfp_text)
        rfp_embeddings.append(embedding)
    
    # Calculate cosine similarity
    from numpy import dot
    from numpy.linalg import norm
    
    similarities = []
    for i, emb in enumerate(rfp_embeddings):
        similarity = dot(query_embedding, emb) / (norm(query_embedding) * norm(emb))
        similarities.append((i, similarity))
    
    # Sort by similarity and get top matches
    similarities.sort(key=lambda x: x[1], reverse=True)
    top_matches = similarities[:limit]
    
    # Extract detailed information from similar RFPs using LLM
    from langchain_groq import ChatGroq
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    
    similar_rfps = []
    for idx, score in top_matches:
        rfp = previous_rfps[idx]
        
        extract_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert RFP analyst. Extract pricing and strategic information from this historical RFP document.
            
            Focus on:
            - Contract value and pricing details
            - Margin information if available
            - Products/services included
            - Outcome (won/lost) if mentioned
            - Any lessons learned or notes
            
            If information is not available, make reasonable inferences based on the content.
            
            Return as JSON with these fields:
            - rfp_name: string
            - client_name: string or null
            - total_value: number or null
            - pricing_strategy: string
            - margin_percentage: number or null
            - outcome: string (won/lost/unknown)
            - key_learnings: string
            - similar_products: list of strings
            """),
            ("user", "Historical RFP Content:\n{content}")
        ])
        
        try:
            parser = JsonOutputParser()
            chain = extract_prompt | llm | parser
            extracted = chain.invoke({"content": rfp["content"][:10000]})
            extracted["similarity_score"] = float(score)
            extracted["source_file"] = rfp["filename"]
            similar_rfps.append(extracted)
        except Exception as e:
            print(f"RFP History: Error extracting from {rfp['filename']}: {e}")
    
    # Generate market analysis from aggregated data
    market_analysis = _generate_market_analysis(similar_rfps, llm)
    
    return {
        "similar_rfps": similar_rfps,
        "market_analysis": market_analysis,
        "pricing_recommendations": market_analysis.get("pricing_recommendations", [])
    }



def _generate_market_analysis(similar_rfps: List[Dict], llm) -> Dict[str, Any]:
    """
    Generates market analysis from similar historical RFPs.
    """
    if not similar_rfps:
        return {
            "average_margin": 15.0,
            "win_rate": 0.0,
            "pricing_recommendations": ["No historical data - use standard margins"],
            "competitive_insights": "Insufficient data",
            "risk_factors": ["No historical baseline"]
        }
    
    # Calculate statistics
    margins = [r.get("margin_percentage") for r in similar_rfps if r.get("margin_percentage")]
    avg_margin = sum(margins) / len(margins) if margins else 15.0
    
    outcomes = [r.get("outcome", "unknown").lower() for r in similar_rfps]
    wins = sum(1 for o in outcomes if o == "won")
    win_rate = (wins / len(outcomes) * 100) if outcomes else 0.0
    
    # Use LLM to generate strategic insights
    analysis_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a strategic pricing consultant. Based on the historical RFP data provided,
        generate actionable pricing recommendations and competitive insights.
        
        Return as JSON with:
        - pricing_recommendations: list of 3-5 specific recommendations
        - competitive_insights: string with market positioning advice
        - risk_factors: list of 2-3 risk factors to consider
        """),
        ("user", "Historical RFP Data:\n{rfp_data}\n\nAverage Margin: {avg_margin}%\nWin Rate: {win_rate}%")
    ])
    
    try:
        parser = JsonOutputParser()
        chain = analysis_prompt | llm | parser
        
        rfp_summary = json.dumps([{
            "name": r.get("rfp_name"),
            "value": r.get("total_value"),
            "margin": r.get("margin_percentage"),
            "outcome": r.get("outcome"),
            "learnings": r.get("key_learnings")
        } for r in similar_rfps], indent=2)
        
        insights = chain.invoke({
            "rfp_data": rfp_summary,
            "avg_margin": avg_margin,
            "win_rate": win_rate
        })
        
        return {
            "average_margin": avg_margin,
            "win_rate": win_rate,
            **insights
        }
    except Exception as e:
        print(f"RFP History: Error generating market analysis: {e}")
        return {
            "average_margin": avg_margin,
            "win_rate": win_rate,
            "pricing_recommendations": [
                f"Target margin around {avg_margin:.1f}% based on historical data",
                "Review competitive positioning before final pricing"
            ],
            "competitive_insights": "Analysis generation failed - review manually",
            "risk_factors": ["Automated analysis incomplete"]
        }


def get_pricing_context(rfp_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to get full pricing context for an RFP.
    Combines historical search with market analysis.
    """
    summary = rfp_data.get("summary", "")
    products = rfp_data.get("products_required", "")
    
    return search_previous_rfps(summary, products)
