import { useState, useRef } from "react";
import { documentsAPI } from "../api";

interface DocumentUploadProps {
  projectId: string;
  onUploaded: () => void;
}

export function DocumentUpload({ projectId, onUploaded }: DocumentUploadProps) {
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;

    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        await documentsAPI.upload(projectId, file);
      }
      onUploaded();
    } catch (error: any) {
      alert(error.message || "Failed to upload file");
    } finally {
      setUploading(false);
    }
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  }

  function handleDragOver(e: React.DragEvent) {
    e.preventDefault();
    setDragging(true);
  }

  function handleDragLeave(e: React.DragEvent) {
    e.preventDefault();
    setDragging(false);
  }

  return (
    <div
      className={`file-upload ${dragging ? "dragging" : ""}`}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onClick={() => fileInputRef.current?.click()}
    >
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept=".pdf,.docx,.doc,.html,.htm,.txt"
        style={{ display: "none" }}
        onChange={(e) => handleFiles(e.target.files)}
      />

      {uploading ? (
        <div>
          <div className="spinner"></div>
          <p className="mt-4">Uploading...</p>
        </div>
      ) : (
        <div>
          <div style={{ fontSize: "2rem", marginBottom: "0.5rem" }}>📄</div>
          <p>
            <strong>Drop files here</strong> or click to browse
          </p>
          <p className="text-sm text-muted mt-4">
            Supported formats: PDF, DOCX, HTML, TXT
          </p>
        </div>
      )}
    </div>
  );
}
