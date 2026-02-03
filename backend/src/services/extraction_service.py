"""Field extraction service using LLM."""
import re
import json
from typing import Dict, Any, Optional, List
from datetime import datetime
from dateutil import parser as date_parser

from ..config import settings
from ..models.enums import FieldType


class ExtractionService:
    """Extract structured fields from document text using LLM."""

    def __init__(self):
        """Initialize extraction service."""
        self.use_mock = not settings.anthropic_api_key
        if not self.use_mock:
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            except ImportError:
                self.use_mock = True

    async def extract_field(
        self,
        document_text: str,
        field_definition: Dict[str, Any],
        document_name: str
    ) -> Dict[str, Any]:
        """Extract a single field from document text."""
        field_id = field_definition["field_id"]
        field_name = field_definition["field_name"]
        field_type = field_definition.get("field_type", "string")
        description = field_definition.get("description", "")
        hints = field_definition.get("extraction_hints", "")
        valid_values = field_definition.get("valid_values", [])

        if self.use_mock:
            return self._mock_extract(
                document_text, field_definition, document_name
            )

        # Build extraction prompt
        prompt = self._build_extraction_prompt(
            document_text=document_text,
            field_name=field_name,
            field_type=field_type,
            description=description,
            hints=hints,
            valid_values=valid_values
        )

        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = response.content[0].text
            return self._parse_llm_response(
                result_text, field_definition, document_name
            )
        except Exception as e:
            return {
                "ai_value": None,
                "normalized_value": None,
                "raw_text": None,
                "confidence_score": 0.0,
                "citations": None,
                "normalization_details": None,
                "extraction_status": "FAILED",
                "extraction_error": str(e)
            }

    def _build_extraction_prompt(
        self,
        document_text: str,
        field_name: str,
        field_type: str,
        description: str,
        hints: str,
        valid_values: List[str]
    ) -> str:
        """Build the extraction prompt for the LLM."""
        valid_values_text = ""
        if valid_values:
            valid_values_text = f"\nValid values: {', '.join(valid_values)}"

        # Truncate document if too long
        max_chars = 15000
        if len(document_text) > max_chars:
            document_text = document_text[:max_chars] + "\n...[truncated]..."

        return f"""Extract the following field from this legal document.

FIELD TO EXTRACT:
- Name: {field_name}
- Type: {field_type}
- Description: {description}
{valid_values_text}
{f"- Hints: {hints}" if hints else ""}

DOCUMENT TEXT:
{document_text}

INSTRUCTIONS:
1. Find the value for "{field_name}" in the document
2. Extract the exact text where you found this information
3. Provide a confidence score (0.0 to 1.0) based on how certain you are
4. Note the approximate location in the document

Respond in this exact JSON format:
{{
    "value": "the extracted value or null if not found",
    "raw_text": "the exact text snippet from the document",
    "confidence": 0.85,
    "location": "e.g., 'near the beginning', 'in section 3', 'page 2'"
}}

If the field is not found, set value to null and confidence to 0.0."""

    def _parse_llm_response(
        self,
        response_text: str,
        field_definition: Dict[str, Any],
        document_name: str
    ) -> Dict[str, Any]:
        """Parse the LLM response into extraction result."""
        try:
            # Extract JSON from response
            json_match = re.search(r"\{[\s\S]*\}", response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                raise ValueError("No JSON found in response")

            ai_value = data.get("value")
            raw_text = data.get("raw_text")
            confidence = float(data.get("confidence", 0.0))
            location = data.get("location", "")

            # Normalize the value
            normalized_value, normalization_details = self._normalize_value(
                ai_value, field_definition
            )

            # Build citations
            citations = {
                "document": document_name,
                "location": location,
                "raw_text": raw_text
            }

            return {
                "ai_value": ai_value,
                "normalized_value": normalized_value,
                "raw_text": raw_text,
                "confidence_score": min(1.0, max(0.0, confidence)),
                "citations": citations,
                "normalization_details": normalization_details,
                "extraction_status": "COMPLETED",
                "extraction_error": None
            }
        except Exception as e:
            return {
                "ai_value": None,
                "normalized_value": None,
                "raw_text": None,
                "confidence_score": 0.0,
                "citations": None,
                "normalization_details": {"error": str(e)},
                "extraction_status": "FAILED",
                "extraction_error": f"Failed to parse LLM response: {e}"
            }

    def _mock_extract(
        self,
        document_text: str,
        field_definition: Dict[str, Any],
        document_name: str
    ) -> Dict[str, Any]:
        """Mock extraction for testing without LLM."""
        field_id = field_definition["field_id"]
        field_name = field_definition["field_name"]
        field_type = field_definition.get("field_type", "string")

        # Simple pattern-based extraction for common fields
        ai_value = None
        raw_text = None
        confidence = 0.0
        location = "mock extraction"

        # Date patterns
        if field_type == "date" or "date" in field_id.lower():
            date_patterns = [
                r"(?:effective|dated?|as of)\s+(?:the\s+)?(\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December)\s*,?\s*\d{4})",
                r"(\d{1,2}/\d{1,2}/\d{4})",
                r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})",
            ]
            for pattern in date_patterns:
                match = re.search(pattern, document_text, re.IGNORECASE)
                if match:
                    raw_text = match.group(0)
                    ai_value = match.group(1) if match.lastindex else match.group(0)
                    confidence = 0.85
                    break

        # Party/name patterns
        elif "party" in field_id.lower() or "name" in field_id.lower():
            patterns = [
                r"(?:between|by and between)\s+([A-Z][A-Za-z\s,\.]+(?:Inc|LLC|Corp|Ltd|Company|Co\.))",
                r"(?:This Agreement is made by|entered into by)\s+([A-Z][A-Za-z\s,\.]+)",
            ]
            for pattern in patterns:
                match = re.search(pattern, document_text)
                if match:
                    raw_text = match.group(0)
                    ai_value = match.group(1).strip()
                    confidence = 0.80
                    break

        # Currency patterns
        elif field_type == "currency" or "value" in field_id.lower() or "amount" in field_id.lower():
            pattern = r"\$[\d,]+(?:\.\d{2})?"
            match = re.search(pattern, document_text)
            if match:
                raw_text = match.group(0)
                ai_value = match.group(0)
                confidence = 0.75

        # Term/duration patterns
        elif "term" in field_id.lower() or "duration" in field_id.lower():
            pattern = r"(\d+)\s*(?:year|month|day)s?"
            match = re.search(pattern, document_text, re.IGNORECASE)
            if match:
                raw_text = match.group(0)
                ai_value = match.group(0)
                confidence = 0.70

        # Generic string extraction - look for field name in text
        if ai_value is None:
            pattern = rf"{re.escape(field_name)}[:\s]+([^\n\.]+)"
            match = re.search(pattern, document_text, re.IGNORECASE)
            if match:
                raw_text = match.group(0)
                ai_value = match.group(1).strip()
                confidence = 0.60

        # Normalize
        normalized_value, normalization_details = self._normalize_value(
            ai_value, field_definition
        )

        return {
            "ai_value": ai_value,
            "normalized_value": normalized_value,
            "raw_text": raw_text,
            "confidence_score": confidence,
            "citations": {
                "document": document_name,
                "location": location,
                "raw_text": raw_text
            } if raw_text else None,
            "normalization_details": normalization_details,
            "extraction_status": "COMPLETED" if ai_value else "COMPLETED",
            "extraction_error": None
        }

    def _normalize_value(
        self,
        value: Optional[str],
        field_definition: Dict[str, Any]
    ) -> tuple[Optional[str], Dict[str, Any]]:
        """Normalize extracted value based on field type."""
        if value is None:
            return None, {"status": "no_value"}

        field_type = field_definition.get("field_type", "string")
        normalization_details = {
            "input_value": value,
            "field_type": field_type,
            "transformations": []
        }

        try:
            if field_type == "date":
                # Parse and normalize date
                parsed_date = date_parser.parse(value, fuzzy=True)
                normalized = parsed_date.strftime("%Y-%m-%d")
                normalization_details["transformations"].append("date_parsing")
                normalization_details["output_format"] = "ISO 8601"
                return normalized, normalization_details

            elif field_type == "currency":
                # Extract numeric value
                numeric = re.sub(r"[^\d.]", "", value)
                if numeric:
                    normalized = f"${float(numeric):,.2f}"
                    normalization_details["transformations"].append("currency_format")
                    return normalized, normalization_details

            elif field_type == "percentage":
                # Extract percentage
                match = re.search(r"([\d.]+)\s*%?", value)
                if match:
                    normalized = f"{float(match.group(1))}%"
                    normalization_details["transformations"].append("percentage_format")
                    return normalized, normalization_details

            elif field_type == "number":
                # Extract number
                numeric = re.sub(r"[^\d.-]", "", value)
                if numeric:
                    return numeric, normalization_details

            elif field_type == "enum":
                # Match to valid values
                valid_values = field_definition.get("valid_values", [])
                value_lower = value.lower().strip()
                for valid in valid_values:
                    if valid.lower() in value_lower or value_lower in valid.lower():
                        normalization_details["transformations"].append("enum_match")
                        return valid, normalization_details

            # Default: trim whitespace
            normalized = value.strip()
            normalization_details["transformations"].append("trim")
            return normalized, normalization_details

        except Exception as e:
            normalization_details["error"] = str(e)
            return value, normalization_details

    async def extract_all_fields(
        self,
        document_text: str,
        field_definitions: List[Dict[str, Any]],
        document_name: str
    ) -> List[Dict[str, Any]]:
        """Extract all fields from a document."""
        results = []
        for field_def in field_definitions:
            result = await self.extract_field(
                document_text, field_def, document_name
            )
            result["field_id"] = field_def["field_id"]
            result["field_name"] = field_def["field_name"]
            results.append(result)
        return results
