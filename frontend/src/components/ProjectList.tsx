import { useState, useEffect } from "react";
import { projectsAPI, templatesAPI } from "../api";

interface Project {
  id: string;
  name: string;
  description: string | null;
  status: string;
  document_count: number;
  extraction_count: number;
  created_at: string;
}

interface ProjectListProps {
  onSelectProject: (projectId: string) => void;
}

export function ProjectList({ onSelectProject }: ProjectListProps) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectDesc, setNewProjectDesc] = useState("");

  useEffect(() => {
    loadProjects();
  }, []);

  async function loadProjects() {
    try {
      const data = await projectsAPI.list();
      setProjects(data.projects);
    } catch (error) {
      console.error("Failed to load projects:", error);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateProject() {
    if (!newProjectName.trim()) return;

    try {
      // Get default template
      const template = await templatesAPI.getDefault();

      await projectsAPI.create({
        name: newProjectName,
        description: newProjectDesc || undefined,
        template_id: template.id,
      });

      setNewProjectName("");
      setNewProjectDesc("");
      setShowCreateModal(false);
      loadProjects();
    } catch (error) {
      console.error("Failed to create project:", error);
      alert("Failed to create project");
    }
  }

  async function handleDeleteProject(id: string, e: React.MouseEvent) {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this project?")) return;

    try {
      await projectsAPI.delete(id);
      loadProjects();
    } catch (error) {
      console.error("Failed to delete project:", error);
    }
  }

  function getStatusBadge(status: string) {
    const statusMap: Record<string, { class: string; label: string }> = {
      CREATED: { class: "badge-pending", label: "Created" },
      DOCUMENTS_UPLOADED: { class: "badge-pending", label: "Documents Ready" },
      PROCESSING: { class: "badge-updated", label: "Processing" },
      EXTRACTION_COMPLETE: { class: "badge-confirmed", label: "Extracted" },
      REVIEWING: { class: "badge-updated", label: "In Review" },
      COMPLETED: { class: "badge-confirmed", label: "Completed" },
      ERROR: { class: "badge-rejected", label: "Error" },
    };
    const s = statusMap[status] || { class: "badge-missing", label: status };
    return <span className={`badge ${s.class}`}>{s.label}</span>;
  }

  if (loading) {
    return (
      <div className="card">
        <div className="empty-state">
          <div className="spinner"></div>
          <p>Loading projects...</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Projects</h2>
          <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
            + New Project
          </button>
        </div>

        {projects.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">📁</div>
            <p>No projects yet. Create your first project to get started.</p>
          </div>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Status</th>
                  <th>Documents</th>
                  <th>Extractions</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {projects.map((project) => (
                  <tr
                    key={project.id}
                    onClick={() => onSelectProject(project.id)}
                    style={{ cursor: "pointer" }}
                  >
                    <td>
                      <strong>{project.name}</strong>
                      {project.description && (
                        <div className="text-sm text-muted">{project.description}</div>
                      )}
                    </td>
                    <td>{getStatusBadge(project.status)}</td>
                    <td>{project.document_count}</td>
                    <td>{project.extraction_count}</td>
                    <td className="text-sm text-muted">
                      {new Date(project.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <button
                        className="btn btn-sm btn-danger"
                        onClick={(e) => handleDeleteProject(project.id, e)}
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

      {showCreateModal && (
        <div className="modal-overlay" onClick={() => setShowCreateModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Create New Project</h3>
              <button className="modal-close" onClick={() => setShowCreateModal(false)}>
                &times;
              </button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">Project Name</label>
                <input
                  type="text"
                  className="form-input"
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                  placeholder="e.g., Q1 Contract Review"
                />
              </div>
              <div className="form-group">
                <label className="form-label">Description (optional)</label>
                <textarea
                  className="form-textarea"
                  value={newProjectDesc}
                  onChange={(e) => setNewProjectDesc(e.target.value)}
                  placeholder="Brief description of the project..."
                  rows={3}
                />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>
                Cancel
              </button>
              <button
                className="btn btn-primary"
                onClick={handleCreateProject}
                disabled={!newProjectName.trim()}
              >
                Create Project
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
