
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class IngestionResponse(BaseModel):
    document_id: str
    filename: str
    strategy: str
    total_chunks: int
    status: str
    message: str


class DocumentListItem(BaseModel):
    id: str
    filename: str
    strategy: str
    total_chunks: int
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class DocumentDetailResponse(DocumentListItem):
    file_type: str



class SourceChunk(BaseModel):
    filename: str
    chunk_index: int
    score: float
    preview: str        


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[SourceChunk]
    booking_created: bool


class HistoryMessage(BaseModel):
    role: str          
    content: str


class HistoryResponse(BaseModel):
    session_id: str
    total_messages: int
    messages: list[HistoryMessage]



class BookingResponse(BaseModel):
    id: str
    session_id: str
    name: str
    email: str
    date: str
    time: str
    notes: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}



class HealthResponse(BaseModel):
    status: str
    message: str
    models: dict       