// API client for Legal Tabular Review

const API_BASE = "http://localhost:8000";

async function fetchAPI<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// Projects
export const projectsAPI = {
  list: () => fetchAPI<{ projects: any[]; total: number }>("/projects"),

  get: (id: string) => fetchAPI<any>(`/projects/${id}`),

  create: (data: { name: string; description?: string; template_id?: string }) =>
    fetchAPI<any>("/projects", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  update: (id: string, data: { name?: string; description?: string; template_id?: string }) =>
    fetchAPI<any>(`/projects/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    fetchAPI<any>(`/projects/${id}`, { method: "DELETE" }),

  getStatus: (id: string) => fetchAPI<any>(`/projects/${id}/status`),
};

// Documents
export const documentsAPI = {
  list: (projectId: string) =>
    fetchAPI<{ documents: any[]; total: number }>(`/documents/${projectId}`),

  get: (projectId: string, documentId: string) =>
    fetchAPI<any>(`/documents/${projectId}/${documentId}`),

  upload: async (projectId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(`${API_BASE}/documents/${projectId}/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(error.detail);
    }

    return response.json();
  },

  delete: (projectId: string, documentId: string) =>
    fetchAPI<any>(`/documents/${projectId}/${documentId}`, { method: "DELETE" }),

  reparse: (projectId: string, documentId: string) =>
    fetchAPI<any>(`/documents/${projectId}/${documentId}/reparse`, { method: "POST" }),
};

// Templates
export const templatesAPI = {
  list: () => fetchAPI<any[]>("/templates"),

  get: (id: string) => fetchAPI<any>(`/templates/${id}`),

  getDefault: () => fetchAPI<any>("/templates/default"),

  create: (data: { name: string; description?: string; fields: any[] }) =>
    fetchAPI<any>("/templates", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  update: (id: string, data: { name?: string; description?: string; fields?: any[] }) =>
    fetchAPI<any>(`/templates/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    fetchAPI<any>(`/templates/${id}`, { method: "DELETE" }),
};

// Extractions
export const extractionsAPI = {
  list: (projectId: string, documentId?: string, fieldId?: string) => {
    let url = `/extractions/${projectId}`;
    const params = new URLSearchParams();
    if (documentId) params.append("document_id", documentId);
    if (fieldId) params.append("field_id", fieldId);
    if (params.toString()) url += `?${params}`;
    return fetchAPI<any[]>(url);
  },

  getTable: (projectId: string) =>
    fetchAPI<any>(`/extractions/${projectId}/table`),

  get: (projectId: string, extractionId: string) =>
    fetchAPI<any>(`/extractions/${projectId}/${extractionId}`),

  triggerExtraction: (projectId: string) =>
    fetchAPI<any>(`/extractions/${projectId}/extract`, { method: "POST" }),

  reExtract: (projectId: string) =>
    fetchAPI<any>(`/extractions/${projectId}/re-extract`, { method: "POST" }),
};

// Reviews
export const reviewsAPI = {
  submit: (data: {
    extraction_id: string;
    review_status: string;
    manual_value?: string;
    notes?: string;
  }) =>
    fetchAPI<any>("/reviews", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  batchReview: (
    extractionIds: string[],
    reviewStatus: string,
    notes?: string
  ) =>
    fetchAPI<any>(
      `/reviews/batch?review_status=${reviewStatus}${notes ? `&notes=${encodeURIComponent(notes)}` : ""}`,
      {
        method: "POST",
        body: JSON.stringify(extractionIds),
      }
    ),

  getHistory: (extractionId: string) =>
    fetchAPI<any[]>(`/reviews/${extractionId}/history`),

  getProjectStats: (projectId: string) =>
    fetchAPI<any>(`/reviews/project/${projectId}/stats`),
};

// Export
export const exportAPI = {
  downloadCSV: (projectId: string) =>
    `${API_BASE}/export/${projectId}/csv`,

  downloadExcel: (projectId: string) =>
    `${API_BASE}/export/${projectId}/excel`,
};
