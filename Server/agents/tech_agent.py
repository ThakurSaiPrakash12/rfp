from typing import List, Dict, Any, TypedDict, Optional
import json
import time
import re
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from tools.vector_db import search_similar_products

# ============================================================================
# CANONICAL TECHNICAL SPECIFICATION CONTRACT
# ============================================================================
# CRITICAL: These are the ONLY allowed technical specs for cable/wire products
# Quantity, length, distance, cost, and pricing are NOT technical specs
CANONICAL_TECH_SPECS = {
    "voltage_rating",      # e.g., "600V", "1kV"
    "conductor_material",  # e.g., "copper", "aluminum", "tinned copper"
    "insulation_type",     # e.g., "PVC", "XLPE", "rubber"
    "shielding_type",      # e.g., "braided", "foil", "unshielded"
    "temperature_rating"   # e.g., "90C", "105C"
}

# Spec normalization dictionary for consistent matching
SPEC_NORMALIZATIONS = {
    "fire resistant": "flame retardant",
    "fire retardant": "flame retardant",
    "cu": "copper",
    "al": "aluminum",
    "aluminium": "aluminum",
    "pvc": "polyvinyl chloride",
    "xlpe": "cross-linked polyethylene",
    "insulation resistance": "insulation",
    "temp": "temperature",
    "insulation": "insulation_type",  # Map generic to canonical
    "shielding": "shielding_type",
    "conductor": "conductor_material",
    "voltage": "voltage_rating",
    "temperature": "temperature_rating",
}

# Match decision thresholds
THRESHOLD_ACCEPT = 80.0
THRESHOLD_FLAG_FOR_REVIEW = 60.0

class TechAgentState(TypedDict):
    selected_rfp: Dict[str, Any]
    technical_proposal: Optional[List[Dict[str, Any]]]
    error: Optional[str]

class RequiredItem(BaseModel):
    item_name: str = Field(description="Name of the required item")
    technical_specs: str = Field(description="Detailed technical specifications required for this item")

class RequiredItemsList(BaseModel):
    items: List[RequiredItem]

class SpecRequirement(BaseModel):
    """Individual spec requirement extracted from RFP"""
    spec_name: str = Field(description="Name of the specification (e.g., 'voltage_rating', 'conductor_material')")
    required_value: str = Field(description="Required value or constraint (e.g., '600V', 'copper')")
    is_required: bool = Field(description="True if REQUIRED, False if OPTIONAL/PREFERRED")

class ExtractedSpecs(BaseModel):
    """Structured specifications extracted from RFP text"""
    specs: List[SpecRequirement]

class SpecComparisonResult(BaseModel):
    """Boolean comparison results from LLM - NO SCORES"""
    spec_matches: Dict[str, bool] = Field(
        description="Map of spec_name to True/False. True = candidate meets or exceeds requirement, False = does not meet"
    )
    comparison_table: str = Field(description="Markdown table showing RFP requirement vs Candidate value")

def normalize_spec_name(raw_name: str) -> Optional[str]:
    """
    Normalize spec names to canonical form.
    Returns None if the spec is not technical (e.g., quantity, cost, distance).
    """
    if not raw_name:
        return None
    
    name_lower = raw_name.lower().strip().replace(" ", "_")
    
    # REJECT non-technical specs immediately
    forbidden = ["quantity", "length", "distance", "cost", "price", "meters", "km", "budget", "application"]
    for forbidden_word in forbidden:
        if forbidden_word in name_lower:
            return None  # This is NOT a technical spec
    
    # Direct match to canonical
    if name_lower in CANONICAL_TECH_SPECS:
        return name_lower
    
    # Map common variations to canonical names
    mappings = {
        "voltage": "voltage_rating",
        "voltage_rating": "voltage_rating",
        "rated_voltage": "voltage_rating",
        "v_rating": "voltage_rating",
        
        "conductor": "conductor_material",
        "conductor_material": "conductor_material",
        "conductor_type": "conductor_material",
        "material": "conductor_material",
        
        "insulation": "insulation_type",
        "insulation_type": "insulation_type",
        "insulation_material": "insulation_type",
        
        "shielding": "shielding_type",
        "shielding_type": "shielding_type",
        "shield": "shielding_type",
        "shield_type": "shielding_type",
        
        "temperature": "temperature_rating",
        "temperature_rating": "temperature_rating",
        "temp_rating": "temperature_rating",
        "temp": "temperature_rating",
    }
    
    if name_lower in mappings:
        return mappings[name_lower]
    
    # Try partial matching for common variants
    for canonical in CANONICAL_TECH_SPECS:
        canonical_clean = canonical.replace("_", "")
        name_clean = name_lower.replace("_", "")
        if canonical_clean in name_clean or name_clean in canonical_clean:
            return canonical
    
    return None  # Unrecognized spec - discard


def normalize_spec_value(value: str) -> str:
    """Normalize spec values for consistent comparison"""
    if not value:
        return ""
    
    value_lower = value.lower().strip()
    
    # Apply normalization dictionary
    for key, normalized in SPEC_NORMALIZATIONS.items():
        value_lower = value_lower.replace(key, normalized)
    
    # Normalize temperature formats: "90°C" -> "90c", "90C" -> "90c"
    value_lower = re.sub(r'(\d+)\s*[°]?\s*c', r'\1c', value_lower)
    
    # Remove extra whitespace
    value_lower = re.sub(r'\s+', ' ', value_lower)
    
    return value_lower


def extract_quantity_from_text(text: str) -> Optional[float]:
    """
    Extract quantity in meters using regex patterns.
    Called BEFORE LLM to reliably capture quantity information.
    """
    if not text:
        return None
    
    # Pattern: "Quantity: 3000 meters" or "3000 meters" or "3000m"
    patterns = [
        r'quantity[:\s]+([\d,]+(?:\.\d+)?)\s*(?:meters|metre|m\b)',
        r'([\d,]+(?:\.\d+)?)\s*(?:meters|metre|m)\s*(?:required|needed)',
        r'(?:length|distance)[:\s]+([\d,]+(?:\.\d+)?)\s*(?:meters|metre|m\b)',
    ]
    
    text_lower = text.lower()
    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            # Remove commas and convert to float
            qty_str = match.group(1).replace(',', '')
            try:
                return float(qty_str)
            except ValueError:
                continue
    
    return None


def extract_required_specs(rfp_specs_text: str, llm) -> tuple[List[SpecRequirement], Optional[float]]:
    """
    Step 1: Extract structured specs from RFP using LLM, then validate and normalize
    Returns: (canonical_specs, quantity_meters)
    
    CRITICAL RULES:
    - Only CANONICAL_TECH_SPECS are allowed
    - Quantity is extracted separately and NOT treated as a spec
    - Missing specs get value = null
    - Non-canonical specs are discarded with warning
    """
    # STEP 0: Extract quantity FIRST using reliable regex (before LLM)
    quantity_meters = extract_quantity_from_text(rfp_specs_text)
    if quantity_meters:
        print(f"  -> Pre-extracted quantity: {quantity_meters} meters (via regex)")
    
    parser = JsonOutputParser(pydantic_object=ExtractedSpecs)
    
    canonical_list = ", ".join(CANONICAL_TECH_SPECS)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", f"""You are a Technical Specification Parser for electrical cables/wires.

Extract technical specifications from the RFP text. Focus on these categories:

ALLOWED TECHNICAL SPECS (use these names):
- voltage_rating: Extract from "voltage", "rated voltage", "V rating" (e.g., "600V", "1000V")
- conductor_material: Extract from "conductor", "conductor material" (e.g., "copper", "aluminum", "tinned copper")
- insulation_type: Extract from "insulation", "insulation type" (e.g., "XLPE", "PVC", "rubber")
- shielding_type: Extract from "shield", "shielding" (e.g., "braided", "foil", "unshielded")
- temperature_rating: Extract from "temperature", "temp rating" (e.g., "90C", "105C")

IGNORE (these are NOT specs):
- Quantity, length, meters, distance
- Cost, price, budget
- Application descriptions

For each spec you find:
- spec_name: use one of the 5 allowed names above
- required_value: the value from the RFP (e.g., "600V", "Copper", "XLPE")
- is_required: true if clearly REQUIRED/MANDATORY, false if OPTIONAL/PREFERRED

Example:
Input: "Voltage Rating: 600V minimum, Conductor: Copper (required)"
Output:
- spec_name: "voltage_rating", required_value: "600V", is_required: true
- spec_name: "conductor_material", required_value: "Copper", is_required: true

{{format_instructions}}"""),
        ("user", "{text}")
    ])
    
    chain = prompt | llm | parser
    
    print(f"Tech Agent: Calling LLM for spec extraction...")
    print(f"Tech Agent: Input text: '{rfp_specs_text[:300]}...'")
    
    try:
        result = chain.invoke({
            "text": rfp_specs_text,
            "format_instructions": parser.get_format_instructions()
        })
        raw_specs = result.get("specs", [])
        print(f"Tech Agent: LLM returned: {result}")
    except Exception as e:
        if "429" in str(e) or "ResourceExhausted" in str(e):
            print("Tech Agent: Quota exceeded during spec extraction. Sleeping 60s...")
            time.sleep(60)
            result = chain.invoke({
                "text": rfp_specs_text,
                "format_instructions": parser.get_format_instructions()
            })
            raw_specs = result.get("specs", [])
        else:
            raise e
    
    # VALIDATION PHASE: Enforce canonical contract in Python
    validated_specs = []
    
    print(f"Tech Agent: LLM extracted {len(raw_specs)} raw specs")
    
    for spec in raw_specs:
        spec_name = spec.get("spec_name", "")
        spec_value = spec.get("required_value", "")
        is_required = spec.get("is_required", False)
        
        print(f"  -> Raw spec: '{spec_name}' = '{spec_value}'")
        
        # Normalize the spec name to canonical form
        canonical_name = normalize_spec_name(spec_name)
        
        if canonical_name is None:
            # Discard non-canonical specs (quantity already extracted upfront)
            if not any(word in spec_name.lower() for word in ["quantity", "length", "meter"]):
                print(f"  -> WARNING: Discarding non-canonical spec: '{spec_name}'")
            continue
        
        # Normalize the value
        normalized_value = normalize_spec_value(spec_value)
        
        print(f"  -> ✓ Mapped to canonical: '{canonical_name}' = '{normalized_value if normalized_value else spec_value}'")
        
        validated_specs.append({
            "spec_name": canonical_name,
            "required_value": normalized_value if normalized_value else spec_value,
            "is_required": is_required
        })
    
    print(f"Tech Agent: Validated {len(validated_specs)} canonical specs")
    return validated_specs, quantity_meters


def compare_specs_with_llm(required_specs: List[SpecRequirement], candidate_info: str, llm) -> Dict[str, Any]:
    """
    Step 2: LLM compares specs and returns BOOLEAN results only
    NO SCORES - just True/False for each spec
    
    CRITICAL: LLM determines match/no-match based on technical equivalence
    - Voltage mismatch is CRITICAL (always False if different)
    - Missing candidate spec = False
    - Candidate meets or exceeds = True
    
    Returns: Dict with "spec_matches" or "comparison_error" - NEVER raises exceptions
    """
    # Build a clear requirement summary for the LLM
    spec_requirements = "\n".join([
        f"- {spec['spec_name']}: {spec['required_value']} ({'REQUIRED' if spec['is_required'] else 'OPTIONAL'})"
        for spec in required_specs
    ])
    
    # Build expected spec names for validation
    expected_spec_names = [spec['spec_name'] for spec in required_specs]
    
    parser = JsonOutputParser(pydantic_object=SpecComparisonResult)
    
    # PHASE 1: STRICT JSON-ONLY PROMPT - NO MARKDOWN, NO PROSE, NO TABLES
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a strict Technical Judge for electrical cable/wire specifications.

RFP Requirements:
{spec_requirements}

Candidate Product:
{candidate_info}

CRITICAL OUTPUT RULES:
- Return ONLY valid JSON. NO markdown, NO explanations, NO tables, NO prose.
- If you include ANY text outside JSON, the output will be discarded.
- Return EXACTLY this structure:

{{
  "spec_matches": {{
    "voltage_rating": true,
    "conductor_material": false,
    "insulation_type": true,
    "shielding_type": true,
    "temperature_rating": true
  }},
  "comparison_table": "| Spec | RFP | Candidate | Match |\\n|------|-----|-----------|-------|\\n| voltage_rating | 600V | 600V | ✓ |"
}}

MATCHING RULES:
- voltage_rating: Candidate MUST match or exceed
- conductor_material: EXACT match required
- insulation_type: EXACT match or equivalent
- shielding_type: EXACT match or better
- temperature_rating: Candidate MUST meet or exceed
- Missing/unknown candidate spec = false

JSON ONLY. NO OTHER TEXT."""),
        ("user", "Compare the specs and return JSON only.")
    ])
    
    chain = prompt | llm | parser
    
    # PHASE 2: ROBUST JSON PARSING WITH RETRY
    for attempt in range(2):  # Two attempts: normal + strict retry
        try:
            result = chain.invoke({
                "spec_requirements": spec_requirements,
                "candidate_info": candidate_info,
                "format_instructions": "Return valid JSON only. No other text."
            })
            
            # PHASE 4: GUARD AGAINST BAD LLM OUTPUT
            if "spec_matches" not in result:
                if attempt == 0:
                    print(f"Tech Agent: WARNING - spec_matches missing in LLM output, retrying...")
                    time.sleep(2)
                    continue  # Retry once
                else:
                    # Second attempt failed - return structured failure
                    print(f"Tech Agent: ERROR - Invalid LLM output after retry")
                    return {
                        "comparison_error": True,
                        "reason": "LLM returned invalid JSON structure",
                        "spec_matches": {spec: False for spec in expected_spec_names}
                    }
            
            # Validate spec_matches is a dictionary
            if not isinstance(result["spec_matches"], dict):
                if attempt == 0:
                    print(f"Tech Agent: WARNING - spec_matches is not a dict, retrying...")
                    time.sleep(2)
                    continue
                else:
                    return {
                        "comparison_error": True,
                        "reason": "spec_matches is not a dictionary",
                        "spec_matches": {spec: False for spec in expected_spec_names}
                    }
            
            # Success - return result
            return result
            
        except Exception as e:
            error_str = str(e)
            
            # Handle rate limiting
            if "429" in error_str or "ResourceExhausted" in error_str:
                print("Tech Agent: Quota exceeded during comparison. Sleeping 60s...")
                time.sleep(60)
                continue  # Retry
            
            # Handle JSON parsing errors
            if "OutputParserException" in error_str or "JSONDecodeError" in error_str:
                if attempt == 0:
                    # First attempt failed - try stricter prompt
                    print(f"Tech Agent: JSON parse error on attempt {attempt+1}, retrying with stricter prompt...")
                    # Update prompt to be even stricter for retry
                    prompt = ChatPromptTemplate.from_messages([
                        ("system", "RETURN JSON ONLY. NO TEXT. Use this exact format: {{\"spec_matches\": {{...}}, \"comparison_table\": \"...\"}}"),
                        ("user", "Requirements: {spec_requirements}\nCandidate: {candidate_info}\nJSON only:")
                    ])
                    chain = prompt | llm | parser
                    time.sleep(2)
                    continue
                else:
                    # Second attempt failed - return structured failure (NO CRASH)
                    print(f"Tech Agent: JSON parsing failed after retry. LLM output invalid.")
                    return {
                        "comparison_error": True,
                        "reason": "Invalid LLM JSON output after retry",
                        "spec_matches": {spec: False for spec in expected_spec_names}
                    }
            else:
                # Unexpected error on second attempt - return structured failure
                if attempt == 1:
                    print(f"Tech Agent: Unexpected error during comparison: {e}")
                    return {
                        "comparison_error": True,
                        "reason": f"LLM comparison failed: {error_str[:100]}",
                        "spec_matches": {spec: False for spec in expected_spec_names}
                    }
                # First attempt - try once more
                time.sleep(2)
                continue
    
    # Should never reach here, but safety net
    return {
        "comparison_error": True,
        "reason": "Max retry attempts exceeded",
        "spec_matches": {spec: False for spec in expected_spec_names}
    }


def calculate_match_score(required_specs: List[SpecRequirement], spec_matches: Dict[str, bool]) -> Dict[str, Any]:
    """
    Step 3: DETERMINISTIC Python scoring
    Only REQUIRED specs count toward the score.
    Score = (matched_required / total_required) * 100
    """
    required_only = [spec for spec in required_specs if spec['is_required']]
    
    if not required_only:
        # Edge case: no required specs means we accept based on optional matches
        return {
            "match_percent": 100.0,
            "matched_required": 0,
            "total_required": 0,
            "decision": "ACCEPT",
            "reasoning": "No mandatory requirements specified"
        }
    
    total_required = len(required_only)
    matched_required = sum(
        1 for spec in required_only 
        if spec_matches.get(spec['spec_name'], False)
    )
    
    # Pure math - no LLM involved
    match_percent = (matched_required / total_required) * 100.0
    
    # Apply deterministic thresholds
    if match_percent >= THRESHOLD_ACCEPT:
        decision = "ACCEPT"
    elif match_percent >= THRESHOLD_FLAG_FOR_REVIEW:
        decision = "FLAG_FOR_REVIEW"
    else:
        decision = "REJECT"
    
    return {
        "match_percent": round(match_percent, 2),
        "matched_required": matched_required,
        "total_required": total_required,
        "decision": decision,
        "reasoning": f"Matched {matched_required}/{total_required} required specs ({match_percent:.1f}%)"
    }
def tech_agent(state: TechAgentState) -> TechAgentState:
    """
    Technical Agent Node (REFACTORED FOR DETERMINISM):
    1. Parses RFP Product Summary into distinct items (LLM).
    2. For each item:
       a. Extract structured specs (LLM)
       b. Normalize specs (Python)
       c. Retrieve candidates from Vector DB
       d. Compare specs (LLM returns booleans only)
       e. Calculate match score (100% Python math)
    3. Apply thresholds and select top candidates.
    """
    rfp_data = state.get("selected_rfp")
    if not rfp_data:
        return {**state, "error": "No RFP data provided to Tech Agent"}

    products_required_text = rfp_data.get("products_required", "")
    if not products_required_text:
        return {**state, "error": "No products required text found in RFP"}

    print("Tech Agent: Parsing requirements...")
    
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    parser = JsonOutputParser(pydantic_object=RequiredItemsList)
    
    parse_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert Technical Engineer. Break down the following RFP product requirements into a list of distinct required items with their specific technical specs.\n{format_instructions}"),
        ("user", "{text}")
    ])
    
    try:
        chain = parse_prompt | llm | parser
        parsed_items = chain.invoke({
            "text": products_required_text,
            "format_instructions": parser.get_format_instructions()
        })
        required_items = parsed_items.get("items", [])
    except Exception as e:
        if "429" in str(e) or "ResourceExhausted" in str(e):
            print("Tech Agent: Quota exceeded during parsing. Sleeping 60s...")
            time.sleep(60)
            parsed_items = chain.invoke({
                "text": products_required_text,
                "format_instructions": parser.get_format_instructions()
            })
            required_items = parsed_items.get("items", [])
        else:
            print(f"Tech Agent: Error parsing requirements: {e}")
            return {**state, "error": f"Failed to parse requirements: {e}"}

    final_proposal = []

    for item in required_items:
        item_name = item["item_name"]
        specs_text = item["technical_specs"]
        print(f"Tech Agent: Processing '{item_name}'...")
        
        # Rate limit protection
        time.sleep(4)
        
        # STEP 1: Extract structured specs from RFP (LLM) then validate (Python)
        print(f"  -> Extracting specs...")
        print(f"  -> Input text length: {len(specs_text)} characters")
        print(f"  -> First 200 chars: {specs_text[:200]}")
        
        try:
            required_specs, quantity_meters = extract_required_specs(specs_text, llm)
        except Exception as e:
            print(f"Tech Agent: Error extracting specs for {item_name}: {e}")
            import traceback
            traceback.print_exc()
            continue
        
        if not required_specs:
            print(f"Tech Agent: No valid canonical specs extracted for {item_name}")
            final_proposal.append({
                "rfp_item": item_name,
                "recommended_sku": None,
                "product_name": None,
                "spec_match_percent": 0.0,
                "decision": "NO_SPECS",
                "comparison_table": "No valid technical specifications extracted",
                "reasoning": "Failed to extract canonical specs from RFP",
                "top_3_candidates": [],
                "quantity_meters": quantity_meters  # Store for pricing
            })
            continue
        
        # STEP 2: Retrieve candidates from Vector DB
        print(f"  -> Searching vector DB...")
        candidates = search_similar_products(f"{item_name} {specs_text}", limit=3)
        
        if not candidates:
            print(f"Tech Agent: No candidates found for {item_name}")
            final_proposal.append({
                "rfp_item": item_name,
                "recommended_sku": None,
                "product_name": None,
                "spec_match_percent": 0.0,
                "decision": "NO_CANDIDATES",
                "comparison_table": "No matching products found in database",
                "reasoning": "Vector DB returned no candidates",
                "top_3_candidates": [],
                "quantity_meters": quantity_meters  # Store for pricing
            })
            continue

        scored_candidates = []
        
        # STEP 3 & 4: Compare and Score each candidate
        for candidate in candidates:
            time.sleep(8)  # Longer rate limit protection
            
            candidate_specs_str = json.dumps(candidate.get("specs", {}), indent=2)
            candidate_info = f"""Product: {candidate.get('product_name')}
SKU: {candidate.get('sku_id')}
Description: {candidate.get('description', '')}
Specifications:
{candidate_specs_str}"""
            
            try:
                # LLM returns boolean matches only (or structured failure)
                print(f"    -> Comparing {candidate['sku_id']}...")
                comparison_result = compare_specs_with_llm(required_specs, candidate_info, llm)
                
                # PHASE 4: GUARD AGAINST BAD LLM OUTPUT - check for error before scoring
                if comparison_result.get("comparison_error"):
                    print(f"    -> {candidate['sku_id']}: INVALID - {comparison_result.get('reason')}")
                    # Mark candidate as invalid and skip scoring
                    candidate_entry = {
                        "sku_id": candidate["sku_id"],
                        "product_name": candidate["product_name"],
                        "specs": candidate["specs"],
                        "match_percent": 0.0,
                        "decision": "ERROR",
                        "comparison_table": f"ERROR: {comparison_result.get('reason')}",
                        "reasoning": "LLM comparison failed",
                        "matched_required": 0,
                        "total_required": len([s for s in required_specs if s['is_required']])
                    }
                    scored_candidates.append(candidate_entry)
                    continue  # PHASE 5: Continue safely - one bad response doesn't fail whole RFP
                
                # Validate spec_matches exists (safety check)
                if "spec_matches" not in comparison_result:
                    print(f"    -> {candidate['sku_id']}: INVALID - spec_matches missing")
                    candidate_entry = {
                        "sku_id": candidate["sku_id"],
                        "product_name": candidate["product_name"],
                        "specs": candidate["specs"],
                        "match_percent": 0.0,
                        "decision": "ERROR",
                        "comparison_table": "ERROR: Invalid LLM response",
                        "reasoning": "Missing spec_matches in LLM output",
                        "matched_required": 0,
                        "total_required": len([s for s in required_specs if s['is_required']])
                    }
                    scored_candidates.append(candidate_entry)
                    continue
                
                # Python calculates the score deterministically (only called if comparison valid)
                score_result = calculate_match_score(required_specs, comparison_result["spec_matches"])
                
                # PHASE 3: Generate comparison table in Python (not from LLM markdown)
                comparison_table = comparison_result.get("comparison_table", "")
                
                candidate_entry = {
                    "sku_id": candidate["sku_id"],
                    "product_name": candidate["product_name"],
                    "specs": candidate["specs"],
                    "match_percent": score_result["match_percent"],
                    "decision": score_result["decision"],
                    "comparison_table": comparison_table,
                    "reasoning": score_result["reasoning"],
                    "matched_required": score_result["matched_required"],
                    "total_required": score_result["total_required"]
                }
                scored_candidates.append(candidate_entry)
                
                print(f"    -> {candidate['sku_id']}: {score_result['match_percent']}% ({score_result['decision']})")
                
            except Exception as e:
                # This should never happen now (compare_specs_with_llm doesn't raise)
                # But keep as final safety net
                print(f"Tech Agent: Unexpected error comparing {candidate['sku_id']}: {e}")
                import traceback
                traceback.print_exc()
                # Continue to next candidate instead of failing completely
                continue

        # Sort by match percent descending
        scored_candidates.sort(key=lambda x: x["match_percent"], reverse=True)
        
        # Select top 3
        top_3 = scored_candidates[:3]
        
        if top_3:
            best_match = top_3[0]
            
            proposal_item = {
                "rfp_item": item_name,
                "recommended_sku": best_match["sku_id"],
                "product_name": best_match["product_name"],
                "spec_match_percent": best_match["match_percent"],
                "decision": best_match["decision"],
                "comparison_table": best_match["comparison_table"],
                "reasoning": best_match["reasoning"],
                "matched_required": best_match["matched_required"],
                "total_required": best_match["total_required"],
                "top_3_candidates": top_3,
                "quantity_meters": quantity_meters  # CRITICAL: Store for pricing, NOT for matching
            }
            final_proposal.append(proposal_item)
        else:
            # No candidates scored successfully
            final_proposal.append({
                "rfp_item": item_name,
                "recommended_sku": None,
                "product_name": None,
                "spec_match_percent": 0.0,
                "decision": "ERROR",
                "comparison_table": "Failed to compare candidates",
                "reasoning": "All candidate comparisons failed",
                "top_3_candidates": [],
                "quantity_meters": quantity_meters  # Store for pricing
            })

    return {**state, "technical_proposal": final_proposal}
