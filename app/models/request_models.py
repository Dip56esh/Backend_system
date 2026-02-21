
from pydantic import BaseModel, Field
from typing import Literal


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=100,
                            description="Unique conversation identifier, e.g. 'user-42'")
    message: str    = Field(..., min_length=1, max_length=4000,
                            description="The user's message")
    top_k: int      = Field(default=5, ge=1, le=20,
                            description="How many document chunks to retrieve")


class ChunkStrategyRequest(BaseModel):
    strategy: Literal["fixed", "semantic"] = "fixed"