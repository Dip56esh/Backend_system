

import uuid
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from app.core.config import settings

_client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)


class VectorService:

    @staticmethod
    async def setup():
        
        exists = await _client.collection_exists(settings.COLLECTION_NAME)
        if not exists:
            await _client.create_collection(
                collection_name=settings.COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=settings.EMBEDDING_DIM,
                    distance=Distance.COSINE,
                ),
            )
            print(f" Created Qdrant collection: '{settings.COLLECTION_NAME}'")

    @staticmethod
    async def save(vectors: list[list[float]], payloads: list[dict]) -> list[str]:
        
        ids = [str(uuid.uuid4()) for _ in vectors]
        points = [
            PointStruct(id=vid, vector=vec, payload=payload)
            for vid, vec, payload in zip(ids, vectors, payloads)
        ]
        await _client.upsert(collection_name=settings.COLLECTION_NAME, points=points)
        return ids

    @staticmethod
    async def search(query_vector: list[float], top_k: int = 5) -> list[dict]:
       
        results = await _client.search(
            collection_name=settings.COLLECTION_NAME,
            query_vector=query_vector,
            limit=top_k,
            with_payload=True,
        )
        return [{"score": r.score, "payload": r.payload} for r in results]

    @staticmethod
    async def delete_by_document(document_id: str):
        await _client.delete(
            collection_name=settings.COLLECTION_NAME,
            points_selector=Filter(
                must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]
            ),
        )