# backend/app/documents/processor.py
"""PDF document processing for carbon project documents."""
import asyncio
from typing import Dict, Any, List, Optional
from pathlib import Path
import pypdf
from app.rag.chunker import DocumentChunker, get_chunker
from app.rag.embedder import get_embedder
from app.rag.retrieval import get_retriever
from app.core.logging import logger
from datetime import datetime

class DocumentProcessor:
    """Process uploaded PDF documents for integrity assessment."""

    def __init__(self):
        self.chunker = get_chunker()
        self.embedder = get_embedder()
        self.retriever = get_retriever()
        self.upload_dir = Path("./uploads")
        self.upload_dir.mkdir(exist_ok=True)

    async def process_pdf(
        self,
        file_path: str,
        project_id: Optional[str] = None,
        document_type: str = "pdd"
    ) -> Dict[str, Any]:
        """Process uploaded PDF document.

        Args:
            file_path: Path to uploaded PDF file
            project_id: Optional project ID
            document_type: Type of document (pdd, vvb_report, methodology, etc.)

        Returns:
            Processing results with extracted text and metadata
        """
        try:
            # Extract text from PDF
            text = await self._extract_text_from_pdf(file_path)

            if not text or len(text.strip()) < 100:
                return {
                    "success": False,
                    "error": "Could not extract sufficient text from PDF"
                }

            # Extract metadata
            metadata = await self._extract_metadata(file_path, text)

            # Index in RAG system
            doc_id = await self.retriever.index_document(
                content=text,
                document_type=document_type,
                project_id=project_id,
                title=metadata.get("title", "Uploaded Document"),
                metadata=metadata
            )

            logger.info(f"Processed and indexed document: {doc_id}")

            return {
                "success": True,
                "document_id": doc_id,
                "text_length": len(text),
                "chunk_count": len(self.chunker.chunk_text(text)),
                "metadata": metadata
            }

        except Exception as e:
            logger.error(f"Error processing PDF: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        text = ""

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)

                # Extract text from all pages
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += f"\n--- Page {page_num + 1} ---\n{page_text}"
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num}: {e}")
                        continue

        except Exception as e:
            logger.error(f"Error reading PDF file: {e}")
            raise

        return text.strip()

    async def _extract_metadata(
        self,
        file_path: str,
        text: str
    ) -> Dict[str, Any]:
        """Extract metadata from PDF and text."""
        metadata = {
            "file_name": Path(file_path).name,
            "processed_at": datetime.now().isoformat()
        }

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)

                # PDF metadata
                if pdf_reader.metadata:
                    metadata.update({
                        "title": pdf_reader.metadata.get('/Title', ''),
                        "author": pdf_reader.metadata.get('/Author', ''),
                        "subject": pdf_reader.metadata.get('/Subject', ''),
                        "creator": pdf_reader.metadata.get('/Creator', ''),
                        "producer": pdf_reader.metadata.get('/Producer', ''),
                        "creation_date": pdf_reader.metadata.get('/CreationDate', '')
                    })

                metadata["page_count"] = len(pdf_reader.pages)

        except Exception as e:
            logger.warning(f"Error extracting PDF metadata: {e}")

        # Try to identify project type from text
        metadata["detected_project_types"] = self._detect_project_types(text)

        # Try to identify methodology
        metadata["detected_methodology"] = self._detect_methodology(text)

        return metadata

    def _detect_project_types(self, text: str) -> List[str]:
        """Detect project type from document text."""
        text_lower = text.lower()
        types = []

        keywords = {
            "afforestation": ["afforestation", "tree planting", "reforestation"],
            "redd": ["redd+", "reducing emissions", "deforestation", "forest degradation"],
            "renewables": ["solar", "wind", "hydro", "geothermal", "renewable energy"],
            "cookstove": ["cookstove", "clean cooking", "improved stove"],
            "biogas": ["biogas", "methane capture", "anaerobic digester"],
            "biodigest": ["biodigest", "waste treatment", "organic waste"],
            "efficiency": ["energy efficiency", "efficient lighting", "led"]
        }

        for project_type, terms in keywords.items():
            if any(term in text_lower for term in terms):
                types.append(project_type)

        return types

    def _detect_methodology(self, text: str) -> Optional[str]:
        """Detect methodology ID from document text."""
        import re

        # Look for methodology patterns like VM0007, AMS-III.AU, etc.
        patterns = [
            r'VM\d{4}',  # Verra methodologies
            r'AMS-[IVX]+\.[A-Z]+',  # CDM methodologies
            r'AR-AM\d{4}',  # ACR methodologies
            r'GS-\d+'  # Gold Standard methodologies
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                return matches[0].upper()

        return None

# Global processor instance
_processor = None

def get_document_processor() -> DocumentProcessor:
    """Get or create global document processor instance."""
    global _processor
    if _processor is None:
        _processor = DocumentProcessor()
    return _processor
