# Legal Tabular Review System - Complete Explanation

## Option B: Legal Tabular Review (Skeleton Stage)

A comprehensive system for extracting key fields from multiple legal documents and presenting them in a structured table for side-by-side comparison and review. This document explains the complete workflow, architecture, and components of the system.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Folder Structure](#3-folder-structure)
4. [Core Components](#4-core-components)
5. [Document Ingestion & Parsing](#5-document-ingestion--parsing)
6. [Field Templates & Schema](#6-field-templates--schema)
7. [Field Extraction Workflow](#7-field-extraction-workflow)
8. [Normalization System](#8-normalization-system)
9. [Confidence Scores & Citations](#9-confidence-scores--citations)
10. [Review Workflow](#10-review-workflow)
11. [Tabular Comparison View](#11-tabular-comparison-view)
12. [Export Functionality](#12-export-functionality)
13. [API Endpoints](#13-api-endpoints)
14. [Data Flow Diagram](#14-data-flow-diagram)
15. [Database Schema](#15-database-schema)
16. [Technology Stack](#16-technology-stack)
17. [Implementation Status](#17-implementation-status)
18. [Getting Started](#18-getting-started)

---

## 1. Project Overview

### What is Legal Tabular Review?

Legal Tabular Review is a full-stack application designed to:

- **Ingest** multiple legal documents (PDF, DOCX, HTML, TXT)
- **Extract** key fields using AI-powered analysis
- **Normalize** data into a unified schema
- **Present** results in a structured table for side-by-side comparison
- **Enable** review workflows with approval/rejection capabilities
- **Export** results to CSV/Excel with value + citation + confidence

### Key Use Cases

| Use Case | Description |
|----------|-------------|
| Contract Comparison | Compare terms across multiple vendor agreements |
| Due Diligence | Extract key terms from acquisition documents |
| Compliance Review | Verify required clauses across document sets |
| SEC Filing Analysis | Extract data from regulatory filings |

### Expected Outputs

Each extracted field includes:
- **Value**: The normalized, extracted data
- **Citation**: Document reference with page/section location
- **Confidence**: Score (0.0-1.0) indicating extraction reliability

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Project     │  │ Document    │  │ Tabular Review          │  │
│  │ Management  │  │ Upload      │  │ & Comparison            │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Template    │  │ Export      │  │ Evaluation              │  │
│  │ Editor      │  │ Manager     │  │ Reports                 │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST API
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                        BACKEND (FastAPI)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ API         │  │ Extraction  │  │ Review                  │  │
│  │ Handlers    │  │ Service     │  │ Service                 │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Document    │  │ Indexing    │  │ Export                  │  │
│  │ Parser      │  │ Pipeline    │  │ Service                 │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└───────┬─────────────────┬─────────────────┬─────────────────────┘
        │                 │                 │
        ▼                 ▼                 ▼
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│ PostgreSQL  │   │ Vector      │   │ Claude      │
│ Database    │   │ Store       │   │ LLM API     │
└─────────────┘   └─────────────┘   └─────────────┘
```

### Architecture Layers

| Layer | Technology | Purpose |
|-------|------------|---------|
| Presentation | React 18 + TypeScript | User interface and interactions |
| API | FastAPI + Uvicorn | REST endpoints and request handling |
| Business Logic | Python Services | Core extraction and review logic |
| Data Access | SQLAlchemy | Database operations |
| AI/ML | Claude API | Document understanding and extraction |
| Storage | PostgreSQL + S3 | Persistent data and file storage |
| Search | Vector Store | Semantic search for extraction |

---

## 3. Folder Structure

```
legal-tabular-review/
├── README.md                           # Project overview
├── explanation.md                      # This document
│
├── backend/                            # FastAPI Backend Service
│   ├── app.py                          # Main application entry point
│   ├── requirements.txt                # Python dependencies
│   ├── README.md                       # Backend architecture docs
│   └── src/                            # (Planned) Source modules
│       ├── api/                        # HTTP route handlers
│       ├── models/                     # Pydantic data models
│       ├── services/                   # Business logic
│       ├── indexing/                   # Document indexing pipeline
│       ├── storage/                    # Database & file storage
│       ├── workers/                    # Async task processing
│       └── utils/                      # Shared utilities
│
├── frontend/                           # React Frontend Application
│   ├── src/
│   │   ├── App.tsx                     # Root React component
│   │   ├── main.tsx                    # Application entry point
│   │   ├── pages/                      # (Planned) Page components
│   │   ├── components/                 # (Planned) Reusable UI
│   │   ├── services/                   # (Planned) API clients
│   │   └── state/                      # (Planned) State management
│   ├── index.html                      # HTML template
│   ├── vite.config.ts                  # Vite build configuration
│   ├── tsconfig.json                   # TypeScript configuration
│   ├── package.json                    # Node.js dependencies
│   └── README.md                       # Frontend architecture docs
│
├── docs/                               # Documentation
│   ├── README.md                       # Project goals & positioning
│   └── REQUIREMENTS.md                 # Detailed task specifications
│
└── data/                               # Sample Legal Documents
    ├── Supply Agreement.pdf            # Contract sample (819 KB)
    ├── EX-10.2.html                    # SEC exhibit (229 KB)
    ├── Tesla, Inc. (Form PRE 14A).html # SEC proxy (4.6 MB)
    ├── tsla-ex102_486.htm.pdf          # Tesla exhibit (1.1 MB)
    ├── tsla-ex103_198.htm.pdf          # Tesla exhibit (602 KB)
    └── tsla-ex103_462.htm.pdf          # Tesla exhibit (3.5 MB)
```

---

## 4. Core Components

### 4.1 Frontend Components

| Component | Purpose | Status |
|-----------|---------|--------|
| Project List | View and manage all projects | Planned |
| Project Detail | View sections, documents, and extracted fields | Planned |
| Document Manager | Upload, scope, and track indexing | Planned |
| Template Editor | Create and manage field templates | Planned |
| Review Table | Approve/reject/edit extracted values | Planned |
| Evaluation Report | Compare AI vs human accuracy | Planned |

### 4.2 Backend Services

| Service | Purpose | Status |
|---------|---------|--------|
| Document Parser | Parse PDF/DOCX/HTML/TXT formats | Planned |
| Indexing Pipeline | Chunk and embed documents | Planned |
| Extraction Service | LLM-powered field extraction | Planned |
| Review Service | Handle approval/rejection workflow | Planned |
| Export Service | Generate CSV/Excel exports | Planned |
| Evaluation Service | Calculate accuracy metrics | Planned |

---

## 5. Document Ingestion & Parsing

### Supported Formats

| Format | Extension | Parser | Extracted Data |
|--------|-----------|--------|----------------|
| PDF | .pdf | pypdf | Text, page numbers, tables |
| Word | .docx | python-docx | Text, paragraphs, styles |
| HTML | .html, .htm | BeautifulSoup | Text, structure, links |
| Text | .txt | Native | Plain text content |

### Parsing Pipeline

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ File Upload  │ ──► │ Format       │ ──► │ Text         │
│              │     │ Detection    │     │ Extraction   │
└──────────────┘     └──────────────┘     └──────────────┘
                                                 │
                                                 ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Document     │ ◄── │ Citation     │ ◄── │ Structure    │
│ Storage      │     │ Mapping      │     │ Preservation │
└──────────────┘     └──────────────┘     └──────────────┘
```

### What Gets Preserved

1. **Text Content**: Full document text for extraction
2. **Structure**: Sections, headings, paragraphs, tables
3. **Metadata**: Author, creation date, page count
4. **Citations**: Page numbers, section references, line positions

### Document Storage

```json
{
  "document_id": "doc_001",
  "filename": "Supply Agreement.pdf",
  "file_type": "pdf",
  "page_count": 15,
  "parsed_text": "This Agreement is made between...",
  "structure": {
    "sections": [
      {"name": "Introduction", "start_page": 1, "end_page": 1},
      {"name": "Terms and Conditions", "start_page": 2, "end_page": 8}
    ],
    "tables": [...],
    "headers": [...]
  },
  "storage_path": "s3://bucket/documents/doc_001.pdf",
  "created_at": "2025-02-03T10:00:00Z"
}
```

---

## 6. Field Templates & Schema

### What is a Field Template?

A **Field Template** defines what information to extract from documents. It specifies:
- Which fields to extract (e.g., "Effective Date", "Parties")
- Data types and validation rules
- Normalization policies
- Extraction hints for the LLM

### Template Structure

```json
{
  "template_id": "supply_agreement_v2",
  "template_name": "Supply Agreement Template",
  "version": "2.0",
  "fields": [
    {
      "field_id": "supplier_name",
      "field_name": "Supplier Name",
      "field_type": "string",
      "required": true,
      "description": "Legal name of the supplying party",
      "extraction_hints": "Look near 'This agreement is made between'"
    },
    {
      "field_id": "effective_date",
      "field_name": "Effective Date",
      "field_type": "date",
      "required": true,
      "format": "YYYY-MM-DD",
      "extraction_hints": "Look for 'effective as of' or 'dated'"
    },
    {
      "field_id": "contract_value",
      "field_name": "Total Contract Value",
      "field_type": "currency",
      "required": false
    },
    {
      "field_id": "payment_terms",
      "field_name": "Payment Terms",
      "field_type": "enum",
      "valid_values": ["Net 15", "Net 30", "Net 45", "Net 60", "COD"],
      "required": true
    }
  ]
}
```

### Supported Field Types

| Type | Description | Example |
|------|-------------|---------|
| `string` | Free text | "Acme Corporation" |
| `date` | Calendar date | "2025-01-15" |
| `currency` | Monetary value | "$1,000,000 USD" |
| `percentage` | Percentage value | "15%" |
| `enum` | Predefined options | "Net 30" |
| `duration` | Time period | "2 years" |
| `list` | Array of values | ["Party A", "Party B"] |
| `object` | Nested structure | `{name: "...", address: "..."}` |

### Template Versioning

- Templates are **immutable** once created
- Modifications create a new version (v1.0 → v1.1)
- Projects reference specific template versions
- Template updates can trigger re-extraction

---

## 7. Field Extraction Workflow

### End-to-End Extraction Process

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTRACTION PIPELINE                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. DOCUMENT PREPARATION                                         │
│     ┌─────────┐     ┌─────────┐     ┌─────────┐                │
│     │ Parse   │ ──► │ Chunk   │ ──► │ Embed   │                │
│     │ Document│     │ Text    │     │ Chunks  │                │
│     └─────────┘     └─────────┘     └─────────┘                │
│                                                                  │
│  2. FOR EACH FIELD IN TEMPLATE                                   │
│     ┌─────────┐     ┌─────────┐     ┌─────────┐                │
│     │ Get     │ ──► │ Semantic│ ──► │ Retrieve│                │
│     │ Field   │     │ Search  │     │ Relevant│                │
│     │ Def     │     │         │     │ Chunks  │                │
│     └─────────┘     └─────────┘     └─────────┘                │
│           │                               │                      │
│           ▼                               ▼                      │
│     ┌─────────────────────────────────────────┐                │
│     │           LLM EXTRACTION                 │                │
│     │  ┌─────────────────────────────────┐    │                │
│     │  │ Field: Effective Date           │    │                │
│     │  │ Type: date                      │    │                │
│     │  │ Context: [relevant chunks...]   │    │                │
│     │  │                                 │    │                │
│     │  │ Extract the value and cite      │    │                │
│     │  │ your source in the document.    │    │                │
│     │  └─────────────────────────────────┘    │                │
│     └─────────────────────────────────────────┘                │
│                         │                                        │
│                         ▼                                        │
│  3. POST-PROCESSING                                              │
│     ┌─────────┐     ┌─────────┐     ┌─────────┐                │
│     │ Validate│ ──► │ Normalize│ ──► │ Score   │                │
│     │ Value   │     │ Format  │     │ Confid. │                │
│     └─────────┘     └─────────┘     └─────────┘                │
│                                                                  │
│  4. STORE RESULT                                                 │
│     ┌────────────────────────────────────────────────────────┐  │
│     │ {                                                       │  │
│     │   "field_id": "effective_date",                        │  │
│     │   "value": "2025-01-15",                               │  │
│     │   "raw_text": "15th of January, 2025",                 │  │
│     │   "confidence": 0.95,                                  │  │
│     │   "citations": {"page": 1, "section": "Introduction"}, │  │
│     │   "review_status": "PENDING"                           │  │
│     │ }                                                       │  │
│     └────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Extraction Output Structure

```json
{
  "extraction_id": "ext_001",
  "document_id": "doc_001",
  "field_id": "effective_date",
  "field_name": "Effective Date",
  "ai_value": "2025-01-15",
  "raw_text": "This Agreement becomes effective on the 15th of January, 2025",
  "citations": {
    "document": "Supply Agreement.pdf",
    "page": 1,
    "section": "Introduction",
    "line": 3,
    "bounding_box": {"x1": 100, "y1": 200, "x2": 400, "y2": 220}
  },
  "confidence_score": 0.95,
  "normalization": {
    "input_format": "text date (15th of January, 2025)",
    "output_format": "ISO date (2025-01-15)",
    "transformation": "date_parsing"
  },
  "review_status": "PENDING",
  "created_at": "2025-02-03T10:30:00Z"
}
```

---

## 8. Normalization System

### Purpose of Normalization

Normalization ensures extracted values are:
- **Consistent**: Same format across all documents
- **Comparable**: Can be directly compared in tables
- **Valid**: Meet schema requirements
- **Searchable**: Can be filtered and sorted

### Normalization by Field Type

#### Date Normalization

| Input Format | Output (ISO 8601) |
|--------------|-------------------|
| "January 15, 2025" | "2025-01-15" |
| "01/15/2025" | "2025-01-15" |
| "15-Jan-2025" | "2025-01-15" |
| "15th of January, 2025" | "2025-01-15" |

#### Currency Normalization

| Input Format | Output |
|--------------|--------|
| "$1,000,000" | "1000000 USD" |
| "USD 1M" | "1000000 USD" |
| "1 million dollars" | "1000000 USD" |
| "€500,000" | "500000 EUR" |

#### Duration Normalization

| Input Format | Output (Months) |
|--------------|-----------------|
| "2 years" | "24 months" |
| "36 months" | "36 months" |
| "3-year term" | "36 months" |
| "eighteen months" | "18 months" |

### Normalization Pipeline

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Raw Value    │ ──► │ Type-Specific│ ──► │ Validation   │
│ from LLM     │     │ Parser       │     │ Rules        │
└──────────────┘     └──────────────┘     └──────────────┘
                                                │
                                                ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Normalized   │ ◄── │ Schema       │ ◄── │ Format       │
│ Output       │     │ Compliance   │     │ Standardizer │
└──────────────┘     └──────────────┘     └──────────────┘
```

---

## 9. Confidence Scores & Citations

### Confidence Score System

**Range**: 0.0 to 1.0 (or 0% to 100%)

| Score Range | Level | Meaning | Action Required |
|-------------|-------|---------|-----------------|
| 0.90 - 1.00 | Very High | Extraction reliable | Auto-approve eligible |
| 0.75 - 0.89 | High | Likely correct | Standard review |
| 0.50 - 0.74 | Medium | Needs verification | Flagged for review |
| 0.00 - 0.49 | Low | Uncertain | Requires human input |

### Confidence Calculation Factors

```python
def calculate_confidence(extraction):
    factors = {
        "llm_confidence": 0.40,      # LLM's self-reported confidence
        "match_quality": 0.20,       # How well value matches schema
        "context_score": 0.20,       # Relevance of surrounding text
        "normalization": 0.10,       # Clean normalization success
        "ambiguity": -0.10           # Multiple matches penalty
    }

    score = sum(
        weight * assess(extraction, factor)
        for factor, weight in factors.items()
    )

    return max(0.0, min(1.0, score))
```

### Citation System

Citations provide traceability from extracted value back to source document.

#### Citation Components

| Component | Description | Example |
|-----------|-------------|---------|
| Document | Source file | "Supply Agreement.pdf" |
| Page | Page number | 1 |
| Section | Section name | "Introduction" |
| Line | Line number | 3 |
| Raw Text | Original text | "effective on the 15th of January" |
| Bounding Box | Visual location | `{x1: 100, y1: 200, x2: 400, y2: 220}` |

#### Citation JSON Structure

```json
{
  "citations": [
    {
      "document_id": "doc_001",
      "document_name": "Supply Agreement.pdf",
      "document_type": "pdf",
      "location": {
        "page_number": 1,
        "section": "Introduction",
        "paragraph": 2,
        "line": 3,
        "character_offset": 145
      },
      "raw_text": "This Agreement becomes effective on the 15th of January, 2025",
      "bounding_box": {
        "x1": 100,
        "y1": 200,
        "x2": 400,
        "y2": 220
      }
    }
  ]
}
```

---

## 10. Review Workflow

### Review States

```
                    ┌─────────────────────┐
                    │     EXTRACTION      │
                    │     COMPLETE        │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │      PENDING        │
                    │  (Awaiting Review)  │
                    └──────────┬──────────┘
                               │
           ┌───────────────────┼───────────────────┐
           │                   │                   │
           ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│    CONFIRMED    │ │    REJECTED     │ │ MANUAL_UPDATED  │
│  (AI Approved)  │ │  (AI Rejected)  │ │ (Human Override)│
└─────────────────┘ └─────────────────┘ └─────────────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │    MISSING_DATA     │
                    │  (Field Not Found)  │
                    └─────────────────────┘
```

### Review State Descriptions

| State | Description | When Used |
|-------|-------------|-----------|
| `PENDING` | Awaiting human review | After extraction completes |
| `CONFIRMED` | Human approved AI value | Reviewer clicks "Approve" |
| `REJECTED` | Human rejected AI value | Reviewer clicks "Reject" |
| `MANUAL_UPDATED` | Human provided new value | Reviewer edits and saves |
| `MISSING_DATA` | Field not in document | Reviewer confirms absence |

### Review Actions

| Action | Description | Result |
|--------|-------------|--------|
| Approve | Accept AI extraction | Status → CONFIRMED |
| Reject | Mark AI as wrong | Status → REJECTED |
| Edit | Provide correct value | Status → MANUAL_UPDATED |
| Mark Missing | Confirm field absent | Status → MISSING_DATA |

### Audit Trail

Every review action is logged:

```json
{
  "review_id": "rev_001",
  "extraction_id": "ext_001",
  "reviewer_id": "user_123",
  "previous_status": "PENDING",
  "new_status": "MANUAL_UPDATED",
  "previous_value": "2025-01-15",
  "new_value": "2025-02-01",
  "notes": "Corrected based on amendment dated Feb 1",
  "timestamp": "2025-02-03T14:30:00Z"
}
```

---

## 11. Tabular Comparison View

### Table Layout

The review table displays documents as rows and fields as columns:

```
┌──────────────────┬───────────────────┬──────────────────┬───────────────┐
│ Document         │ Supplier Name     │ Effective Date   │ Contract Value│
│                  │ (string)          │ (date)           │ (currency)    │
├──────────────────┼───────────────────┼──────────────────┼───────────────┤
│ Supply Agr.pdf   │ Acme Corp         │ 2025-01-15       │ $1,000,000    │
│                  │ [95%] ✓ CONFIRMED │ [98%] ✓ CONFIRMED│ [85%] PENDING │
├──────────────────┼───────────────────┼──────────────────┼───────────────┤
│ EX-10.2.html     │ Global Supplies   │ 2025-02-01       │ $500,000      │
│                  │ [88%] PENDING     │ [92%] PENDING    │ [78%] PENDING │
├──────────────────┼───────────────────┼──────────────────┼───────────────┤
│ Tesla Proxy.html │ Tesla, Inc.       │ 2024-12-01       │ —             │
│                  │ [99%] ✓ CONFIRMED │ [95%] PENDING    │ MISSING_DATA  │
└──────────────────┴───────────────────┴──────────────────┴───────────────┘
```

### Cell Components

Each cell displays:

1. **Value**: Extracted/normalized value
2. **Confidence**: Score with color coding
   - Green (≥90%): High confidence
   - Yellow (50-89%): Medium confidence
   - Red (<50%): Low confidence
3. **Status Badge**: Current review status
4. **Citation Link**: Click to view source

### Interaction Features

| Feature | Description |
|---------|-------------|
| Hover | Shows raw text and full citation |
| Click Cell | Opens review modal |
| Column Sort | Sort by field values |
| Row Filter | Filter by document |
| Status Filter | Show only PENDING, etc. |
| Batch Actions | Approve/reject multiple at once |

### Side-by-Side Comparison

For detailed comparison, users can select specific documents:

```
┌─────────────────────────────────────────────────────────────────┐
│ COMPARISON: Supply Agreement.pdf vs EX-10.2.html                │
├─────────────────────────┬───────────────────────────────────────┤
│ Supply Agreement.pdf    │ EX-10.2.html                          │
├─────────────────────────┼───────────────────────────────────────┤
│ Supplier: Acme Corp     │ Supplier: Global Supplies             │
│ Effective: 2025-01-15   │ Effective: 2025-02-01     [DIFFERS]   │
│ Value: $1,000,000       │ Value: $500,000           [DIFFERS]   │
│ Terms: Net 30           │ Terms: Net 30             [MATCH]     │
└─────────────────────────┴───────────────────────────────────────┘
```

---

## 12. Export Functionality

### Supported Export Formats

| Format | Extension | Use Case |
|--------|-----------|----------|
| CSV | .csv | Spreadsheet import, data analysis |
| Excel | .xlsx | Rich formatting, multiple sheets |

### CSV Export Structure

```csv
Document,Supplier_Name,Supplier_Name_Confidence,Supplier_Name_Status,Effective_Date,Effective_Date_Confidence,Effective_Date_Status
Supply Agreement.pdf,Acme Corp,0.95,CONFIRMED,2025-01-15,0.98,CONFIRMED
EX-10.2.html,Global Supplies,0.88,PENDING,2025-02-01,0.92,PENDING
```

### Excel Export Structure

**Sheet 1: Extracted Data**
| Document | Supplier Name | Effective Date | Contract Value |
|----------|---------------|----------------|----------------|
| Supply Agreement.pdf | Acme Corp | 2025-01-15 | $1,000,000 |
| EX-10.2.html | Global Supplies | 2025-02-01 | $500,000 |

**Sheet 2: Confidence Scores**
| Document | Supplier Name | Effective Date | Contract Value |
|----------|---------------|----------------|----------------|
| Supply Agreement.pdf | 95% | 98% | 85% |
| EX-10.2.html | 88% | 92% | 78% |

**Sheet 3: Citations**
| Document | Field | Page | Section | Raw Text |
|----------|-------|------|---------|----------|
| Supply Agreement.pdf | Supplier Name | 1 | Introduction | "Acme Corp (the Supplier)" |

**Sheet 4: Review Status**
| Document | Field | Status | Reviewer | Timestamp |
|----------|-------|--------|----------|-----------|
| Supply Agreement.pdf | Supplier Name | CONFIRMED | user_123 | 2025-02-03 |

### Export Options

```json
{
  "project_id": "proj_001",
  "format": "excel",
  "options": {
    "include_citations": true,
    "include_confidence": true,
    "include_raw_text": true,
    "include_review_history": true,
    "filter_status": ["CONFIRMED", "MANUAL_UPDATED"],
    "selected_fields": ["supplier_name", "effective_date", "contract_value"]
  }
}
```

---

## 13. API Endpoints

### Core Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/health` | Health check (implemented) |
| `POST` | `/create-project-async` | Create new project |
| `GET` | `/get-project-info` | Get project details |
| `GET` | `/get-project-status` | Check processing status |
| `POST` | `/update-project-async` | Update project config |

### Document Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/index-document-async` | Upload and parse document |
| `GET` | `/documents/{doc_id}` | Get document details |
| `DELETE` | `/documents/{doc_id}` | Remove document |

### Extraction Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/generate-single-answer` | Extract one field |
| `POST` | `/generate-all-answers` | Extract all fields |
| `GET` | `/get-request-status` | Check async task status |

### Review Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/update-answer` | Submit review decision |
| `GET` | `/extractions/{project_id}` | Get all extractions |
| `GET` | `/reviews/{extraction_id}` | Get review history |

### Export Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/export/csv` | Export as CSV |
| `GET` | `/export/excel` | Export as Excel |
| `POST` | `/export/custom` | Custom export config |

---

## 14. Data Flow Diagram

### Complete System Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER WORKFLOW                                  │
└─────────────────────────────────────────────────────────────────────────┘

[User] ──► [Create Project] ──► [Upload Documents] ──► [Select Template]
                                                              │
                                                              ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        INGESTION PIPELINE                                │
│                                                                          │
│  [Document Upload] ──► [Format Detection] ──► [Text Extraction]         │
│         │                                            │                   │
│         ▼                                            ▼                   │
│  [File Storage]                              [Structure Parsing]         │
│  (S3/Local)                                  (Sections, Tables)          │
│                                                      │                   │
│                                                      ▼                   │
│                                              [Citation Mapping]          │
│                                              (Page, Section, Line)       │
└─────────────────────────────────────────────────────────────────────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        INDEXING PIPELINE                                 │
│                                                                          │
│  [Chunking] ──► [Embedding Generation] ──► [Vector Store Indexing]      │
│  (Semantic    (Claude/OpenAI            (Pinecone/Weaviate/             │
│   Chunks)      Embeddings)               Chroma)                         │
└─────────────────────────────────────────────────────────────────────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       EXTRACTION PIPELINE                                │
│                                                                          │
│  For each (Document, Field) pair:                                        │
│                                                                          │
│  [Field Definition] ──► [Semantic Search] ──► [Retrieve Top-K Chunks]   │
│         │                                            │                   │
│         ▼                                            ▼                   │
│  [Build Extraction Prompt]                   [Context Assembly]          │
│         │                                            │                   │
│         └──────────────────┬─────────────────────────┘                   │
│                            ▼                                             │
│                    [LLM Extraction (Claude)]                             │
│                            │                                             │
│         ┌──────────────────┼──────────────────┐                          │
│         ▼                  ▼                  ▼                          │
│  [Raw Value]        [Citation]         [Confidence]                      │
│         │                  │                  │                          │
│         └──────────────────┴──────────────────┘                          │
│                            │                                             │
│                            ▼                                             │
│                    [Normalization]                                       │
│                    [Validation]                                          │
│                            │                                             │
│                            ▼                                             │
│                    [Store Extraction Result]                             │
└─────────────────────────────────────────────────────────────────────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        REVIEW WORKFLOW                                   │
│                                                                          │
│  [Display in Table] ──► [User Reviews Each Field]                       │
│                                  │                                       │
│              ┌───────────────────┼───────────────────┐                   │
│              ▼                   ▼                   ▼                   │
│         [Approve]           [Reject]           [Edit]                    │
│              │                   │                   │                   │
│              ▼                   ▼                   ▼                   │
│         [CONFIRMED]         [REJECTED]      [MANUAL_UPDATED]             │
│                                                                          │
│                    [Audit Trail Logged]                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           EXPORT                                         │
│                                                                          │
│  [Select Format] ──► [Configure Options] ──► [Generate File]            │
│  (CSV/Excel)        (Fields, Filters)        (Download)                  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 15. Database Schema

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│    projects     │       │   documents     │       │ field_templates │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ project_id (PK) │◄──────│ project_id (FK) │       │ template_id (PK)│
│ name            │       │ document_id (PK)│       │ name            │
│ description     │       │ filename        │       │ version         │
│ template_id (FK)│───────│ file_type       │       │ fields (JSON)   │
│ status          │       │ parsed_text     │       │ created_at      │
│ created_at      │       │ storage_path    │       │ owner_id (FK)   │
│ updated_at      │       │ created_at      │       └─────────────────┘
└─────────────────┘       └────────┬────────┘               │
                                   │                        │
                                   ▼                        │
                          ┌─────────────────┐               │
                          │field_extractions│               │
                          ├─────────────────┤               │
                          │ extraction_id   │◄──────────────┘
                          │ document_id (FK)│       (references field_id
                          │ field_id        │        from template)
                          │ ai_value        │
                          │ raw_text        │
                          │ citations (JSON)│
                          │ confidence_score│
                          │ review_status   │
                          │ created_at      │
                          └────────┬────────┘
                                   │
                                   ▼
                          ┌─────────────────┐
                          │     reviews     │
                          ├─────────────────┤
                          │ review_id (PK)  │
                          │ extraction_id   │
                          │ reviewer_id (FK)│
                          │ manual_value    │
                          │ review_status   │
                          │ notes           │
                          │ timestamp       │
                          └─────────────────┘
```

### Table Definitions

#### projects
```sql
CREATE TABLE projects (
    project_id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    template_id UUID REFERENCES field_templates(template_id),
    status VARCHAR(50) DEFAULT 'CREATED',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### documents
```sql
CREATE TABLE documents (
    document_id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(project_id),
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(20) NOT NULL,
    parsed_text TEXT,
    structure JSONB,
    storage_path VARCHAR(500),
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### field_templates
```sql
CREATE TABLE field_templates (
    template_id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    version VARCHAR(20) NOT NULL,
    fields JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    owner_id UUID REFERENCES users(user_id)
);
```

#### field_extractions
```sql
CREATE TABLE field_extractions (
    extraction_id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(document_id),
    field_id VARCHAR(100) NOT NULL,
    ai_value TEXT,
    raw_text TEXT,
    citations JSONB,
    confidence_score DECIMAL(3,2),
    normalization_output TEXT,
    review_status VARCHAR(50) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### reviews
```sql
CREATE TABLE reviews (
    review_id UUID PRIMARY KEY,
    extraction_id UUID REFERENCES field_extractions(extraction_id),
    reviewer_id UUID REFERENCES users(user_id),
    previous_value TEXT,
    manual_value TEXT,
    review_status VARCHAR(50) NOT NULL,
    notes TEXT,
    timestamp TIMESTAMP DEFAULT NOW()
);
```

---

## 16. Technology Stack

### Current Implementation

| Layer | Technology | Version | Status |
|-------|------------|---------|--------|
| Frontend Framework | React | 18.2.0 | Skeleton |
| Frontend Build | Vite | 5.0.12 | Configured |
| Frontend Language | TypeScript | 5.3.3 | Configured |
| Backend Framework | FastAPI | Latest | Minimal |
| Backend Server | Uvicorn | Latest | Configured |

### Planned Dependencies

#### Backend (Python)
```
# Core
fastapi>=0.100.0
uvicorn>=0.23.0
pydantic>=2.0

# Database
sqlalchemy>=2.0
psycopg2-binary
alembic

# Document Parsing
pypdf>=3.0
python-docx>=0.8.11
beautifulsoup4
lxml

# AI/ML
anthropic>=0.7.0  # Claude API

# Vector Store
pinecone-client
# OR weaviate-client

# Async Tasks
celery>=5.3
redis>=4.5

# Utilities
python-dotenv
python-multipart

# Testing
pytest>=7.0
pytest-asyncio
```

#### Frontend (Node.js)
```
# Core
react@^18.2.0
react-dom@^18.2.0
typescript@^5.3.3

# State Management
zustand (or redux)

# HTTP Client
axios

# UI Components
@tanstack/react-table
react-dropzone
react-toastify

# Styling
tailwindcss

# Diff View
react-diff-viewer
```

---

## 17. Implementation Status

### Component Status Matrix

| Component | Status | Priority | Notes |
|-----------|--------|----------|-------|
| Project Structure | ✅ Complete | — | Folders and configs in place |
| Documentation | ✅ Complete | — | Requirements fully specified |
| Sample Data | ✅ Complete | — | 6 legal documents provided |
| Backend Skeleton | ⚠️ Minimal | High | Only health endpoint |
| Frontend Skeleton | ⚠️ Minimal | High | Only placeholder UI |
| Database Schema | ❌ Not Started | High | Models not created |
| Document Parsing | ❌ Not Started | High | No parsers implemented |
| Indexing Pipeline | ❌ Not Started | High | No vector store |
| Field Extraction | ❌ Not Started | High | No LLM integration |
| Review Workflow | ❌ Not Started | Medium | No state machine |
| Export (CSV/Excel) | ❌ Not Started | Medium | No export logic |
| Authentication | ❌ Not Started | Medium | No user system |
| Testing | ❌ Not Started | Medium | No test suite |

### Implementation Phases

**Phase 1: Foundation (MVP)**
1. Database schema setup (SQLAlchemy models)
2. Document upload and storage
3. Basic PDF parsing
4. Simple field extraction with Claude API
5. Basic review table UI

**Phase 2: Core Features**
1. Full document parsing (PDF, DOCX, HTML)
2. Field template management
3. Normalization pipeline
4. Confidence scoring
5. Citation system

**Phase 3: Advanced Features**
1. Vector store indexing
2. Semantic search for extraction
3. Side-by-side comparison
4. CSV/Excel export
5. Batch review operations

**Phase 4: Production**
1. Authentication and authorization
2. Error handling and logging
3. Performance optimization
4. Monitoring and alerting
5. Deployment configuration

---

## 18. Getting Started

### Prerequisites

- Python 3.9+
- Node.js 18+
- PostgreSQL 14+
- Claude API key (from Anthropic)

### Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# OR: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export CLAUDE_API_KEY="your-api-key"
export DATABASE_URL="postgresql://user:pass@localhost/legal_review"

# Start development server
uvicorn app:app --reload --port 8000
```

### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Verify Setup

```bash
# Check backend health
curl http://localhost:8000/health
# Expected: {"status": "ok"}

# Open frontend
open http://localhost:5173
```

### Sample Workflow

1. Create a new project
2. Upload documents from `/data` folder
3. Select or create a field template
4. Trigger extraction
5. Review extracted fields in table
6. Approve/reject/edit values
7. Export results to CSV/Excel

---

## Summary

The **Legal Tabular Review** system provides a comprehensive solution for:

1. **Ingesting** multiple legal documents in various formats
2. **Extracting** key fields using AI (Claude) with confidence scores
3. **Normalizing** data to a unified schema for comparison
4. **Presenting** results in a structured table view
5. **Enabling** review workflows with approval/rejection
6. **Exporting** data to CSV/Excel with full citations

The system emphasizes **auditability** (every action logged), **accuracy** (confidence scores and citations), and **efficiency** (side-by-side comparison and batch operations).

**Current Status**: Skeleton stage with full specifications documented. Ready for implementation following the phased approach outlined in this document.

---

*Document generated: 2025-02-03*
*Project: Legal Tabular Review (Option B)*
