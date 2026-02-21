
import json
import ollama
from app.core.config import settings
from app.core.redis_client import redis
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService
from app.models.response_models import SourceChunk

_HISTORY_KEY = "chat:{session_id}"


class RAGService:

    @staticmethod
    async def answer(
        session_id: str,
        question: str,
        top_k: int = 5,
    ) -> tuple[str, list[SourceChunk]]:
       

        query_vector = await EmbeddingService.embed_one(question)

        search_results = await VectorService.search(query_vector, top_k=top_k)

        context_parts = []
        sources = []

        for result in search_results:
            p = result["payload"]
            context_parts.append(
                f"[File: {p.get('filename', '?')} | Chunk #{p.get('chunk_index', '?')}]\n"
                f"{p.get('text', '')}"
            )
            sources.append(SourceChunk(
                filename    = p.get("filename", "unknown"),
                chunk_index = p.get("chunk_index", -1),
                score       = round(result["score"], 3),
                preview     = p.get("text", "")[:150] + "...",
            ))

        context = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant documents found."

        history = await RAGService.get_history(session_id)

        system_prompt = (
            "You are a helpful assistant. Answer the user's question using ONLY "
            "the context provided below. If the context doesn't contain the answer, "
            "say 'I don't have enough information in the provided documents.'\n\n"
            f"Context:\n{context}"
        )

        messages = (
            [{"role": "system", "content": system_prompt}]
            + history
            + [{"role": "user", "content": question}]
        )

        response = ollama.chat(
            model=settings.OLLAMA_CHAT_MODEL,
            messages=messages,
            options={
                "temperature": 0.2,    # low = factual answers
                "num_predict": 512,    # max tokens in response
            },
        )
        answer_text = response["message"]["content"]

        await RAGService._save_message(session_id, "user", question)
        await RAGService._save_message(session_id, "assistant", answer_text)

        return answer_text, sources


    @staticmethod
    async def get_history(session_id: str) -> list[dict]:
        key = _HISTORY_KEY.format(session_id=session_id)
        raw = await redis.get(key)
        return json.loads(raw) if raw else []

    @staticmethod
    async def _save_message(session_id: str, role: str, content: str):
        key     = _HISTORY_KEY.format(session_id=session_id)
        history = await RAGService.get_history(session_id)
        history.append({"role": role, "content": content})
        await redis.setex(key, settings.CHAT_TTL, json.dumps(history))

    @staticmethod
    async def clear_history(session_id: str):
        key = _HISTORY_KEY.format(session_id=session_id)
        await redis.delete(key)