# src/cartographe/config.py
# Configuration Pydantic Settings — source: .env

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Neo4j
    neo4j_uri: str = Field(default="bolt://localhost:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="password", alias="NEO4J_PASSWORD")

    # LLM Provider ("auto" = MLX Apple Silicon en priorité si actif, sinon Ollama qwen2.5:3b)
    llm_provider: str = Field(default="auto", alias="LLM_PROVIDER")
    mlx_url: str = Field(default="http://127.0.0.1:8088", alias="MLX_URL")
    mlx_model: str = Field(default="mlx-community/Qwen3.5-4B-MLX-4bit", alias="MLX_MODEL")
    # VLM local (analyse visuelle en RAM des schémas d'architecture via mlx-vlm ou endpoint local)
    vlm_enabled: bool = Field(default=True, alias="VLM_ENABLED")
    vlm_model: str = Field(default="mlx-community/Qwen3.5-4B-MLX-4bit", alias="VLM_MODEL")
    vlm_url: str | None = Field(default=None, alias="VLM_URL")
    ollama_url: str = Field(default="http://localhost:11434", alias="OLLAMA_URL")
    ollama_model: str = Field(default="qwen2.5:3b", alias="OLLAMA_MODEL")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")

    # Embeddings
    embed_provider: str = Field(default="ollama", alias="EMBED_PROVIDER")
    embed_model: str = Field(default="bge-m3", alias="EMBED_MODEL")

    # API
    max_input_chars: int = Field(default=8000, alias="MAX_INPUT_CHARS")
    api_key: str | None = Field(default=None, alias="API_KEY")
    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, alias="PORT")

    # Paths
    data_raw_path: Path = Field(
        default_factory=lambda: Path("/app/data/raw") if Path("/app/data/raw").exists() else Path(__file__).resolve().parents[2] / "data" / "raw",
        alias="DATA_RAW_PATH",
    )
    ontology_path: Path = Field(
        default_factory=lambda: Path("/app/ontology") if Path("/app/ontology").exists() else Path(__file__).resolve().parents[2] / "ontology",
        alias="ONTOLOGY_PATH",
    )
    web_path: Path = Field(
        default_factory=lambda: Path("/app/web") if Path("/app/web").exists() else Path(__file__).resolve().parents[2] / "web",
        alias="WEB_PATH",
    )

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_file: str | None = Field(default=None, alias="LOG_FILE")

    # Verification
    verify_strict: bool = Field(default=True, alias="VERIFY_STRICT")

    @property
    def is_ollama(self) -> bool:
        return self.llm_provider.lower() in ("ollama", "auto")

    @property
    def is_mlx(self) -> bool:
        return self.llm_provider.lower() in ("mlx", "auto")

    @property
    def is_openai(self) -> bool:
        return self.llm_provider.lower() == "openai"

    @property
    def has_llm(self) -> bool:
        return self.llm_provider.lower() in ("auto", "mlx", "ollama", "openai")

    @property
    def has_embeddings(self) -> bool:
        return self.embed_provider.lower() in ("ollama", "sentence-transformers")


settings = Settings()