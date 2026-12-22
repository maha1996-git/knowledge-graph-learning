from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.rag_engine import ask_graph

app = FastAPI(
    title="TN Schemes Knowledge Graph RAG API",
    description="Query Tamil Nadu government schemes stored in Neo4j using LangChain GraphCypherQAChain.",
    version="1.0.0",
)

# Allow Streamlit frontend (local or Docker) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, examples=["Which schemes are available in Coimbatore?"])


class QueryResponse(BaseModel):
    question: str
    answer: str
    cypher_query: str
    context: list[dict]


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/ask", response_model=QueryResponse)
def ask_question(payload: QueryRequest):
    try:
        result = ask_graph(payload.question)
        return QueryResponse(
            question=result["question"],
            answer=result["answer"],
            cypher_query=result["cypher_query"],
            context=result["context"],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))