# Agentic RFP Response System

## System Overview
This system is a multi-agent AI workflow designed to automate the end-to-end process of responding to B2B Requests for Proposals (RFPs). Utilizing a graph-based architecture, it autonomously discovers opportunities, matches technical specifications against an internal OEM product catalog using vector search, and generates precise commercial proposals with deterministic pricing logic.

## Tech Stack
*   **Language:** Python 3.11
*   **Orchestration:** LangGraph, LangChain
*   **Vector Database:** Zilliz (Milvus)
*   **LLM:** OpenAI (GPT-4o-mini)
*   **ETL/Scraping:** BeautifulSoup4, Pandas

## Project Structure
```
.
├── agents/
│   ├── orchestrator.py   # LangGraph state machine definition
│   ├── sales_agent.py    # RFP discovery, filtering, and extraction
│   ├── tech_agent.py     # RAG-based spec matching and SKU selection
│   └── pricing_agent.py  # Deterministic cost calculation
├── tools/
│   ├── mock_data.py      # Synthetic data generation and Vector DB seeding
│   ├── vector_db.py      # Zilliz/Milvus interface for semantic search
│   └── web_scraper.py    # HTML parsing and metadata extraction
├── data/
│   ├── product_pricing.csv # Material cost lookup
│   └── service_pricing.csv # Testing service cost lookup
├── main.py               # Application entry point
└── requirements.txt      # Dependency manifest
```

## Setup & Configuration

### Prerequisites
Ensure the following environment variables are set in a `.env` file:
```bash
OPENAI_API_KEY=sk-...
ZILLIZ_CLOUD_URI=https://...
ZILLIZ_CLOUD_API_KEY=...
```

### Installation
```bash
pip install -r requirements.txt
```

## Usage Workflow

### 1. Seed Vector Database
Initialize the Zilliz collection with synthetic OEM cable datasheets and embeddings.
```bash
python tools/mock_data.py
```

### 2. Execute Workflow
Run the orchestrator to process target URLs and generate a proposal.
```bash
python main.py
```

## Logic Flow
1.  **Ingestion:** The **Sales Agent** scrapes target URLs, parsing HTML to extract RFP metadata.
2.  **Filtering:** RFPs are discarded if the due date is > 3 months from the current date.
3.  **Extraction:** Valid RFPs are analyzed to extract "Products Required" and "Testing Requirements".
4.  **Retrieval & Matching:** The **Technical Agent** embeds requirements, queries the Vector DB for candidate SKUs, and uses an LLM Judge to score technical compliance (Spec Match %).
5.  **Pricing:** The **Pricing Agent** maps selected SKUs and required tests to CSV pricing tables to calculate total project cost.
6.  **Output:** The **Orchestrator** compiles a consolidated report containing the Technical Solution and Commercial Proposal.
