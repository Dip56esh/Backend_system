
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Text, DateTime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class DocumentRecord(Base):
    __tablename__ = "documents"

    id             = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename       = Column(String, nullable=False)
    file_type      = Column(String, nullable=False)       # "pdf" or "txt"
    chunk_strategy = Column(String, nullable=False)        # "fixed" or "semantic"
    total_chunks   = Column(Integer, default=0)
    status         = Column(String, default="processing")  # processing / ready / failed
    created_at     = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class BookingRecord(Base):
    __tablename__ = "bookings"

    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, nullable=False)
    name       = Column(String, nullable=False)
    email      = Column(String, nullable=False)
    date       = Column(String, nullable=False)   # e.g. "2025-09-20"
    time       = Column(String, nullable=False)   # e.g. "14:00"
    notes      = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))