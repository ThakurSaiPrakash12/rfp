from typing import List, Optional
from datetime import datetime
import requests
import io
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
import time
import pypdf
from dateutil import parser as dateparser

class RFPMetadata(BaseModel):
    rfp_title: str = Field(description="The title of the RFP")
    due_date: Optional[datetime] = Field(description="The due date for the RFP submission")
    summary: str = Field(description="A brief summary of the RFP")
    download_link: Optional[str] = Field(description="Link to download the full RFP document")

def get_google_drive_pdf_link(url: str) -> str:
    """Converts a Google Drive shareable link to a downloadable PDF link."""
    if 'drive.google.com' in url:
        match = re.search(r'/d/([a-zA-Z0-9-_]+)', url)
        if match:
            file_id = match.group(1)
            return f"https://drive.google.com/uc?export=download&id={file_id}"
    return url

def scrape_url(url: str) -> str:
    """Scrapes the content of a URL and returns the text. Handles PDF files and PDF embeds, including Google Drive."""
    try:
        # specific headers to avoid being blocked by some sites
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Handle Google Drive links specially
        if 'drive.google.com' in url:
            download_url = get_google_drive_pdf_link(url)
            print(f"Detected Google Drive link. Converting to download URL: {download_url}")
            response = requests.get(download_url, headers=headers, timeout=15)
        else:
            response = requests.get(url, headers=headers, timeout=15)
        
        response.raise_for_status()
        
        content_type = response.headers.get('Content-Type', '').lower()
        
        if 'application/pdf' in content_type or url.lower().endswith('.pdf') or 'drive.google.com' in url:
            return extract_text_from_pdf(response.content)

        soup = BeautifulSoup(response.content, 'html.parser')
        
        pdf_link = None
        embed_tag = soup.find('embed', type='application/pdf')
        if embed_tag and embed_tag.get('src'):
            pdf_link = embed_tag['src']
        
        if not pdf_link:
            iframe_tag = soup.find('iframe')
            if iframe_tag and iframe_tag.get('src') and iframe_tag['src'].lower().endswith('.pdf'):
                pdf_link = iframe_tag['src']
                
        if pdf_link:
            full_pdf_url = urljoin(url, pdf_link)
            print(f"Found embedded PDF at: {full_pdf_url}. Fetching...")
            pdf_response = requests.get(full_pdf_url, headers=headers, timeout=15)
            pdf_response.raise_for_status()
            return extract_text_from_pdf(pdf_response.content)
        
        for script in soup(["script", "style", "nav", "footer"]):
            script.decompose()
            
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return ""

def extract_text_from_pdf(pdf_content: bytes) -> str:
    """Extracts text from PDF bytes using pypdf."""
    try:
        pdf_file = io.BytesIO(pdf_content)
        reader = pypdf.PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return ""

def extract_due_date_from_text(text: str) -> Optional[datetime]:
    """
    Attempts to extract due date from text using regex patterns.
    This serves as a fallback when LLM extraction fails.
    """
    if not text:
        return None
    
    # Common date patterns in RFPs
    patterns = [
        r'due\s+(?:date|by|on)\s*:?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
        r'deadline\s*:?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
        r'submission\s+deadline\s*:?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
        r'(?:response|proposal)\s+due\s*:?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})',
        r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})',  # MM/DD/YYYY or MM-DD-YYYY
        r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',  # YYYY/MM/DD or YYYY-MM-DD
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                date_str = match.group(1)
                parsed_date = dateparser.parse(date_str)
                if parsed_date:
                    # Remove timezone info for consistency
                    if parsed_date.tzinfo is not None:
                        parsed_date = parsed_date.replace(tzinfo=None)
                    return parsed_date
            except Exception:
                continue
    
    return None


def extract_rfp_metadata(text_content: str) -> RFPMetadata:
    """Extracts RFP metadata from text content using an LLM, with fallback to regex patterns."""
    if not text_content:
        return RFPMetadata(rfp_title="Error", summary="No content to extract from", due_date=None, download_link=None)

    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    parser = PydanticOutputParser(pydantic_object=RFPMetadata)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert RFP analyzer. Extract the following metadata from the provided text content of an RFP webpage.\n{format_instructions}\nIf a field is not found, return null or an empty string as appropriate."),
        ("user", "{text}")
    ])
    
    chain = prompt | llm | parser
    
    truncated_content = text_content[:15000] 
    
    try:
        try:
            metadata = chain.invoke({"text": truncated_content, "format_instructions": parser.get_format_instructions()})
        except Exception as e:
            if "429" in str(e) or "ResourceExhausted" in str(e):
                print("Quota Exceeded. Sleeping for 60 seconds before retrying...")
                time.sleep(60)
                metadata = chain.invoke({"text": truncated_content, "format_instructions": parser.get_format_instructions()})
            else:
                raise e
        
        if not metadata.due_date:
            print("LLM did not extract due date. Attempting regex fallback...")
            fallback_date = extract_due_date_from_text(text_content)
            if fallback_date:
                metadata.due_date = fallback_date
                print(f"Fallback extraction successful. Found due date: {fallback_date}")
        
        return metadata
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        # Try fallback date extraction even if metadata extraction fails
        fallback_date = extract_due_date_from_text(text_content)
        return RFPMetadata(
            rfp_title="Error extracting title", 
            summary=f"Extraction failed: {str(e)}", 
            due_date=fallback_date,
            download_link=None
        )