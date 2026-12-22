import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_neo4j import Neo4jGraph
from langchain_openai import ChatOpenAI

from app.config import settings

# Constrained schema so the Knowledge Graph stays clean and queryable
ALLOWED_NODES = [
    "Scheme",
    "Department",
    "Beneficiary",
    "District",
    "BenefitType",
    "Sponsor",
    "Officer",
    "Crop",
]

ALLOWED_RELATIONSHIPS = [
    "BELONGS_TO_DEPARTMENT",
    "TARGETS_BENEFICIARY",
    "AVAILABLE_IN_DISTRICT",
    "PROVIDES_BENEFIT",
    "SPONSORED_BY",
    "APPLY_THROUGH",
    "APPLICABLE_FOR_CROP",
]


def load_schemes(json_path: Path) -> list[dict]:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Skip any empty scrapes
    return [item for item in data if item.get("content", "").strip()]


def build_graph(max_docs: int | None = 5, clear_existing: bool = False) -> None:
    data_path = Path(__file__).resolve().parent.parent / "schemes_detailed.json"
    schemes = load_schemes(data_path)

    if max_docs:
        schemes = schemes[:max_docs]

    print(f"Loaded {len(schemes)} schemes with content from {data_path}")

    # 1. Connect to Neo4j
    graph = Neo4jGraph(
        url=settings.NEO4J_URI,
        username=settings.NEO4J_USERNAME,
        password=settings.NEO4J_PASSWORD,
        database=settings.NEO4J_DATABASE,
    )

    if clear_existing:
        print("Clearing existing nodes and relationships in Neo4j...")
        graph.query("MATCH (n) DETACH DELETE n")

    # 2. Initialize LLM + Graph Transformer
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.LLM_API_KEY,
    )

    transformer = LLMGraphTransformer(
        llm=llm,
        allowed_nodes=ALLOWED_NODES,
        allowed_relationships=ALLOWED_RELATIONSHIPS,
    )

    # 3. Convert scraped JSON into LangChain Documents
    documents = [
        Document(
            page_content=f"Scheme Title: {item['title']}\nURL: {item['detail_url']}\nDetails:\n{item['content']}",
            metadata={"title": item["title"], "source": item["detail_url"]},
        )
        for item in schemes
    ]

    # 4. Extract entities & relationships (traced automatically in LangSmith)
    print("Extracting Knowledge Graph entities & relationships with LLM...")
    graph_documents = transformer.convert_to_graph_documents(documents)

    total_nodes = sum(len(doc.nodes) for doc in graph_documents)
    total_rels = sum(len(doc.relationships) for doc in graph_documents)
    print(f"Extracted {total_nodes} nodes and {total_rels} relationships.")

    # 5. Store in Neo4j
    print("Writing graph documents to Neo4j...")
    graph.add_graph_documents(
        graph_documents,
        baseEntityLabel=True,
        include_source=True,
    )

    # Refresh schema cache so Neo4jGraph knows about the new labels/relationships
    graph.refresh_schema()
    print("\nDone! Updated Neo4j schema:")
    print(graph.schema)


if __name__ == "__main__":
    # Start with max_docs=5 to verify the Neo4j graph and LangSmith traces before doing all 53
    build_graph(max_docs=None, clear_existing=True)