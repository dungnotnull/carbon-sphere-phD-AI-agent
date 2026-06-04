# backend/app/knowledge/processing/chunker.py
"""Knowledge document chunking optimized for research papers."""
from typing import List, Dict
import hashlib
from app.core.logging import logger

class KnowledgeChunker:
    """Chunk documents for Knowledge Brain embedding and storage."""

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
        """Split text into overlapping chunks optimized for research papers.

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

            # Try to break at section boundary for research papers
            if end < text_len:
                section_end = self._find_section_boundary(text, start, end)
                if section_end is not None:
                    end = section_end
                else:
                    # Fall back to sentence boundary
                    sent_end = self._find_sentence_end(text, start, end)
                    if sent_end is not None:
                        end = sent_end

            chunk = text[start:end].strip()
            if len(chunk) >= self.min_chunk_size:
                chunks.append(chunk)

            # Move start position with overlap
            start = end - self.chunk_overlap

        return chunks

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = ' '.join(text.split())

        # Remove common artifacts
        text = text.replace('Page ', '')
        text = text.replace('Figure ', 'Fig. ')

        return text.strip()

    def _find_section_boundary(self, text: str, start: int, end: int) -> int:
        """Find section boundary (1.1, 2.3, etc.) in research papers."""
        search_text = text[start:end]

        # Look for section numbers like "1.", "2.1", etc.
        import re
        matches = list(re.finditer(r'\n\d+\.\d+\s', search_text))
        if matches:
            return start + matches[0].end()

        # Look for headings (Abstract, Introduction, etc.)
        headings = ['Abstract', 'Introduction', 'Methodology', 'Results', 'Discussion', 'Conclusion', 'References']
        for heading in headings:
            idx = search_text.find(f'\n{heading}\n')
            if idx != -1:
                return start + idx

        return None

    def _find_sentence_end(self, text: str, start: int, end: int) -> int:
        """Find nearest sentence ending."""
        search_text = text[start:end]

        for i in range(len(search_text) - 1, -1, -1):
            if search_text[i] in '.!?' and i + 1 < len(search_text):
                if search_text[i + 1] in ' \n':
                    return start + i + 1

        return end

    @staticmethod
    def compute_hash(text: str) -> str:
        """Compute SHA-256 hash for deduplication."""
        return hashlib.sha256(text.encode()).hexdigest()

    def extract_metadata(self, text: str) -> Dict[str, Any]:
        """Extract metadata from document text.

        Args:
            text: Document text

        Returns:
            Metadata dictionary
        """
        import re

        metadata = {}

        # Extract DOI if present
        doi_match = re.search(r'doi[:\s]+([^\s]+)', text, re.IGNORECASE)
        if doi_match:
            metadata['doi'] = doi_match.group(1)

        # Extract year from references
        year_match = re.search(r'\(20\d{2}\)', text)
        if year_match:
            metadata['year'] = year_match.group(0)

        # Estimate token count
        metadata['token_count'] = len(text.split())

        return metadata

class KnowledgeClassifier:
    """Classify knowledge entries by domain category."""

    CATEGORIES = {
        'methodology': ['methodology', 'verification', 'MRV', 'baseline', 'additionality'],
        'market': ['price', 'trading', 'market', 'forecast', 'compliance', 'offset'],
        'regulatory': ['regulation', 'policy', 'COP', 'Article 6', 'EU ETS', 'CORSIA'],
        'technical': ['satellite', 'remote sensing', 'NDVI', 'LST', 'algorithm', 'model'],
        'satellite': ['forest', 'deforestation', 'biomass', 'carbon stock', 'emission']
    }

    def classify(self, title: str, content: str) -> tuple:
        """Classify knowledge into category and subcategory.

        Args:
            title: Document title
            content: Document content

        Returns:
            (category, subcategory) tuple
        """
        text = (title + ' ' + content).lower()

        scores = {}
        for category, keywords in self.CATEGORIES.items():
            score = sum(1 for kw in keywords if kw in text)
            scores[category] = score

        if scores:
            category = max(scores, key=scores.get)
            subcategory = self._get_subcategory(text, category)
            return category, subcategory

        return 'general', None

    def _get_subcategory(self, text: str, category: str) -> str:
        """Get specific subcategory."""
        if category == 'methodology':
            if 'redd' in text:
                return 'REDD+'
            if 'afforestation' in text:
                return 'Afforestation'
            if 'renewable' in text:
                return 'Renewable Energy'

        elif category == 'market':
            if 'eu ets' in text:
                return 'EU_ETS'
            if 'vcm' in text or 'voluntary' in text:
                return 'VCM'
            if 'corsia' in text:
                return 'CORSIA'

        elif category == 'regulatory':
            if 'article 6' in text:
                return 'Article_6'
            if 'eu' in text:
                return 'EU_Regulation'

        return None
