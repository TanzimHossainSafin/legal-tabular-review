import { useState, useEffect } from "react";
import { extractionsAPI, reviewsAPI } from "../api";

interface ExtractionTableProps {
  projectId: string;
  onUpdate: () => void;
}

interface FieldDefinition {
  field_id: string;
  field_name: string;
  field_type: string;
}

interface CellData {
  extraction_id: string;
  value: string | null;
  confidence: number;
  review_status: string;
  raw_text: string | null;
  citation_summary: string | null;
}

interface DocumentRow {
  document_id: string;
  document_name: string;
  fields: Record<string, CellData>;
}

interface TableData {
  field_definitions: FieldDefinition[];
  documents: DocumentRow[];
  total_documents: number;
  total_fields: number;
}

export function ExtractionTable({ projectId, onUpdate }: ExtractionTableProps) {
  const [tableData, setTableData] = useState<TableData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedCell, setSelectedCell] = useState<{
    extraction: CellData;
    field: FieldDefinition;
    docName: string;
  } | null>(null);
  const [reviewValue, setReviewValue] = useState("");
  const [reviewNotes, setReviewNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    loadTable();
  }, [projectId]);

  async function loadTable() {
    try {
      const data = await extractionsAPI.getTable(projectId);
      setTableData(data);
    } catch (error) {
      console.error("Failed to load extraction table:", error);
    } finally {
      setLoading(false);
    }
  }

  async function handleReview(status: string) {
    if (!selectedCell) return;
    setSubmitting(true);

    try {
      await reviewsAPI.submit({
        extraction_id: selectedCell.extraction.extraction_id,
        review_status: status,
        manual_value: status === "MANUAL_UPDATED" ? reviewValue : undefined,
        notes: reviewNotes || undefined,
      });

      setSelectedCell(null);
      setReviewValue("");
      setReviewNotes("");
      loadTable();
      onUpdate();
    } catch (error: any) {
      alert(error.message || "Failed to submit review");
    } finally {
      setSubmitting(false);
    }
  }

  function openReviewModal(cell: CellData, field: FieldDefinition, docName: string) {
    if (!cell.extraction_id) return;
    setSelectedCell({ extraction: cell, field, docName });
    setReviewValue(cell.value || "");
    setReviewNotes("");
  }

  function getConfidenceColor(confidence: number): string {
    if (confidence >= 0.9) return "confidence-high";
    if (confidence >= 0.7) return "confidence-medium";
    return "confidence-low";
  }

  function getStatusBadge(status: string) {
    const statusMap: Record<string, { class: string; label: string }> = {
      PENDING: { class: "badge-pending", label: "Pending" },
      CONFIRMED: { class: "badge-confirmed", label: "Confirmed" },
      REJECTED: { class: "badge-rejected", label: "Rejected" },
      MANUAL_UPDATED: { class: "badge-updated", label: "Updated" },
      MISSING_DATA: { class: "badge-missing", label: "Missing" },
      NOT_EXTRACTED: { class: "badge-missing", label: "Not Extracted" },
    };
    const s = statusMap[status] || { class: "badge-missing", label: status };
    return <span className={`badge ${s.class}`}>{s.label}</span>;
  }

  if (loading) {
    return (
      <div className="empty-state">
        <div className="spinner"></div>
        <p>Loading extractions...</p>
      </div>
    );
  }

  if (!tableData || tableData.documents.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">📊</div>
        <p>No extractions yet. Upload documents and run extraction first.</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-4 text-sm text-muted">
        {tableData.total_documents} documents × {tableData.total_fields} fields
      </div>

      <div className="table-container extraction-table">
        <table>
          <thead>
            <tr>
              <th>Document</th>
              {tableData.field_definitions.map((field) => (
                <th key={field.field_id} className="extraction-cell">
                  {field.field_name}
                  <div className="text-sm text-muted" style={{ fontWeight: "normal" }}>
                    {field.field_type}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tableData.documents.map((doc) => (
              <tr key={doc.document_id}>
                <td>
                  <strong>{doc.document_name}</strong>
                </td>
                {tableData.field_definitions.map((field) => {
                  const cell = doc.fields[field.field_id];
                  return (
                    <td
                      key={field.field_id}
                      className="extraction-cell"
                      onClick={() => openReviewModal(cell, field, doc.document_name)}
                      style={{ cursor: cell.extraction_id ? "pointer" : "default" }}
                    >
                      <div className="cell-value">
                        {cell.value || <span className="text-muted">—</span>}
                      </div>
                      <div className="cell-meta">
                        {cell.extraction_id && (
                          <>
                            <div className="confidence">
                              <div className="confidence-bar">
                                <div
                                  className={`confidence-fill ${getConfidenceColor(cell.confidence)}`}
                                  style={{ width: `${cell.confidence * 100}%` }}
                                />
                              </div>
                              <span>{(cell.confidence * 100).toFixed(0)}%</span>
                            </div>
                            {getStatusBadge(cell.review_status)}
                          </>
                        )}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Review Modal */}
      {selectedCell && (
        <div className="modal-overlay" onClick={() => setSelectedCell(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "600px" }}>
            <div className="modal-header">
              <h3 className="modal-title">Review Extraction</h3>
              <button className="modal-close" onClick={() => setSelectedCell(null)}>
                &times;
              </button>
            </div>
            <div className="modal-body">
              <div className="mb-4">
                <div className="text-sm text-muted">Document</div>
                <strong>{selectedCell.docName}</strong>
              </div>

              <div className="mb-4">
                <div className="text-sm text-muted">Field</div>
                <strong>{selectedCell.field.field_name}</strong>
                <span className="text-sm text-muted"> ({selectedCell.field.field_type})</span>
              </div>

              <div className="mb-4">
                <div className="text-sm text-muted">AI Extracted Value</div>
                <div style={{ background: "var(--gray-50)", padding: "0.75rem", borderRadius: "0.375rem" }}>
                  {selectedCell.extraction.value || <em className="text-muted">No value extracted</em>}
                </div>
              </div>

              <div className="mb-4">
                <div className="text-sm text-muted">Confidence</div>
                <div className="flex items-center gap-2">
                  <div className="confidence-bar" style={{ width: "100px" }}>
                    <div
                      className={`confidence-fill ${getConfidenceColor(selectedCell.extraction.confidence)}`}
                      style={{ width: `${selectedCell.extraction.confidence * 100}%` }}
                    />
                  </div>
                  <span>{(selectedCell.extraction.confidence * 100).toFixed(0)}%</span>
                </div>
              </div>

              {selectedCell.extraction.raw_text && (
                <div className="mb-4">
                  <div className="text-sm text-muted">Source Text</div>
                  <div
                    style={{
                      background: "var(--gray-50)",
                      padding: "0.75rem",
                      borderRadius: "0.375rem",
                      fontSize: "0.875rem",
                      fontStyle: "italic",
                    }}
                  >
                    "{selectedCell.extraction.raw_text}"
                  </div>
                  {selectedCell.extraction.citation_summary && (
                    <div className="text-sm text-muted mt-4">
                      Citation: {selectedCell.extraction.citation_summary}
                    </div>
                  )}
                </div>
              )}

              <div className="mb-4">
                <div className="text-sm text-muted">Current Status</div>
                {getStatusBadge(selectedCell.extraction.review_status)}
              </div>

              <hr style={{ margin: "1.5rem 0", border: "none", borderTop: "1px solid var(--gray-200)" }} />

              <div className="form-group">
                <label className="form-label">Manual Value (for corrections)</label>
                <input
                  type="text"
                  className="form-input"
                  value={reviewValue}
                  onChange={(e) => setReviewValue(e.target.value)}
                  placeholder="Enter corrected value..."
                />
              </div>

              <div className="form-group">
                <label className="form-label">Notes (optional)</label>
                <textarea
                  className="form-textarea"
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Add any notes about this review..."
                  rows={2}
                />
              </div>
            </div>
            <div className="modal-footer" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
              <button
                className="btn btn-success"
                onClick={() => handleReview("CONFIRMED")}
                disabled={submitting}
              >
                Confirm
              </button>
              <button
                className="btn btn-danger"
                onClick={() => handleReview("REJECTED")}
                disabled={submitting}
              >
                Reject
              </button>
              <button
                className="btn btn-primary"
                onClick={() => handleReview("MANUAL_UPDATED")}
                disabled={submitting || !reviewValue.trim()}
              >
                Save Correction
              </button>
              <button
                className="btn btn-secondary"
                onClick={() => handleReview("MISSING_DATA")}
                disabled={submitting}
              >
                Mark Missing
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
