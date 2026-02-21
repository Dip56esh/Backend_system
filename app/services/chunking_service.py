
import re
from dataclasses import dataclass
from app.core.config import settings


@dataclass
class Chunk:
    """One piece of a document."""
    index: int
    text: str
    token_count: int    


def _approx_tokens(text: str) -> int:
    
    return max(1, len(text) // 4)


class ChunkingService:

    @staticmethod
    def chunk(text: str, strategy: str) -> list[Chunk]:
       
        if strategy == "fixed":
            return ChunkingService._fixed_chunks(text)
        elif strategy == "semantic":
            return ChunkingService._semantic_chunks(text)
        else:
            raise ValueError(f"Unknown strategy '{strategy}'. Use 'fixed' or 'semantic'.")

    @staticmethod
    def _fixed_chunks(text: str) -> list[Chunk]:
        
        char_size    = settings.FIXED_CHUNK_SIZE * 4
        char_overlap = settings.FIXED_CHUNK_OVERLAP * 4
        stride       = char_size - char_overlap

        chunks = []
        start  = 0
        index  = 0

        while start < len(text):
            end        = min(start + char_size, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append(Chunk(
                    index       = index,
                    text        = chunk_text,
                    token_count = _approx_tokens(chunk_text),
                ))
                index += 1

            if end == len(text):
                break
            start += stride

        return chunks

    @staticmethod
    def _semantic_chunks(text: str) -> list[Chunk]:
        
        sentences = ChunkingService._split_sentences(text)
        if not sentences:
            return []

        max_tokens     = settings.SEMANTIC_MAX_TOKENS
        chunks         = []
        current_sents  = []
        current_tokens = 0
        index          = 0

        for sentence in sentences:
            sent_tokens = _approx_tokens(sentence)

            if current_tokens + sent_tokens > max_tokens and current_sents:
                chunk_text = " ".join(current_sents).strip()
                chunks.append(Chunk(index, chunk_text, current_tokens))
                index         += 1
                current_sents  = []
                current_tokens = 0

            current_sents.append(sentence)
            current_tokens += sent_tokens

        if current_sents:
            chunk_text = " ".join(current_sents).strip()
            chunks.append(Chunk(index, chunk_text, current_tokens))

        return chunks

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        sentences = []
        paragraphs = re.split(r"\n{2,}", text)
        for para in paragraphs:
            parts = re.split(r"(?<=[.!?])\s+", para.strip())
            sentences.extend(p.strip() for p in parts if p.strip())
        return sentences