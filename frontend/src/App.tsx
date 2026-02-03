import { useState } from "react";
import { ProjectList } from "./components/ProjectList";
import { ProjectDetail } from "./components/ProjectDetail";

export default function App() {
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <h1 className="header-title" onClick={() => setSelectedProjectId(null)} style={{ cursor: "pointer" }}>
            📋 Legal Tabular Review
          </h1>
          {selectedProjectId && (
            <nav className="breadcrumb">
              <span onClick={() => setSelectedProjectId(null)} style={{ cursor: "pointer", color: "var(--primary)" }}>
                Projects
              </span>
              <span> / </span>
              <span>Project Details</span>
            </nav>
          )}
        </div>
      </header>
      
      <main className="main-content">
        {selectedProjectId ? (
          <ProjectDetail
            projectId={selectedProjectId}
            onBack={() => setSelectedProjectId(null)}
          />
        ) : (
          <ProjectList onSelectProject={setSelectedProjectId} />
        )}
      </main>
    </div>
  );
}
