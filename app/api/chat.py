
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_db
from app.models.db_models import BookingRecord
from app.models.request_models import ChatRequest
from app.models.response_models import (
    BookingResponse,
    ChatResponse,
    HistoryMessage,
    HistoryResponse,
)
from app.services.rag_service import RAGService
from app.services.booking_service import BookingService

router = APIRouter(prefix="/chat", tags=["Conversational RAG"])


@router.post("/", response_model=ChatResponse)
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    
    session_id   = req.session_id
    user_message = req.message

    # Load existing state from Redis
    history       = await RAGService.get_history(session_id)
    booking_state = await BookingService.load_state(session_id)

    # Decide which flow to use
    in_booking_flow = bool(booking_state) or await BookingService.detect_intent(user_message)

    if in_booking_flow:
        return await _booking_turn(session_id, history, user_message, booking_state, db)
    else:
        return await _rag_turn(session_id, user_message, req.top_k)


async def _rag_turn(session_id: str, user_message: str, top_k: int) -> ChatResponse:
    """Retrieve relevant chunks → build context → local LLM → return answer."""
    answer, sources = await RAGService.answer(session_id, user_message, top_k)
    return ChatResponse(
        session_id      = session_id,
        answer          = answer,
        sources         = sources,
        booking_created = False,
    )


async def _booking_turn(
    session_id: str,
    history: list[dict],
    user_message: str,
    booking_state: dict,
    db: AsyncSession,
) -> ChatResponse:
   
    all_messages  = history + [{"role": "user", "content": user_message}]
    updated_state = await BookingService.extract_fields(all_messages, booking_state)
    await BookingService.save_state(session_id, updated_state)

    if BookingService.is_complete(updated_state):
        booking = await BookingService.save(session_id, updated_state, db)
        await BookingService.clear_state(session_id)

        notes_line = f"\n  Notes : {updated_state['notes']}" if updated_state.get("notes") else ""
        answer = (
            f"  Your interview is booked!\n\n"
            f"  Name  : {updated_state['name']}\n"
            f"  Email : {updated_state['email']}\n"
            f"  Date  : {updated_state['date']}\n"
            f"  Time  : {updated_state['time']}"
            f"{notes_line}"
        )

        await RAGService._save_message(session_id, "user", user_message)
        await RAGService._save_message(session_id, "assistant", answer)

        return ChatResponse(
            session_id      = session_id,
            answer          = answer,
            sources         = [],
            booking_created = True,
        )

    else:
        answer = BookingService.ask_for_missing(updated_state)

        await RAGService._save_message(session_id, "user", user_message)
        await RAGService._save_message(session_id, "assistant", answer)

        return ChatResponse(
            session_id      = session_id,
            answer          = answer,
            sources         = [],
            booking_created = False,
        )


@router.get("/{session_id}/history", response_model=HistoryResponse)
async def get_history(session_id: str):
    messages = await RAGService.get_history(session_id)
    return HistoryResponse(
        session_id     = session_id,
        total_messages = len(messages),
        messages       = [HistoryMessage(**m) for m in messages],
    )


@router.delete("/{session_id}", status_code=204)
async def clear_session(session_id: str):
    await RAGService.clear_history(session_id)
    await BookingService.clear_state(session_id)


@router.get("/{session_id}/bookings", response_model=list[BookingResponse])
async def get_bookings(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BookingRecord)
        .where(BookingRecord.session_id == session_id)
        .order_by(BookingRecord.created_at.desc())
    )
    return [BookingResponse.model_validate(b) for b in result.scalars().all()]