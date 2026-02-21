
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:

    OLLAMA_BASE_URL: str  = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_CHAT_MODEL: str  = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2")
    OLLAMA_EMBED_MODEL: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    
    EMBEDDING_DIM: int = 768

    QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", 6333))
    COLLECTION_NAME: str = "rag_documents"

    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))
    CHAT_TTL: int = 3600          # chat history expires after 1 hour

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./rag.db")

    FIXED_CHUNK_SIZE: int    = 300   # tokens per fixed chunk
    FIXED_CHUNK_OVERLAP: int = 50    # token overlap between chunks
    SEMANTIC_MAX_TOKENS: int = 500   # max tokens per semantic chunk


settings = Settings()