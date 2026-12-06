# Sales Forecasting Assistant (Project 7)

**Course:** Introduction to Data Science — Capital University (Faculty of Computers & Artificial Intelligence)  
**Architecture:** Explicit **LangGraph** Agent (`StateGraph`) + **Google Gemini** + **Scikit-Learn Regression** + **ChromaDB RAG** + **Neo4j Knowledge Graph**

---

## 1. Project Overview

The **Sales Forecasting Assistant** is an Agentic AI decision-support application for a 5-store Egyptian retail chain. Instead of running a fixed pipeline, a **LangGraph `StateGraph`** dynamically routes user questions across three independent tools (up to a strict **5-iteration maximum**), asks clarifying questions when inputs are missing, handles invalid IDs gracefully without crashing, and generates answers grounded strictly in tool outputs.

### Shared Retail World
All three tools share 100% matching IDs, names, prices, categories, suppliers, and promotion codes:
- **Stores (5):** `S01` (Cairo Downtown), `S02` (Maadi), `S03` (Nasr City), `S04` (Alexandria), `S05` (Giza)
- **Categories & Suppliers (3):**
  - `Electronics` supplied by `TechSource EG` (`P01` Wireless Earbuds, `P02` Smart Watch, `P03` Bluetooth Speaker)
  - `Home Appliances` supplied by `Nile Appliances` (`P04` Air Fryer, `P05` Electric Kettle, `P06` Coffee Maker)
  - `Beverages` supplied by `Delta Drinks` (`P07` Orange Juice Pack, `P08` Sparkling Water Case)
- **Promotions (4):** `PROMO10` (10% off), `PROMO20` (20% off), `BUNDLE15` (15% bundle), `CLEARANCE30` (30% clearance — requires Regional Manager sign-off)

---

## 2. Architecture Diagram (Matches PDF Target Architecture)

```mermaid
flowchart TD
    UQ["User Question"] --> DEC["Decision LLM (decision_node: Reason and Select Next Tool)"]
    DEC --> COND{"Tool needed? (route_after_decision)"}

    COND -- "No / Done (or Ask Missing Info)" --> GEN["Generation LLM (generation_node: Final Grounded Response)"]
    COND -- "Max 5 iterations reached" --> GEN

    COND -- "Yes (iteration_count <= 5)" --> TN["Tool Execution (tool_node)"]

    TN --> RAG["ChromaDB (search_sales_docs_tool)"]
    TN --> GRAPH["Neo4j (query_retail_graph_tool)"]
    TN --> ML["ML Model (predict_sales_tool)"]

    RAG --> OBS["Observe / Retry (Append ToolMessage, Max 5 Calls)"]
    GRAPH --> OBS
    ML --> OBS

    OBS --> DEC
    GEN --> FINAL["Grounded Answer + Execution Log"]
```

---

## 3. Project Folder Structure

```text
Project/
├── .env.example                 # Template for GOOGLE_API_KEY and Neo4j credentials
├── requirements.txt             # Minimal Python dependencies
├── main.py                      # Interactive multi-turn CLI chat + logs/session_log.json
├── app.py                       # Clean Streamlit GUI chat window + execution trace viewer
├── test_tools.py                # Phase 1 standalone verification (valid + invalid inputs)
├── run_demo_tests.py            # Phase 2 automated rubric tests -> logs/test_logs.md
├── README.md                    # Setup, usage, and architecture documentation
├── TEAM_STUDY_GUIDE.md          # 7-part oral exam study breakdown + Q&A
├── agent/
│   └── graph.py                 # Explicit LangGraph StateGraph (decision, tool, generation nodes)
├── data/
│   ├── generate_data.py         # Generates synthetic CSV + 5 policy Markdown docs
│   └── sales_history.csv        # 300 historical retail rows
├── docs/
│   ├── discount_approval_rules.md
│   ├── inventory_restock_guidelines.md
│   ├── promotion_policy.md
│   ├── seasonal_planning_guide.md
│   └── store_targets_2026.md
├── tools/
│   ├── train_ml.py              # Trains OneHotEncoder + RandomForestRegressor -> joblib
│   ├── ml_tool.py               # predict_sales() with input validation + JSON output
│   ├── build_rag.py             # Sliding-window chunker -> persistent ChromaDB index
│   ├── rag_tool.py              # search_sales_docs() semantic retrieval -> JSON output
│   ├── neo4j_setup.cypher       # Cypher script creating Store/Product/Category/Supplier/Promo graph
│   ├── seed_neo4j.py            # Executes neo4j_setup.cypher via official Neo4j driver
│   └── graph_tool.py            # query_retail_graph() safe parameterized read-only Cypher
├── artifacts/
│   ├── sales_model.joblib       # Saved Scikit-Learn regression pipeline
│   └── chroma_db/               # Persistent local ChromaDB vector store
└── logs/
    ├── session_log.json         # Saved interactive CLI conversation logs
    └── test_logs.md             # Formatted Phase 2 test suite logs
```

---

## 4. How the Three Tools Work

1. **Machine Learning Regression Tool (`tools/train_ml.py` & `tools/ml_tool.py`)**
   - Uses a Scikit-Learn `Pipeline` combining `ColumnTransformer(OneHotEncoder)` on categorical features (`store_id`, `product_id`, `category`) with `RandomForestRegressor` on numeric features (`month`, `price`, `promo_active`, `discount_pct`, `holiday`) to predict `sales_revenue` (EGP).
   - `units_sold` is intentionally excluded from training features to prevent target leakage at forecast time.
   - Validates all inputs before inference and returns structured JSON.

2. **Vector Database RAG Tool (`tools/build_rag.py` & `tools/rag_tool.py`)**
   - Splits the 5 retail Markdown documents in `docs/` into overlapping 400-character chunks (50-character overlap) and stores them in `artifacts/chroma_db` using ChromaDB's built-in default embedding model.
   - Retrieves top-$k$ matching chunks with `source_file` metadata and similarity distance.

3. **Graph Database Tool (`tools/neo4j_setup.cypher`, `tools/seed_neo4j.py`, `tools/graph_tool.py`)**
   - Stores `Store`, `Product`, `Category`, `Supplier`, and `Promotion` nodes connected by `SELLS`, `BELONGS_TO`, `SUPPLIED_BY`, `ELIGIBLE_FOR`, and `RUNS_PROMO`.
   - Uses four fixed, read-only parameterized Cypher queries (`$entity_id`) so the LLM never writes raw Cypher.

---

## 5. Installation & Execution Instructions

### Step 1: Create Virtual Environment & Install Dependencies
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env` and fill in your Google AI Studio API key and Neo4j credentials:
```powershell
Copy-Item .env.example .env
```

### Step 3: Build Phase 1 Data & Saved Artifacts
```powershell
python data/generate_data.py
python tools/train_ml.py
python tools/build_rag.py
python tools/seed_neo4j.py
```

### Step 4: Verify Phase 1 Tools Independently
```powershell
python test_tools.py
```

### Step 5: Run Phase 2 Automated Demo Tests (Generates `logs/test_logs.md`)
```powershell
python run_demo_tests.py
```

### Step 6: Launch Assistant (GUI or CLI)
**Option A — Easy-on-the-eye Web GUI (Recommended for Demo):**
```powershell
python -m streamlit run app.py
```

**Option B — Terminal CLI Chat:**
```powershell
python main.py
```
