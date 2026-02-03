import { useState, useEffect, useCallback } from "react";
import { projectsAPI, documentsAPI, extractionsAPI, reviewsAPI, exportAPI } from "../api";
import { DocumentUpload } from "./DocumentUpload";
import { ExtractionTable } from "./ExtractionTable";

interface ProjectDetailProps {
  projectId: string;
  onBack: () => void;
}

interface Project {
  id: string;
  name: string;
  description: string | null;
  status: string;
  template_id: string | null;
  document_count: number;
  extraction_count: number;
}

interface Document {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  page_count: number;
  parsing_status: string;
}

interface ProjectStatus {
  documents_total: number;
  documents_parsed: number;
  extractions_total: number;
  extractions_completed: number;
  extractions_pending_review: number;
  message: string | null;
}

interface ReviewStats {
  total: number;
  pending: number;
  confirmed: number;
  rejected: number;
  manual_updated: number;
  completion_rate: number;
  agreement_rate: number;
}

export function ProjectDetail({ projectId, onBack }: ProjectDetailProps) {
  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [status, setStatus] = useState<ProjectStatus | null>(null);
  const [stats, setStats] = useState<ReviewStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [activeTab, setActiveTab] = useState<"documents" | "review">("documents");

  const loadData = useCallback(async () => {
    try {
      const [projectData, docsData, statusData, statsData] = await Promise.all([
        projectsAPI.get(projectId),
        documentsAPI.list(projectId),
        projectsAPI.getStatus(projectId),
        reviewsAPI.getProjectStats(projectId),
      ]);
      setProject(projectData);
      setDocuments(docsData.documents);
      setStatus(statusData);
      setStats(statsData);
    } catch (error) {
      console.error("Failed to load project data:", error);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Poll for status updates during processing
  useEffect(() => {
    if (project?.status === "PROCESSING" || extracting) {
      const interval = setInterval(loadData, 3000);
      return () => clearInterval(interval);
    }
  }, [project?.status, extracting, loadData]);

  async function handleDocumentUploaded() {
    loadData();
  }

  async function handleDeleteDocument(docId: string) {
    if (!confirm("Delete this document?")) return;
    try {
      await documentsAPI.delete(projectId, docId);
      loadData();
    } catch (error) {
      console.error("Failed to delete document:", error);
    }
  }

  async function handleTriggerExtraction() {
    setExtracting(true);
    try {
      await extractionsAPI.triggerExtraction(projectId);
      // Start polling
      loadData();
    } catch (error: any) {
      alert(error.message || "Failed to start extraction");
      setExtracting(false);
    }
  }

  async function handleReExtract() {
    if (!confirm("This will delete all existing extractions and re-extract. Continue?")) return;
    setExtracting(true);
    try {
      await extractionsAPI.reExtract(projectId);
      loadData();
    } catch (error: any) {
      alert(error.message || "Failed to re-extract");
      setExtracting(false);
    }
  }

  function formatFileSize(bytes: number): string {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function getParsingStatusBadge(status: string) {
    switch (status) {
      case "COMPLETED":
        return <span className="badge badge-confirmed">Parsed</span>;
      case "IN_PROGRESS":
        return <span className="badge badge-updated">Parsing...</span>;
      case "FAILED":
        return <span className="badge badge-rejected">Failed</span>;
      default:
        return <span className="badge badge-pending">Pending</span>;
    }
  }

  if (loading) {
    return (
      <div className="card">
        <div className="empty-state">
          <div className="spinner"></div>
          <p>Loading project...</p>
        </div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="card">
        <p>Project not found</p>
        <button className="btn btn-secondary" onClick={onBack}>
          Back to Projects
        </button>
      </div>
    );
  }

  const canExtract = documents.some((d) => d.parsing_status === "COMPLETED") && project.template_id;
  const hasExtractions = status && status.extractions_total > 0;

  return (
    <div>
      {/* Header */}
      <div className="card">
        <div className="flex justify-between items-center mb-4">
          <div>
            <button className="btn btn-secondary btn-sm" onClick={onBack}>
              ← Back
            </button>
          </div>
          <div className="flex gap-2">
            {hasExtractions && (
              <>
                <a
                  href={exportAPI.downloadCSV(projectId)}
                  className="btn btn-secondary"
                  download
                >
                  Export CSV
                </a>
                <a
                  href={exportAPI.downloadExcel(projectId)}
                  className="btn btn-secondary"
                  download
                >
                  Export Excel
                </a>
              </>
            )}
          </div>
        </div>

        <h1 style={{ fontSize: "1.5rem", marginBottom: "0.5rem" }}>{project.name}</h1>
        {project.description && <p className="text-muted">{project.description}</p>}

        {/* Stats */}
        <div className="stats-grid mt-4">
          <div className="stat-card">
            <div className="stat-value">{documents.length}</div>
            <div className="stat-label">Documents</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{status?.documents_parsed || 0}</div>
            <div className="stat-label">Parsed</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{stats?.total || 0}</div>
            <div className="stat-label">Extractions</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{stats?.pending || 0}</div>
            <div className="stat-label">Pending Review</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{stats?.confirmed || 0}</div>
            <div className="stat-label">Confirmed</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">
              {stats ? `${stats.completion_rate.toFixed(0)}%` : "0%"}
            </div>
            <div className="stat-label">Reviewed</div>
          </div>
        </div>

        {status?.message && (
          <div className="mt-4 text-sm text-muted">
            <span className={`status-dot ${project.status === "PROCESSING" ? "status-processing" : "status-complete"}`}></span>
            {status.message}
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="card" style={{ padding: 0 }}>
        <div className="nav" style={{ borderBottom: "1px solid var(--gray-200)", padding: "0 1rem" }}>
          <a
            href="#"
            className={activeTab === "documents" ? "active" : ""}
            onClick={(e) => {
              e.preventDefault();
              setActiveTab("documents");
            }}
          >
            Documents
          </a>
          <a
            href="#"
            className={activeTab === "review" ? "active" : ""}
            onClick={(e) => {
              e.preventDefault();
              setActiveTab("review");
            }}
          >
            Review Table
          </a>
        </div>

        <div style={{ padding: "1.5rem" }}>
          {activeTab === "documents" && (
            <div>
              <DocumentUpload projectId={projectId} onUploaded={handleDocumentUploaded} />

              {documents.length > 0 && (
                <div className="mt-4">
                  <div className="flex justify-between items-center mb-2">
                    <h3>Uploaded Documents</h3>
                    <div className="flex gap-2">
                      {canExtract && (
                        <button
                          className="btn btn-primary"
                          onClick={handleTriggerExtraction}
                          disabled={extracting || project.status === "PROCESSING"}
                        >
                          {extracting || project.status === "PROCESSING" ? (
                            <>
                              <span className="spinner"></span> Extracting...
                            </>
                          ) : hasExtractions ? (
                            "Re-Extract All"
                          ) : (
                            "Extract Fields"
                          )}
                        </button>
                      )}
                    </div>
                  </div>

                  <table>
                    <thead>
                      <tr>
                        <th>Filename</th>
                        <th>Type</th>
                        <th>Size</th>
                        <th>Pages</th>
                        <th>Status</th>
                        <th></th>
                      </tr>
                    </thead>
                    <tbody>
                      {documents.map((doc) => (
                        <tr key={doc.id}>
                          <td>{doc.filename}</td>
                          <td className="text-sm">{doc.file_type.toUpperCase()}</td>
                          <td className="text-sm">{formatFileSize(doc.file_size)}</td>
                          <td className="text-sm">{doc.page_count || "-"}</td>
                          <td>{getParsingStatusBadge(doc.parsing_status)}</td>
                          <td>
                            <button
                              className="btn btn-sm btn-danger"
                              onClick={() => handleDeleteDocument(doc.id)}
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {activeTab === "review" && (
            <ExtractionTable projectId={projectId} onUpdate={loadData} />
          )}
        </div>
      </div>
    </div>
  );
}
