# Tamil Nadu Schemes — Knowledge Graph RAG

A full-stack **Knowledge Graph RAG** application that scrapes government welfare scheme data from the Tamil Nadu Government portal (`tn.gov.in`), extracts structured entities and relationships into **Neo4j**, and answers natural-language questions through a **FastAPI** backend and a **Streamlit** chat interface—with full LLM and chain observability in **LangSmith**.

---

## Tech Stack

- **Data Ingestion:** Python, `requests` (with session reuse & retries), `BeautifulSoup4`
- **Knowledge Graph:** Neo4j Aura (graph database) + `langchain-neo4j` + `LLMGraphTransformer`
- **LLM & Orchestration:** OpenAI (`gpt-4o-mini`), LangChain (`GraphCypherQAChain`)
- **Observability:** LangSmith tracing
- **Backend API:** FastAPI, Uvicorn, Pydantic Settings
- **Frontend UI:** Streamlit (custom light-theme ChatGPT-style interface)
- **Containerization:** Docker & Docker Compose

---

## Project Structure

```text
tn-schemes-graphrag/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py              # Pydantic settings (.env loader)
│   │   ├── scraper.py             # Scrapes & cleans tn.gov.in scheme pages
│   │   ├── graph_builder.py       # Extracts entities/relationships -> Neo4j
│   │   ├── rag_engine.py          # GraphCypherQAChain query engine
│   │   └── main.py                # FastAPI server (/health, /ask)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env                       # Secrets (gitignored)
├── frontend/
│   ├── .streamlit/
│   │   └── config.toml            # Forced light theme configuration
│   ├── app.py                     # Streamlit chat UI
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml             # Runs backend + frontend together
├── .gitignore
└── README.md
```

---

## Knowledge Graph Schema

Extracted from `https://www.tn.gov.in/scheme_list.php?dep_id=Mg==` (Agriculture - Farmers Welfare Department):

- **Nodes:** `Scheme`, `Department`, `Beneficiary`, `District`, `BenefitType` (`Benefittype`), `Sponsor`, `Officer`, `Crop`, `Document`
- **Relationships:**
  - `(:Scheme)-[:BELONGS_TO_DEPARTMENT]->(:Department)`
  - `(:Scheme)-[:TARGETS_BENEFICIARY]->(:Beneficiary)`
  - `(:Scheme)-[:AVAILABLE_IN_DISTRICT]->(:District)`
  - `(:Scheme)-[:PROVIDES_BENEFIT]->(:Benefittype)`
  - `(:Scheme)-[:SPONSORED_BY]->(:Sponsor)`
  - `(:Scheme)-[:APPLY_THROUGH]->(:Officer)`
  - `(:Scheme)-[:APPLICABLE_FOR_CROP]->(:Crop)`
  - `(:Document)-[:MENTIONS]->(*)`

---

## Environment Setup

Create `backend/.env` with your credentials:

```env
NEO4J_URI=neo4j+s://your-instance-id.databases.neo4j.io
NEO4J_USERNAME=your-username
NEO4J_PASSWORD=your-password
NEO4J_DATABASE=your-database-name

LLM_API_KEY=your-openai-api-key

# LangSmith Tracing
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-langsmith-api-key
LANGSMITH_PROJECT=tn-schemes-graphrag
LANGSMITH_ENDPOINT=[https://api.smith.langchain.com](https://api.smith.langchain.com)
```

*(Note: For EU-region LangSmith accounts, use `https://eu.api.smith.langchain.com`.)*

---

## Running Locally (Without Docker)

### 1. Create & activate a virtual environment
```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

### 2. Scrape scheme details
```cmd
python backend/app/scraper.py
```
Outputs cleaned scheme records to `backend/schemes_detailed.json`.

### 3. Build the Neo4j Knowledge Graph
```cmd
cd backend
python -m app.graph_builder
```

### 4. Start the FastAPI backend
```cmd
cd backend
uvicorn app.main:app --reload --port 8000
```
- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 5. Start the Streamlit frontend (in a second terminal)
```cmd
.venv\Scripts\activate
streamlit run frontend\app.py
```
- UI: `http://localhost:8501`

---

## Running with Docker Compose

Make sure **Docker Desktop** is running and ports `8000` and `8501` are free.

```cmd
docker compose up --build
```

- **Backend API:** `http://localhost:8000/health`
- **Frontend UI:** `http://localhost:8501`
- Inside Docker, the frontend communicates with the backend via the internal service hostname `http://backend:8000` (configured via `BACKEND_URL` in `docker-compose.yml`).

Stop containers:
```cmd
docker compose down
```

---

## API Reference

### `GET /health`
Returns server status.
```json
{ "status": "ok" }
```

### `POST /ask`
Translates a natural-language question into Cypher, queries Neo4j, and returns a grounded answer along with the generated Cypher and graph context.

**Request:**
```json
{
  "question": "Which schemes are available in Coimbatore?"
}
```

**Response:**
```json
{
  "question": "Which schemes are available in Coimbatore?",
  "answer": "- Training To Farmers",
  "cypher_query": "MATCH (s:Scheme)-[:AVAILABLE_IN_DISTRICT]->(d:District)\nWHERE toLower(d.id) CONTAINS toLower(\"coimbatore\")\nRETURN DISTINCT s.id AS scheme",
  "context": [
    { "scheme": "Training To Farmers" }
  ]
}
```

---

## Inspecting the Graph in Neo4j Aura

Open the **Query** tool in your Neo4j Aura Console and run:

```cypher
-- Visualize schema
CALL db.schema.visualization()

-- Sample connected nodes
MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 50

-- Inspect a specific scheme
MATCH (s:Scheme)-[r]-(connected)
WHERE toLower(s.id) CONTAINS "training to farmers"
RETURN s, r, connected
```