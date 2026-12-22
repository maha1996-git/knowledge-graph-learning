from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    NEO4J_URI: str
    NEO4J_USERNAME: str
    NEO4J_PASSWORD: str
    LLM_API_KEY: str
    NEO4J_DATABASE: str = "neo4j"

    # LangSmith
    LANGSMITH_TRACING: bool = True
    LANGSMITH_API_KEY: str
    LANGSMITH_PROJECT: str = "tn-schemes-graphrag"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()