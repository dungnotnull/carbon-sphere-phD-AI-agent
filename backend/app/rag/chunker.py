# backend/app/rag/chunker.py
from typing import List
import hashlib
import re

class DocumentChunker:
    """Split documents into chunks for embedding and retrieval."""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        min_chunk_size: int = 100
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks.

        Args:
            text: Input document text

        Returns:
            List of text chunks
        """
        # Clean text
        text = self._clean_text(text)

        if len(text) < self.min_chunk_size:
            return [text] if text else []

        chunks = []
        start = 0
        text_len = len(text)

        while start < text_len:
            # Calculate end position
            end = start + self.chunk_size

            # If not at the end, try to break at a sentence boundary
            if end < text_len:
                # Look for sentence ending within overlap region
                search_start = max(start, end - self.chunk_overlap)
                sentence_end = self._find_sentence_end(text, search_start, end)

                if sentence_end is not None:
                    end = sentence_end
                else:
                    # No sentence boundary found, break at word boundary
                    word_end = self._find_word_end(text, end)
                    if word_end is not None:
                        end = word_end

            chunk = text[start:end].strip()
            if len(chunk) >= self.min_chunk_size:
                chunks.append(chunk)

            # Move start position with overlap
            start = end - self.chunk_overlap

        return chunks

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove page numbers, headers, footers (common patterns)
        text = re.sub(r'Page \d+ of \d+', '', text)
        text = re.sub(r'\d+/\d+/\d+', '', text)  # Dates
        return text.strip()

    def _find_sentence_end(self, text: str, start: int, end: int) -> int | None:
        """Find the nearest sentence ending between start and end."""
        # Look for sentence-ending punctuation followed by space or end
        for i in range(end - 1, start - 1, -1):
            if text[i] in '.!?' and (i + 1 >= len(text) or text[i + 1] in ' \n'):
                return i + 1
        return None

    def _find_word_end(self, text: str, pos: int) -> int | None:
        """Find the nearest word boundary after pos."""
        # Move forward to find space or end
        for i in range(pos, min(pos + 50, len(text))):
            if text[i] == ' ':
                return i
        return None if pos >= len(text) else len(text)

    @staticmethod
    def compute_hash(text: str) -> str:
        """Compute SHA-256 hash of text for deduplication."""
        return hashlib.sha256(text.encode()).hexdigest()
