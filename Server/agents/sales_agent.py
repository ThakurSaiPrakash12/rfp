from typing import List, Dict, Any, TypedDict, Optional
from datetime import datetime, timedelta
import time
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from tools.web_scraper import scrape_url, extract_rfp_metadata
from dateutil import parser as dateparser


RFP_DUE_DATE_WINDOW_DAYS = 90

class SalesAgentState(TypedDict):
    urls: List[str]
    selected_rfp: Optional[Dict[str, Any]]
    error: Optional[str]

class RFPDetails(BaseModel):
    products_required: str = Field(description="Complete verbatim text of the 'Products Required' or 'Technical Specifications' section. Include ALL technical details, specs, quantities, and requirements. Do NOT summarize - copy the full section.")
    testing_requirements: str = Field(description="Complete verbatim text of the 'Testing Requirements' or 'Quality Requirements' section. Include all test names and requirements. Do NOT summarize - copy the full section.")


def is_rfp_within_date_window(due_date: datetime, window_days: int = RFP_DUE_DATE_WINDOW_DAYS) -> bool:
    """
    Explicit, testable date filter.
    Returns True if due_date is between today and today + window_days.
    """
    if not due_date:
        return False
    
    if due_date.tzinfo is not None:
        due_date = due_date.replace(tzinfo=None)
    
    today = datetime.now()
    cutoff_date = today + timedelta(days=window_days)
    
    return today <= due_date <= cutoff_date


def extract_rfp_details(text_content: str, llm) -> RFPDetails:
    """
    Extract RFP details using LLM.
    CRITICAL: Extract VERBATIM sections, do NOT summarize.
    """
    parser = PydanticOutputParser(pydantic_object=RFPDetails)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert Sales Agent analyzing an RFP document.

Extract these sections VERBATIM (word-for-word) from the RFP:

1. **products_required**: Find the section titled "Products Required" or "Technical Specifications" or "Items Required"
   - Copy the ENTIRE section including:
     * Item names/titles
     * ALL technical specifications (voltage, materials, temperature, etc.)
     * Quantities
     * Any technical details or requirements
   - Do NOT summarize or paraphrase
   - If multiple items, include them all

2. **testing_requirements**: Find the section about testing, quality assurance, or validation
   - Copy the ENTIRE section verbatim
   - Include all test names and requirements
   - Do NOT summarize

If a section is not found, return "Not specified in RFP".

{format_instructions}"""),
        ("user", "{text}")
    ])
    
    chain = prompt | llm | parser
    
    # Truncate for safety
    truncated_text = text_content[:15000]
    
    try:
        details = chain.invoke({
            "text": truncated_text,
            "format_instructions": parser.get_format_instructions()
        })
        return details
    except Exception as e:
        print(f"Sales Agent: Error extracting details: {e}")
        return RFPDetails(
            products_required="Error extracting product details",
            testing_requirements="Error extracting testing details"
        )

def sales_agent(state: SalesAgentState) -> SalesAgentState:
    """
    Sales Agent Node (REFACTORED FOR RELIABILITY):
    1. Scrapes URLs.
    2. Extracts metadata (title, due date, summary).
    3. Filters RFPs using explicit date window.
    4. Selects first valid RFP.
    5. Extracts detailed requirements.
    Returns structured error if no valid RFP found.
    """
    urls = state.get("urls", [])
    
    if not urls:
        return {
            "urls": urls,
            "selected_rfp": None,
            "error": "No URLs provided to Sales Agent"
        }
    
    valid_rfps = []
    skipped_rfps = []
    failed_urls = []
    
    print(f"Sales Agent: Processing {len(urls)} URLs...")
    print(f"Sales Agent: Date filter = within next {RFP_DUE_DATE_WINDOW_DAYS} days")

    for url in urls:
        # Rate limit protection
        time.sleep(4)
        
        print(f"Sales Agent: Scraping {url}...")
        
        # STEP 1: Scrape URL
        text_content = scrape_url(url)
        if not text_content:
            print(f"Sales Agent: Failed to scrape {url}")
            failed_urls.append(url)
            continue
        
        # Quick keyword filter (avoid LLM call if clearly not an RFP)
        if "rfp" not in text_content.lower() and "proposal" not in text_content.lower() and "tender" not in text_content.lower():
            print(f"Sales Agent: Skipping {url} - No RFP keywords found")
            skipped_rfps.append((url, "No RFP keywords"))
            continue

        # STEP 2: Extract metadata (title, due date, summary)
        metadata = extract_rfp_metadata(text_content)
        
        if not metadata.rfp_title or metadata.rfp_title == "Error":
            print(f"Sales Agent: Skipping {url} - Failed to extract RFP metadata")
            skipped_rfps.append((url, "Metadata extraction failed"))
            continue
        
        # STEP 3: Date filtering (explicit and testable)
        if not metadata.due_date:
            print(f"Sales Agent: Skipping '{metadata.rfp_title}' - No due date found")
            skipped_rfps.append((metadata.rfp_title, "No due date"))
            continue
        
        rfp_due_date = metadata.due_date if isinstance(metadata.due_date, datetime) else dateparser.parse(metadata.due_date)
        
        if not is_rfp_within_date_window(rfp_due_date):
            print(f"Sales Agent: Skipping '{metadata.rfp_title}' - Due date {rfp_due_date.date()} outside window")
            skipped_rfps.append((metadata.rfp_title, f"Due date {rfp_due_date.date()} outside window"))
            continue
        
        # Valid RFP found
        valid_rfps.append((metadata, text_content, url))
        print(f"Sales Agent: ✓ Valid RFP found: '{metadata.rfp_title}' (Due: {rfp_due_date.date()})")

    # STEP 4: Selection logic
    if not valid_rfps:
        error_msg = f"No valid RFPs found. Processed {len(urls)} URLs. "
        error_msg += f"Skipped: {len(skipped_rfps)}, Failed: {len(failed_urls)}"
        
        print(f"\n❌ {error_msg}")
        if skipped_rfps:
            print("Skipped RFPs:")
            for rfp, reason in skipped_rfps[:5]:  # Show first 5
                print(f"  - {rfp}: {reason}")
        
        return {
            "urls": urls,
            "selected_rfp": None,
            "error": error_msg
        }
    
    # Select first valid RFP
    selected_metadata, selected_text, selected_url = valid_rfps[0]
    print(f"\nSales Agent: Selected RFP: '{selected_metadata.rfp_title}'")
    
    # STEP 5: Extract detailed requirements using LLM
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    details = extract_rfp_details(selected_text, llm)
    
    output = {
        "rfp_title": selected_metadata.rfp_title,
        "due_date": selected_metadata.due_date.isoformat() if selected_metadata.due_date else None,
        "summary": selected_metadata.summary,
        "download_link": selected_metadata.download_link,
        "url": selected_url,
        "products_required": details.products_required,
        "testing_requirements": details.testing_requirements
    }
    
    return {
        "urls": urls,
        "selected_rfp": output,
        "error": None
    }
