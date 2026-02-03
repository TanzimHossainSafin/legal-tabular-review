// Type definitions for Legal Tabular Review

export interface Project {
  id: string;
  name: string;
  description: string | null;
  status: ProjectStatus;
  template_id: string | null;
  document_count: number;
  extraction_count: number;
  created_at: string;
  updated_at: string;
}

export type ProjectStatus =
  | "CREATED"
  | "DOCUMENTS_UPLOADED"
  | "PROCESSING"
  | "EXTRACTION_COMPLETE"
  | "REVIEWING"
  | "COMPLETED"
  | "ERROR";

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  page_count: number;
  parsing_status: string;
  parsing_error: string | null;
  structure: Record<string, unknown> | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface FieldDefinition {
  field_id: string;
  field_name: string;
  field_type: FieldType;
  required: boolean;
  description?: string;
  validation_rules?: Record<string, unknown>;
  normalization_policy?: Record<string, unknown>;
  extraction_hints?: string;
  valid_values?: string[];
}

export type FieldType =
  | "string"
  | "date"
  | "currency"
  | "percentage"
  | "duration"
  | "enum"
  | "list"
  | "number"
  | "boolean";

export interface Template {
  id: string;
  name: string;
  description: string | null;
  version: number;
  fields: FieldDefinition[];
  created_at: string;
  updated_at: string;
}

export interface Extraction {
  id: string;
  document_id: string;
  field_id: string;
  field_name: string;
  ai_value: string | null;
  normalized_value: string | null;
  raw_text: string | null;
  confidence_score: number;
  citations: Record<string, unknown> | null;
  normalization_details: Record<string, unknown> | null;
  review_status: ReviewStatus;
  manual_value: string | null;
  final_value: string | null;
  extraction_status: string;
  extraction_error: string | null;
  created_at: string;
  updated_at: string;
}

export type ReviewStatus =
  | "PENDING"
  | "CONFIRMED"
  | "REJECTED"
  | "MANUAL_UPDATED"
  | "MISSING_DATA";

export interface ExtractionCellData {
  extraction_id: string;
  value: string | null;
  confidence: number;
  review_status: string;
  raw_text: string | null;
  citation_summary: string | null;
}

export interface DocumentRowData {
  document_id: string;
  document_name: string;
  fields: Record<string, ExtractionCellData>;
}

export interface ExtractionTableData {
  project_id: string;
  field_definitions: FieldDefinition[];
  documents: DocumentRowData[];
  total_documents: number;
  total_fields: number;
}

export interface Review {
  id: string;
  extraction_id: string;
  reviewer_id: string | null;
  previous_status: string;
  new_status: string;
  previous_value: string | null;
  new_value: string | null;
  notes: string | null;
  timestamp: string;
}

export interface ProjectStatus {
  project_id: string;
  status: string;
  documents_total: number;
  documents_parsed: number;
  extractions_total: number;
  extractions_completed: number;
  extractions_pending_review: number;
  message: string | null;
}

export interface ReviewStats {
  total: number;
  pending: number;
  confirmed: number;
  rejected: number;
  manual_updated: number;
  missing_data: number;
  completion_rate: number;
  agreement_rate: number;
}
