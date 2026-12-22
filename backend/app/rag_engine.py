from langchain_core.prompts import PromptTemplate
from langchain_neo4j import GraphCypherQAChain, Neo4jGraph
from langchain_openai import ChatOpenAI

from app.config import settings

CYPHER_GENERATION_TEMPLATE = """Task: Generate a Cypher statement to query a Neo4j graph database of Tamil Nadu government schemes.
Instructions:
- Use ONLY the provided relationship types and properties in the schema.
- NEVER use exact property matching like `{{id: "..."}}`. ALWAYS use case-insensitive matching with `toLower(node.id) CONTAINS toLower("...")`.
- Always treat scheme names (like "Training to Farmers") as `(:Scheme)` nodes, NOT `:Benefittype` or `:Document`.
- Always return scalar properties (e.g., `s.id AS scheme`, `o.id AS officer`), NOT bare node objects like `RETURN s`.
- When returning scheme details, you can traverse `(:Document)-[:MENTIONS]->(:Scheme)` to return `d.text` or `d.source` if extra detail is needed.

Examples:
# Question: Which schemes are available in Coimbatore?
MATCH (s:Scheme)-[:AVAILABLE_IN_DISTRICT]->(d:District)
WHERE toLower(d.id) CONTAINS toLower("coimbatore")
RETURN DISTINCT s.id AS scheme

# Question: Who should a farmer apply through for Training to Farmers?
MATCH (s:Scheme)-[:APPLY_THROUGH]->(o:Officer)
WHERE toLower(s.id) CONTAINS toLower("training to farmers")
RETURN DISTINCT s.id AS scheme, o.id AS officer

Schema:
{schema}

Note: Do not include any explanations or apologies in your responses.
Do not include any text except the generated Cypher statement.

The question is:
{question}"""

CYPHER_PROMPT = PromptTemplate(
    input_variables=["schema", "question"],
    template=CYPHER_GENERATION_TEMPLATE,
)

QA_TEMPLATE = """You are an assistant answering questions about Tamil Nadu government schemes.
Use ONLY the provided Context retrieved from the Neo4j Knowledge Graph to answer the Question.
Be direct and list every relevant item present in the Context.
Only say you don't have the information if the Context is completely empty (`[]`).

Context:
{context}

Question: {question}
Answer:"""

QA_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template=QA_TEMPLATE,
)


def get_qa_chain() -> GraphCypherQAChain:
    graph = Neo4jGraph(
        url=settings.NEO4J_URI,
        username=settings.NEO4J_USERNAME,
        password=settings.NEO4J_PASSWORD,
        database=settings.NEO4J_DATABASE,
    )

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.LLM_API_KEY,
    )

    chain = GraphCypherQAChain.from_llm(
        llm=llm,
        graph=graph,
        cypher_prompt=CYPHER_PROMPT,
        qa_prompt=QA_PROMPT,
        verbose=True,
        allow_dangerous_requests=True,
        return_intermediate_steps=True,
    )
    return chain


# Create a single reusable instance for FastAPI later
_qa_chain = None


def ask_graph(question: str) -> dict:
    """Query the Neo4j Knowledge Graph and return the answer + generated Cypher."""
    global _qa_chain
    if _qa_chain is None:
        _qa_chain = get_qa_chain()

    result = _qa_chain.invoke({"query": question})

    cypher_query = ""
    context = []
    if result.get("intermediate_steps"):
        steps = result["intermediate_steps"]
        if len(steps) > 0:
            cypher_query = steps[0].get("query", "")
        if len(steps) > 1:
            context = steps[1].get("context", [])

    return {
        "question": question,
        "answer": result.get("result", ""),
        "cypher_query": cypher_query,
        "context": context,
    }


if __name__ == "__main__":
    test_questions = [
        "Which schemes are available in Coimbatore?",
        "Who should a farmer apply through for Training to Farmers?",
        "Which department manages these schemes?",
    ]

    for q in test_questions:
        print("\n" + "=" * 60)
        res = ask_graph(q)
        print(f"Question: {res['question']}")
        print(f"Generated Cypher: {res['cypher_query']}")
        print(f"Answer: {res['answer']}")