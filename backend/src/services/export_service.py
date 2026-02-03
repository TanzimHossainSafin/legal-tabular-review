"""Export service for generating CSV and Excel files."""
import csv
import io
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class ExportService:
    """Generate export files from extraction data."""

    @staticmethod
    def export_to_csv(
        documents: List[Dict[str, Any]],
        field_definitions: List[Dict[str, Any]],
        include_citations: bool = True,
        include_confidence: bool = True,
        include_raw_text: bool = False,
        include_review_status: bool = True
    ) -> str:
        """Export extraction data to CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Build header
        header = ["Document"]
        for field in field_definitions:
            field_name = field["field_name"]
            header.append(field_name)
            if include_confidence:
                header.append(f"{field_name}_Confidence")
            if include_review_status:
                header.append(f"{field_name}_Status")
            if include_citations:
                header.append(f"{field_name}_Citation")
            if include_raw_text:
                header.append(f"{field_name}_RawText")

        writer.writerow(header)

        # Write data rows
        for doc in documents:
            row = [doc["document_name"]]
            for field in field_definitions:
                field_id = field["field_id"]
                cell = doc["fields"].get(field_id, {})

                row.append(cell.get("value", ""))
                if include_confidence:
                    row.append(f"{cell.get('confidence', 0) * 100:.1f}%")
                if include_review_status:
                    row.append(cell.get("review_status", ""))
                if include_citations:
                    row.append(cell.get("citation_summary", ""))
                if include_raw_text:
                    row.append(cell.get("raw_text", ""))

            writer.writerow(row)

        return output.getvalue()

    @staticmethod
    def export_to_excel(
        documents: List[Dict[str, Any]],
        field_definitions: List[Dict[str, Any]],
        project_name: str = "Export",
        include_citations: bool = True,
        include_confidence: bool = True,
        include_raw_text: bool = False,
        include_review_status: bool = True
    ) -> bytes:
        """Export extraction data to Excel format."""
        if not HAS_OPENPYXL:
            raise ImportError("openpyxl is required for Excel export")

        wb = Workbook()

        # Sheet 1: Extracted Data (main values)
        ws_data = wb.active
        ws_data.title = "Extracted Data"

        # Header style
        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="CCE5FF", end_color="CCE5FF", fill_type="solid")

        # Build header for main data
        headers = ["Document"]
        for field in field_definitions:
            headers.append(field["field_name"])

        for col, header in enumerate(headers, 1):
            cell = ws_data.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Write data
        for row_num, doc in enumerate(documents, 2):
            ws_data.cell(row=row_num, column=1, value=doc["document_name"])
            for col_num, field in enumerate(field_definitions, 2):
                field_id = field["field_id"]
                cell_data = doc["fields"].get(field_id, {})
                ws_data.cell(row=row_num, column=col_num, value=cell_data.get("value", ""))

        # Auto-adjust column widths
        for column in ws_data.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws_data.column_dimensions[column_letter].width = min(max_length + 2, 50)

        # Sheet 2: Confidence Scores
        if include_confidence:
            ws_conf = wb.create_sheet("Confidence Scores")
            headers = ["Document"]
            for field in field_definitions:
                headers.append(field["field_name"])

            for col, header in enumerate(headers, 1):
                cell = ws_conf.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill

            for row_num, doc in enumerate(documents, 2):
                ws_conf.cell(row=row_num, column=1, value=doc["document_name"])
                for col_num, field in enumerate(field_definitions, 2):
                    field_id = field["field_id"]
                    cell_data = doc["fields"].get(field_id, {})
                    confidence = cell_data.get("confidence", 0)
                    cell = ws_conf.cell(row=row_num, column=col_num, value=f"{confidence * 100:.1f}%")

                    # Color code confidence
                    if confidence >= 0.9:
                        cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                    elif confidence >= 0.7:
                        cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                    elif confidence > 0:
                        cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

        # Sheet 3: Review Status
        if include_review_status:
            ws_status = wb.create_sheet("Review Status")
            headers = ["Document"]
            for field in field_definitions:
                headers.append(field["field_name"])

            for col, header in enumerate(headers, 1):
                cell = ws_status.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill

            for row_num, doc in enumerate(documents, 2):
                ws_status.cell(row=row_num, column=1, value=doc["document_name"])
                for col_num, field in enumerate(field_definitions, 2):
                    field_id = field["field_id"]
                    cell_data = doc["fields"].get(field_id, {})
                    ws_status.cell(row=row_num, column=col_num, value=cell_data.get("review_status", ""))

        # Sheet 4: Citations
        if include_citations:
            ws_cite = wb.create_sheet("Citations")
            cite_headers = ["Document", "Field", "Value", "Location", "Raw Text"]
            for col, header in enumerate(cite_headers, 1):
                cell = ws_cite.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill

            cite_row = 2
            for doc in documents:
                for field in field_definitions:
                    field_id = field["field_id"]
                    cell_data = doc["fields"].get(field_id, {})
                    ws_cite.cell(row=cite_row, column=1, value=doc["document_name"])
                    ws_cite.cell(row=cite_row, column=2, value=field["field_name"])
                    ws_cite.cell(row=cite_row, column=3, value=cell_data.get("value", ""))
                    ws_cite.cell(row=cite_row, column=4, value=cell_data.get("citation_summary", ""))
                    ws_cite.cell(row=cite_row, column=5, value=cell_data.get("raw_text", ""))
                    cite_row += 1

        # Sheet 5: Metadata
        ws_meta = wb.create_sheet("Metadata")
        ws_meta.cell(row=1, column=1, value="Project").font = header_font
        ws_meta.cell(row=1, column=2, value=project_name)
        ws_meta.cell(row=2, column=1, value="Export Date").font = header_font
        ws_meta.cell(row=2, column=2, value=datetime.utcnow().isoformat())
        ws_meta.cell(row=3, column=1, value="Total Documents").font = header_font
        ws_meta.cell(row=3, column=2, value=len(documents))
        ws_meta.cell(row=4, column=1, value="Total Fields").font = header_font
        ws_meta.cell(row=4, column=2, value=len(field_definitions))

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()
