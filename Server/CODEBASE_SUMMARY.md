# CODEBASE SUMMARY

**Project:** Agentic RFP Response System  
**Purpose:** AI-powered automation for B2B Request for Proposal responses  
**Date Analyzed:** December 14, 2025

---

## High-Level Overview

### What Problem This Solves
This system automates the end-to-end process of responding to B2B Requests for Proposals (RFPs) for OEM cable/electrical equipment vendors. It:
- Discovers RFPs from URLs (web scraping + PDF parsing)
- Filters opportunities by due date (within 3 months)
- Matches technical specifications using vector search against an internal product catalog
- Generates pricing proposals using deterministic logic + historical RFP data
- Produces final proposal documents ready for submission

### Target Users
- **Sales Teams**: Who need to discover and filter RFP opportunities
- **Technical Engineers**: Who match product specifications
- **Pricing Specialists**: Who need to generate competitive quotes quickly
- **Business Development**: Looking to scale RFP response capacity without proportional headcount

### Project Classification
**MVP / Proof of Concept**  
Evidence:
- Mock/dummy data files (dummy_pricing.csv, synthetic vector DB)
- Single hardcoded Google Drive URL in demo
- No authentication/authorization
- Basic error handling
- No production deployment configuration

---

## Architecture Overview

### System Type
**Backend AI Agent System** (No frontend, CLI-based)

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Runtime** | Python 3.11 | Core language |
| **Orchestration** | LangGraph | Multi-agent workflow state machine |
| **LLM Framework** | LangChain | Agent prompting, parsers, chains |
| **LLM Provider** | Groq (llama-3.1-8b-instant) | Primary LLM for reasoning |
| **Vector DB** | Zilliz Cloud (Milvus) | Semantic product search |
| **Embeddings** | HuggingFace (all-MiniLM-L6-v2) | Local embedding generation |
| **Web Scraping** | BeautifulSoup4, requests | HTML/PDF extraction |
| **PDF Processing** | pypdf | PDF text extraction |
| **Data Processing** | Pandas | CSV pricing data manipulation |

### Component Communication

```
┌─────────────┐
│   main.py   │ ← Entry point (fully automated)
└──────┬──────┘
       │ invokes
       ▼
┌──────────────────────────────────────────────┐
│        LangGraph Orchestrator                │
│   (agents/orchestrator.py)                   │
└──────┬───────────────────────────────────────┘
       │ coordinates
       ▼
┌──────────────────────────────────────────────┐
│          3 Sequential Agent Nodes            │
├──────────────────────────────────────────────┤
│ 1. Sales Agent  → 2. Tech Agent → 3. Pricing│
└──────┬───────────────┬──────────────┬────────┘
       │               │              │
       ▼               ▼              ▼
┌─────────────┐ ┌──────────┐  ┌────────────┐
│ Web Scraper │ │ Vector DB│  │ CSV Files  │
│  + LLM      │ │ (Zilliz) │  │ + LLM      │
└─────────────┘ └──────────┘  └────────────┘
```

**State Flow:**
- State passed as TypedDict between agents
- Each agent reads/modifies specific state keys
- Conditional branching based on state (e.g., "No RFP found" → END)
- No database persistence (stateless execution)

### Alternative Entry Point: Human-in-the-Loop (HITL)

```
┌──────────────────┐
│ main_hitl.py     │ ← Interactive pricing approval
└─────────┬────────┘
          │ invokes TWO separate graphs
          ▼
┌─────────────────────────────────────────────┐
│  Graph 1: Sales + Tech (auto)               │
│  Graph 2: Pricing (with human checkpoints)  │
└─────────────────────────────────────────────┘
```

---

## Directory & Module Breakdown

### `/agents/` - Agent Logic
| File | Purpose | Key Functions | Dependencies |
|------|---------|---------------|--------------|
| `orchestrator.py` | Graph builder & report generator | `build_graph()`, `build_graph_with_hitl()`, `print_report()`, `save_report()` | All agents |
| `sales_agent.py` | RFP discovery & filtering | `sales_agent(state)` - scrapes URLs, filters by date, extracts requirements | web_scraper, Groq LLM |
| `tech_agent.py` | Spec matching & product selection | `tech_agent(state)` - parses requirements, searches vector DB, scores matches | vector_db, Groq LLM |
| `pricing_agent.py` | Deterministic pricing | `pricing_agent(state)` - CSV lookup, keyword matching for tests | Pandas, CSV files |
| `pricing_agent_hitl.py` | Interactive pricing (HITL) | `build_pricing_graph_with_hitl()`, `human_review_node()` | rfp_history, LangGraph interrupts |

**Entry Points:**
- `sales_agent(state)` - First node in graph
- `build_graph()` - Creates executable workflow

**Anti-Patterns:**
- ⚠️ **Global sleep timers** (4 sec between LLM calls, 60 sec on quota errors) - hardcoded rate limiting
- ⚠️ **Tight coupling**: Orchestrator imports all agents directly
- ⚠️ **Magic numbers**: 3-month filter, 15000 char truncation, 90-day timedelta

### `/tools/` - Utility Modules
| File | Purpose | Key Functions | Notes |
|------|---------|---------------|-------|
| `web_scraper.py` | URL → Text extraction | `scrape_url()`, `extract_rfp_metadata()` | Handles Google Drive PDFs, regex fallback for dates |
| `vector_db.py` | Zilliz/Milvus interface | `search_similar_products(query, limit)` | Returns top-k semantic matches |
| `mock_data.py` | Synthetic data seeding | `setup_vector_db()`, `generate_synthetic_data()` | Creates 20 dummy OEM cables |
| `rfp_history.py` | Historical RFP analysis | `search_previous_rfps()`, `get_pricing_context()` | Reads `/previous_rfps/` folder |
| `rfp_parser.py` | **EMPTY FILE** | - | Placeholder, not implemented |

**Anti-Patterns:**
- ⚠️ `rfp_parser.py` is a **dead file** (0 bytes)
- ⚠️ Mock data hardcoded to 20 records only

### `/data/` - Static Pricing Data
| File | Schema | Purpose |
|------|--------|---------|
| `product_pricing.csv` | `sku_id, unit_price` | Material costs (OEM-101 to OEM-120) |
| `service_pricing.csv` | `test_name, cost` | Testing service costs (10 test types) |
| `dummy_pricing.csv` | Unknown (not used in code) | Legacy/unused |
| `dummy_services.csv` | Unknown (not used in code) | Legacy/unused |

**Data Integrity Concerns:**
- No schema validation
- SKU range hardcoded (OEM-101 to OEM-120)
- If CSV lookup fails, item cost = $0.00 (silent failure)

### `/previous_rfps/` - Historical Context
- Contains `.gitkeep` only (empty folder in repo)
- Used by `rfp_history.py` to search previous RFP PDFs
- If empty → defaults to 15% margin, 0% win rate

### Root Files
| File | Purpose | Notes |
|------|---------|-------|
| `main.py` | Fully automated workflow | Runs all 3 agents sequentially |
| `main_hitl.py` | Human-in-the-loop workflow | Splits into 2 graphs, interactive pricing |
| `requirements.txt` | Dependencies | 16 packages (langchain, langgraph, pymilvus, etc.) |
| `final_proposal.md` | Generated output sample | Shows road repair RFP (0% match - bad demo) |
| `README.md` | Documentation | Accurate, well-structured |

---

## Core Features & Flows

### Main User Flow (Automated)

```
START: python main.py
  ↓
1. Setup Vector DB (tools/mock_data.py)
   - Checks Zilliz connection
   - Seeds 20 synthetic OEM cables if empty
  ↓
2. Sales Agent (agents/sales_agent.py)
   Step 2.1: Scrape each URL
     - BeautifulSoup for HTML
     - pypdf for embedded PDFs
     - Special handling for Google Drive links
   Step 2.2: Extract metadata (LLM call #1)
     - RFP title, due date, summary, download link
     - Fallback: Regex for date extraction
   Step 2.3: Filter by date
     - Keep only if: today <= due_date <= today + 90 days
     - Optimization: Skip if no "rfp"/"proposal"/"tender" keywords
   Step 2.4: Select first valid RFP
   Step 2.5: Extract details (LLM call #2)
     - Products required
     - Testing requirements
  ↓
  IF no valid RFP → END with error
  ↓
3. Tech Agent (agents/tech_agent.py)
   Step 3.1: Parse requirements into items (LLM call #3)
     - Breaks down "Products Required" into discrete items
   Step 3.2: For each item:
     - Query vector DB (semantic search, top 2 candidates)
     - Compare specs (LLM call #4 per candidate)
       • Score 0-100% match
       • Generate comparison table
       • Reasoning text
     - Select best match (highest score)
   Step 3.3: Return top 3 candidates per item
  ↓
4. Pricing Agent (agents/pricing_agent.py)
   Step 4.1: Lookup SKU prices in product_pricing.csv
   Step 4.2: Keyword match testing requirements
     - Extract keywords from test names
     - Match ALL keywords in requirements text
     - Add matching tests to line items
   Step 4.3: Sum total = materials + testing
  ↓
5. Generate Report
   - Print to console
   - Save to final_proposal.md
  ↓
END
```

**Performance Characteristics:**
- **Rate Limiting**: 4 sec sleep between LLM calls (hardcoded)
- **Quota Handling**: 60 sec sleep on 429 errors, single retry
- **Text Truncation**: 15,000 chars for RFP extraction, 10,000 for history

### Human-in-the-Loop Flow

```
START: python main_hitl.py
  ↓
1. Run Sales + Tech (same as above)
  ↓
2. Pricing Agent (Enhanced)
   Step 2.1: Search previous RFPs (rfp_history.py)
     - Semantic search in /previous_rfps/*.pdf
     - Extract pricing history with LLM
     - Calculate avg margin, win rate
   Step 2.2: Calculate base pricing
     - Same as automated flow
     - But stores base_cost + cost separately
   Step 2.3: INTERRUPT → Show draft to human
     - Display: total cost, recommended margin, line items
     - Display: historical win rate, risk factors
     - Wait for input: "approve" or feedback text
   ↓
   IF feedback provided:
     → LLM applies adjustments (pricing_agent_hitl.py)
     → Loop back to Step 2.3 (re-review)
   ELSE IF approved:
     → Finalize with margin applied
  ↓
3. Generate final report (with revision count)
  ↓
END
```

**HITL Mechanism:**
- Uses LangGraph `interrupt()` to pause execution
- State persisted in `MemorySaver` (in-memory checkpointer)
- Resume with `Command(resume=user_input)`
- Thread ID: "pricing-session-1" (hardcoded)

### Background Jobs / Async Workflows
**NONE.** All execution is synchronous, single-threaded CLI.

### Auth / Roles / Permissions
**NONE.** No authentication layer. Open execution.

---

## Data Layer

### Databases Used
| Type | Technology | Purpose | Connection |
|------|-----------|---------|------------|
| Vector DB | Zilliz Cloud (Milvus) | Product catalog semantic search | ZILLIZ_CLOUD_URI + API_KEY |
| File-based | CSV (Pandas) | Pricing lookup tables | Local filesystem |
| File-based | PDF (pypdf) | Historical RFP archive | `/previous_rfps/` directory |

### Schema / Models

**Vector DB Collection: `oem_products`**
```python
{
  "sku_id": str,           # e.g., "OEM-101"
  "product_name": str,     # e.g., "High Performance Copper Cable 1"
  "specs": JSON string,    # {"voltage": "600V", "temperature_rating": "75C", ...}
  "description": str,      # Descriptive text
  "vector": float[384]     # Embedding from all-MiniLM-L6-v2
}
```

**CSV: `product_pricing.csv`**
```
sku_id,unit_price
OEM-101,150.00
...
```

**CSV: `service_pricing.csv`**
```
test_name,cost
Voltage Withstand Test,500.00
...
```

**State TypedDict: `AgentState`**
```python
{
  "urls": List[str],                      # Input URLs
  "selected_rfp": Optional[Dict],         # Filtered RFP data
  "technical_proposal": Optional[List],   # Matched SKUs with scores
  "final_proposal": Optional[Dict],       # Pricing breakdown
  "error": Optional[str]                  # Error messages
}
```

### Where Business Logic Lives
| Logic Type | Location | Implementation |
|------------|----------|----------------|
| **RFP Filtering** | `agents/sales_agent.py` | Date comparison (90-day window) |
| **Spec Matching** | `agents/tech_agent.py` | LLM-based scoring (0-100%) |
| **Pricing Calculation** | `agents/pricing_agent.py` | CSV lookup + keyword matching |
| **Historical Analysis** | `tools/rfp_history.py` | Semantic search + LLM extraction |

**Anti-Patterns:**
- ⚠️ Business logic mixed with presentation (e.g., `print()` statements in agents)
- ⚠️ No separation of concerns: agents do scraping, LLM calls, AND calculation

---

## Configuration & Environment

### Required Environment Variables

```bash
# OpenAI - NOT USED (legacy from earlier version)
OPENAI_API_KEY=sk-...

# Zilliz Vector Database (REQUIRED)
ZILLIZ_CLOUD_URI=https://in01-...milvus.io:19530
ZILLIZ_CLOUD_API_KEY=db_...

# Groq LLM API (IMPLIED as default, but not in .env template)
# Model: llama-3.1-8b-instant
# API key location: UNCLEAR (not documented)
```

**Security Concerns:**
- ⚠️ `.env` not in `.gitignore` (not confirmed, but no `.gitignore` visible)
- ⚠️ API keys printed in error messages (`print(f"Error: {e}")`)

### Build & Deployment Assumptions
- **Local execution only** (no Dockerfile, no cloud deployment)
- **Manual vector DB setup** via `python tools/mock_data.py`
- **No CI/CD** configuration
- **Python 3.11** required (specified in README)

---

## External Integrations

### Third-Party APIs

| Service | Purpose | Used In | Authentication |
|---------|---------|---------|----------------|
| **Groq** | LLM inference (llama-3.3-70b) | All agents | API key (location unclear) |
| **Zilliz Cloud** | Vector database (Milvus) | Vector search | URI + API_KEY in .env |
| **HuggingFace** | Embeddings (all-MiniLM-L6-v2) | Local model (no API) | None |
| **Google Drive** | RFP document hosting | Web scraper | Public links only |

### SDK Usage
- **LangChain**: Prompt templates, output parsers, LLM wrappers
- **LangGraph**: State machine, conditional edges, checkpointers
- **pymilvus**: MilvusClient for vector operations
- **BeautifulSoup4**: HTML parsing
- **pypdf**: PDF text extraction

**Failure Modes:**
- If Zilliz unavailable → `search_similar_products()` returns `[]`, no technical matches
- If Groq quota exceeded → 60 sec sleep, single retry, then crash
- If CSV missing → Pandas raises `FileNotFoundError`, crashes workflow

---

## Testing & Quality

### Test Frameworks
**NONE.** No test files detected.

Searched for:
- `test_*.py` - Not found
- `*_test.py` - Not found
- `tests/` directory - Not found
- `pytest`, `unittest` in requirements.txt - Not present

### Test Coverage
**0%** (No tests exist)

### Code Quality Tools
**NONE** detected:
- No linters (flake8, pylint, ruff)
- No type checking (mypy)
- No formatters (black, autopep8)

### Known Issues
1. **Bad demo output**: `final_proposal.md` shows 0% spec match for a road repair RFP matched against cable products (demonstrates failure case, not success)
2. **No validation**: No Pydantic validation on CSV data
3. **Silent failures**: Missing SKUs default to $0.00 without warnings

---

## Known Risks & Technical Debt

### Hard-Coded Values

| Location | Hard-Coded Value | Risk |
|----------|------------------|------|
| `sales_agent.py` | 90-day RFP window | Business rule change requires code edit |
| `sales_agent.py` | 15,000 char truncation | Large RFPs may lose data |
| `tech_agent.py` | Top 2 vector search candidates | May miss best matches |
| `pricing_agent.py` | 15% default margin | Incorrect if market changes |
| `main_hitl.py` | Thread ID: "pricing-session-1" | Can't run parallel sessions |
| All agents | 4-second sleep between LLM calls | Slow for large RFPs |

### God Files / God Components

**`orchestrator.py` is a God File:**
- Imports all 5 agent files
- Defines state schema
- Builds graphs
- Generates reports
- Handles conditional logic
- **149 lines** (not huge, but doing too much)

**`tech_agent.py` is doing too much:**
- Requirement parsing
- Vector search
- LLM-based scoring
- Candidate ranking
- All in one 170-line function

### Duplicate Logic

| Logic | Locations | Solution |
|-------|-----------|----------|
| **LLM retry on 429** | `sales_agent.py`, `tech_agent.py` | Extract to decorator/utility |
| **Text truncation** | `sales_agent.py`, `rfp_history.py` | Shared constant |
| **CSV loading** | `pricing_agent.py`, `pricing_agent_hitl.py` | Shared function `load_pricing_data()` (already exists in HITL) |
| **Embeddings setup** | `mock_data.py`, `vector_db.py`, `rfp_history.py` | Singleton pattern |

### Security Concerns

| Issue | Severity | Location |
|-------|----------|----------|
| **No input validation** | High | All URL inputs (XSS/SSRF risk) |
| **API keys in error logs** | Medium | All `print(f"Error: {e}")` statements |
| **No .gitignore for .env** | High | Root directory (if missing) |
| **Arbitrary URL scraping** | Medium | `web_scraper.py` - SSRF risk |
| **No rate limiting** | Low | LLM calls (manual sleeps only) |

### Performance Issues

1. **Sequential LLM calls** - No parallelization (could use `asyncio`)
2. **Inefficient vector search** - Searches top 2, then LLM scores both (could increase to top 5, filter by score)
3. **Text truncation** - Loses data instead of chunking

### Scalability Blockers

1. **No batch processing** - Processes 1 RFP at a time
2. **Stateless execution** - Can't resume failed runs
3. **Single-threaded** - Can't parallelize URL scraping
4. **Manual vector DB seeding** - No incremental updates

---

## How to Run the Project

### Prerequisites

1. **Python 3.11** (specified in README)
2. **Environment file** (`.env` in root):
   ```bash
   OPENAI_API_KEY=sk-...           # Not used, legacy
   ZILLIZ_CLOUD_URI=https://...    # REQUIRED
   ZILLIZ_CLOUD_API_KEY=...        # REQUIRED
   ```
3. **Groq API Key** (location unclear - assume already configured)

### Installation

```bash
# Navigate to project root
cd "c:\Users\user\Desktop\FMCG"

# Install dependencies
pip install -r requirements.txt
```

### Setup Vector Database (One-Time)

```bash
# Seeds 20 synthetic OEM cables into Zilliz
python tools/mock_data.py
```

**Common Failure Points:**
- Missing `.env` file → `ValueError: ZILLIZ_CLOUD_URI must be set`
- Wrong Zilliz credentials → Connection timeout
- Network issues → Retry manually

### Run Automated Workflow

```bash
python main.py
```

**Expected Behavior:**
- Scrapes hardcoded Google Drive URL
- Extracts RFP metadata
- Matches specs (likely 0% if not cable-related)
- Generates `final_proposal.md`

**Common Failures:**
- Invalid URL → Empty scrape, "No opportunities found"
- LLM quota exceeded → 60 sec pause, then retry
- CSV missing → `FileNotFoundError`

### Run Human-in-the-Loop Workflow

```bash
python main_hitl.py
```

**Expected Behavior:**
- Runs sales + tech automatically
- Pauses at pricing review
- Prompts: `"Your feedback (or 'approve' to finalize):"`
- Type `approve` to finalize, or provide instructions like:
  - `"reduce prices by 10%"`
  - `"increase material costs only"`
  - `"apply competitive pricing"`

**Known Issues:**
- URL list is **commented out** in `main_hitl.py` line 28 → Will fail immediately
  - **FIX**: Uncomment URL or add valid RFP URL

---

## Unknowns / Assumptions

### Unclear / Missing Information

1. **Groq API Key Setup**  
   - Not in `.env` template
   - Not in README setup steps
   - Assumption: Developers have it configured globally or in code

2. **`dummy_pricing.csv` and `dummy_services.csv`**  
   - Present in `/data/` but never imported
   - Assumption: Legacy files from earlier iteration

3. **`rfp_parser.py`**  
   - Empty file, never used
   - Assumption: Planned feature, not implemented

4. **Production Deployment**  
   - No Docker, no cloud config, no server
   - Assumption: Intended for local/demo use only

5. **Test Data Quality**  
   - `final_proposal.md` shows 0% spec match (road repair vs. cables)
   - Assumption: Demo URL is placeholder, not validated

6. **Error Handling Philosophy**  
   - Some errors return gracefully (`error` in state)
   - Others crash (CSV missing, Zilliz connection failure)
   - Assumption: Inconsistent error handling strategy

7. **Concurrency Model**  
   - Single-threaded, no async
   - HITL uses thread_id but only one hardcoded value
   - Assumption: Not designed for concurrent users

8. **Historical RFP Format**  
   - Expects PDFs in `/previous_rfps/`
   - No schema enforcement
   - Assumption: Manual upload process

---

## Maintenance Notes for New Developers

### Quick Start Checklist
1. Set up `.env` with Zilliz credentials
2. Run `python tools/mock_data.py` to seed vector DB
3. Test with `python main.py` (expect failures with demo URL)
4. Replace demo URL with actual RFP link
5. Review `final_proposal.md` output

### Code Modification Hot Spots

| To Change... | Edit File... | Key Function/Variable |
|--------------|--------------|----------------------|
| RFP date filter | `agents/sales_agent.py` | `three_months_later = today + timedelta(days=90)` |
| Spec match threshold | `agents/tech_agent.py` | No threshold currently (uses top 3) |
| Default pricing margin | `agents/pricing_agent.py`, `rfp_history.py` | `15.0` (multiple locations) |
| Vector search limit | `tech_agent.py` | `search_similar_products(query, limit=2)` |
| LLM model | All agent files | `ChatGroq(model="llama-3.1-8b-instant")` |

### Adding New Features - Recommended Approach

**To add a new agent:**
1. Create `agents/new_agent.py` with function `new_agent(state) -> state`
2. Import in `orchestrator.py`
3. Add node: `workflow.add_node("new_agent", new_agent)`
4. Add edge: `workflow.add_edge("previous_node", "new_agent")`

**To add new pricing data:**
1. Add CSV to `/data/`
2. Load in `pricing_agent.py` with `pd.read_csv()`
3. Update `load_pricing_data()` in `pricing_agent_hitl.py`

**To improve spec matching:**
1. Increase vector search limit in `tech_agent.py`
2. Add pre-filtering by product category
3. Consider fine-tuned embeddings model

### Performance Optimization Priorities

1. **Remove hardcoded sleeps** → Use proper rate limiting library
2. **Parallelize URL scraping** → `asyncio` or `concurrent.futures`
3. **Batch LLM calls** → Use LangChain's batch methods
4. **Cache embeddings** → Don't re-embed same text
5. **Add connection pooling** → Zilliz client reuse

### Testing Recommendations

1. **Unit Tests** (Priority: High)
   - `test_web_scraper.py`: Mock requests, test Google Drive parsing
   - `test_sales_agent.py`: Test date filtering logic
   - `test_pricing_agent.py`: Test CSV lookup edge cases

2. **Integration Tests** (Priority: Medium)
   - End-to-end with mock LLM responses
   - Vector DB with test collection

3. **Contract Tests** (Priority: Low)
   - Zilliz API schema validation
   - Groq API response format checks

---

## ASCII Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER EXECUTION                          │
│                  python main.py / main_hitl.py                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LANGGRAPH ORCHESTRATOR                       │
│                  (agents/orchestrator.py)                       │
│                                                                 │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │
│  │   Sales     │───▶│    Tech     │───▶│   Pricing   │        │
│  │   Agent     │    │   Agent     │    │   Agent     │        │
│  └─────────────┘    └─────────────┘    └─────────────┘        │
│         │                   │                   │               │
└─────────┼───────────────────┼───────────────────┼───────────────┘
          │                   │                   │
          ▼                   ▼                   ▼
┌─────────────────┐  ┌──────────────┐  ┌──────────────────┐
│  Web Scraper    │  │  Vector DB   │  │  CSV Pricing     │
│  + LLM Extract  │  │  (Zilliz)    │  │  + LLM Mapping   │
├─────────────────┤  ├──────────────┤  ├──────────────────┤
│ • BeautifulSoup │  │ • Milvus     │  │ • Pandas         │
│ • pypdf         │  │ • HF Embed   │  │ • rfp_history.py │
│ • Groq LLM      │  │ • 20 OEM SKUs│  │ • Keyword Match  │
└─────────────────┘  └──────────────┘  └──────────────────┘
          │                   │                   │
          └───────────────────┴───────────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ final_proposal  │
                    │     .md         │
                    └─────────────────┘

EXTERNAL DEPENDENCIES:
┌──────────┐   ┌────────────┐   ┌─────────────┐
│ Groq API │   │ Zilliz     │   │ Google      │
│ (LLM)    │   │ Cloud      │   │ Drive PDFs  │
└──────────┘   └────────────┘   └─────────────┘
```

---

## Summary Statistics

| Metric | Value |
|--------|-------|
| Total Python Files | 12 (excluding `__pycache__`) |
| Lines of Code (est.) | ~2,500 |
| External APIs | 3 (Groq, Zilliz, Google Drive) |
| LLM Calls per RFP | 4-10 (depends on # of items) |
| Hardcoded Config Values | 8+ |
| Test Coverage | 0% |
| Security Issues | 5 identified |
| Empty/Dead Files | 2 (`rfp_parser.py`, `dummy_*.csv`) |

---

**Last Updated:** December 14, 2025  
**Reviewer:** Principal Software Engineer (Cold Takeover Analysis)
