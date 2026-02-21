
import json
import re
import ollama
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis_client import redis
from app.models.db_models import BookingRecord

_BOOKING_KEY   = "booking:{session_id}"
_REQUIRED_FIELDS = ["name", "email", "date", "time"]


class BookingService:

    @staticmethod
    async def detect_intent(user_message: str) -> bool:
        
        prompt = (
            f'Does this message show intent to book, schedule, or set up an interview or meeting?\n'
            f'Message: "{user_message}"\n\n'
            f'Reply with ONLY this JSON and nothing else — no explanation:\n'
            f'{{"wants_booking": true}} or {{"wants_booking": false}}'
        )

        response = ollama.chat(
            model=settings.OLLAMA_CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.0, "num_predict": 30},
        )
        raw = response["message"]["content"]

        try:
            data = json.loads(_clean_json(raw))
            return bool(data.get("wants_booking", False))
        except Exception:
            # If the model didn't return valid JSON, fall back to keyword matching
            keywords = ["book", "schedule", "interview", "appointment", "meeting", "slot"]
            return any(kw in user_message.lower() for kw in keywords)

    @staticmethod
    async def extract_fields(messages: list[dict], existing: dict) -> dict:
        
        conversation = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in messages
        )

        prompt = (
            f"Extract interview booking details from this conversation.\n\n"
            f"Conversation:\n{conversation}\n\n"
            f"Return ONLY valid JSON. Use null for any field not found.\n"
            f"For date use YYYY-MM-DD format. For time use HH:MM format.\n"
            f'{{"name": null, "email": null, "date": null, "time": null, "notes": null}}'
        )

        response = ollama.chat(
            model=settings.OLLAMA_CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.0, "num_predict": 150},
        )
        raw = response["message"]["content"]

        try:
            extracted = json.loads(_clean_json(raw))
        except Exception:
            extracted = {}

        merged = dict(existing)
        for field, value in extracted.items():
            if value is not None and str(value).strip().lower() not in ("null", "none", ""):
                merged[field] = value

        return merged

    @staticmethod
    def is_complete(state: dict) -> bool:
        return all(state.get(f) for f in _REQUIRED_FIELDS)

    @staticmethod
    def missing_fields(state: dict) -> list[str]:
        return [f for f in _REQUIRED_FIELDS if not state.get(f)]

    @staticmethod
    def ask_for_missing(state: dict) -> str:
        missing = BookingService.missing_fields(state)
        labels = {
            "name":  "your full name",
            "email": "your email address",
            "date":  "preferred date (e.g. 2025-09-20)",
            "time":  "preferred time (e.g. 14:00)",
        }
        parts = [labels[f] for f in missing if f in labels]
        if len(parts) == 1:
            return f"Could you share {parts[0]}?"
        return "Could you share " + ", ".join(parts[:-1]) + f", and {parts[-1]}?"

    @staticmethod
    async def load_state(session_id: str) -> dict:
        """Loading partial booking state from Redis."""
        key = _BOOKING_KEY.format(session_id=session_id)
        raw = await redis.get(key)
        return json.loads(raw) if raw else {}

    @staticmethod
    async def save_state(session_id: str, state: dict):
        """Saving partial booking state to Redis."""
        key = _BOOKING_KEY.format(session_id=session_id)
        await redis.setex(key, settings.CHAT_TTL, json.dumps(state))

    @staticmethod
    async def clear_state(session_id: str):
        """Removing booking state after booking is confirmed."""
        key = _BOOKING_KEY.format(session_id=session_id)
        await redis.delete(key)

    @staticmethod
    async def save(session_id: str, state: dict, db: AsyncSession) -> BookingRecord:
        booking = BookingRecord(
            session_id = session_id,
            name       = state["name"],
            email      = state["email"],
            date       = state["date"],
            time       = state["time"],
            notes      = state.get("notes"),
        )
        db.add(booking)
        await db.commit()
        await db.refresh(booking)
        return booking


def _clean_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text