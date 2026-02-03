"""Document parsing service for various file formats."""
import re
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from dataclasses import dataclass

# PDF parsing
try:
    from pypdf import PdfReader
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

# DOCX parsing
try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

# HTML parsing
from bs4 import BeautifulSoup


@dataclass
class ParsedDocument:
    """Result of document parsing."""
    text: str
    page_count: int
    structure: Dict[str, Any]
    metadata: Dict[str, Any]


class DocumentParser:
    """Parse various document formats to extract text and structure."""

    SUPPORTED_FORMATS = {".pdf", ".docx", ".doc", ".html", ".htm", ".txt"}

    @classmethod
    def parse(cls, file_path: Path) -> ParsedDocument:
        """Parse a document and extract text, structure, and metadata."""
        suffix = file_path.suffix.lower()

        if suffix == ".pdf":
            return cls._parse_pdf(file_path)
        elif suffix in {".docx", ".doc"}:
            return cls._parse_docx(file_path)
        elif suffix in {".html", ".htm"}:
            return cls._parse_html(file_path)
        elif suffix == ".txt":
            return cls._parse_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    @classmethod
    def _parse_pdf(cls, file_path: Path) -> ParsedDocument:
        """Parse PDF document."""
        if not HAS_PYPDF:
            raise ImportError("pypdf is required for PDF parsing")

        reader = PdfReader(str(file_path))
        pages_text = []
        sections = []

        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            pages_text.append(text)

            # Try to identify section headings
            lines = text.split("\n")
            for line_num, line in enumerate(lines):
                line = line.strip()
                # Heuristic: lines in all caps or with certain patterns are headings
                if line and (
                    line.isupper() or
                    re.match(r"^(ARTICLE|SECTION|EXHIBIT)\s+[IVX\d]+", line, re.I) or
                    re.match(r"^\d+\.\s+[A-Z]", line)
                ):
                    sections.append({
                        "name": line[:100],
                        "page": i + 1,
                        "line": line_num
                    })

        full_text = "\n\n--- Page Break ---\n\n".join(pages_text)

        # Extract metadata
        metadata = {}
        if reader.metadata:
            metadata = {
                "title": reader.metadata.get("/Title", ""),
                "author": reader.metadata.get("/Author", ""),
                "subject": reader.metadata.get("/Subject", ""),
                "creator": reader.metadata.get("/Creator", ""),
            }

        return ParsedDocument(
            text=full_text,
            page_count=len(reader.pages),
            structure={
                "sections": sections,
                "pages": len(reader.pages)
            },
            metadata=metadata
        )

    @classmethod
    def _parse_docx(cls, file_path: Path) -> ParsedDocument:
        """Parse DOCX document."""
        if not HAS_DOCX:
            raise ImportError("python-docx is required for DOCX parsing")

        doc = DocxDocument(str(file_path))
        paragraphs = []
        sections = []

        for i, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if text:
                paragraphs.append(text)

                # Identify headings by style
                if para.style and "heading" in para.style.name.lower():
                    sections.append({
                        "name": text[:100],
                        "paragraph": i,
                        "style": para.style.name
                    })

        full_text = "\n\n".join(paragraphs)

        # Extract metadata
        metadata = {}
        if doc.core_properties:
            metadata = {
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "subject": doc.core_properties.subject or "",
            }

        return ParsedDocument(
            text=full_text,
            page_count=1,  # DOCX doesn't have page concept until rendered
            structure={
                "sections": sections,
                "paragraphs": len(paragraphs)
            },
            metadata=metadata
        )

    @classmethod
    def _parse_html(cls, file_path: Path) -> ParsedDocument:
        """Parse HTML document."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        soup = BeautifulSoup(content, "lxml")

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        # Extract text
        text = soup.get_text(separator="\n", strip=True)

        # Extract sections from headings
        sections = []
        for i, heading in enumerate(soup.find_all(["h1", "h2", "h3", "h4"])):
            sections.append({
                "name": heading.get_text(strip=True)[:100],
                "level": int(heading.name[1]),
                "index": i
            })

        # Extract metadata
        metadata = {}
        title_tag = soup.find("title")
        if title_tag:
            metadata["title"] = title_tag.get_text(strip=True)

        # Look for meta tags
        for meta in soup.find_all("meta"):
            name = meta.get("name", "").lower()
            content = meta.get("content", "")
            if name in ["author", "description", "keywords"]:
                metadata[name] = content

        return ParsedDocument(
            text=text,
            page_count=1,
            structure={
                "sections": sections,
            },
            metadata=metadata
        )

    @classmethod
    def _parse_txt(cls, file_path: Path) -> ParsedDocument:
        """Parse plain text document."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

        # Try to identify sections by blank lines and capitalized headers
        lines = text.split("\n")
        sections = []
        for i, line in enumerate(lines):
            line = line.strip()
            if line and line.isupper() and len(line) < 100:
                sections.append({
                    "name": line,
                    "line": i
                })

        return ParsedDocument(
            text=text,
            page_count=1,
            structure={
                "sections": sections,
                "lines": len(lines)
            },
            metadata={}
        )

    @classmethod
    def extract_text_around_keyword(
        cls,
        text: str,
        keyword: str,
        context_chars: int = 500
    ) -> List[Dict[str, Any]]:
        """Extract text snippets around keyword occurrences."""
        matches = []
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)

        for match in pattern.finditer(text):
            start = max(0, match.start() - context_chars)
            end = min(len(text), match.end() + context_chars)

            # Estimate line number
            line_num = text[:match.start()].count("\n") + 1

            matches.append({
                "text": text[start:end],
                "position": match.start(),
                "line": line_num,
                "keyword_span": (match.start() - start, match.end() - start)
            })

        return matches
