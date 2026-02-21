
import ollama
from app.core.config import settings


class EmbeddingService:

    @staticmethod
    async def embed_many(texts: list[str]) -> list[list[float]]:
       
        if not texts:
            return []

        vectors = []
        for text in texts:
            response = ollama.embeddings(
                model=settings.OLLAMA_EMBED_MODEL,
                prompt=text,
            )
            vectors.append(response["embedding"])

        return vectors

    @staticmethod
    async def embed_one(text: str) -> list[float]:
        
        vectors = await EmbeddingService.embed_many([text])
        return vectors[0]


