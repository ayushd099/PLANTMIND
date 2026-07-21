import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

// ---- Documents ----
export const uploadDocument = (file, category) => {
  const form = new FormData();
  form.append("file", file);
  form.append("category", category);
  return api.post("/documents/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};
export const listDocuments = (category) =>
  api.get("/documents", { params: category ? { category } : {} });
export const deleteDocument = (id) => api.delete(`/documents/${id}`);

// ---- Chat / Copilot ----
export const askCopilot = (question, sessionId = "default") =>
  api.post("/chat/ask", { question, session_id: sessionId });
export const getChatHistory = (sessionId = "default") =>
  api.get(`/chat/history/${sessionId}`);
export const clearChatHistory = (sessionId = "default") =>
  api.delete(`/chat/history/${sessionId}`);

// ---- Maintenance ----
export const analyzeMaintenanceDoc = (documentId) =>
  api.post(`/maintenance/analyze/${documentId}`);
export const getMaintenanceSummary = () => api.get("/maintenance/summary");
export const getFailurePatterns = (severity) =>
  api.get("/maintenance/patterns", { params: severity ? { severity } : {} });
export const getMaintenanceLogs = (equipmentId) =>
  api.get("/maintenance/logs", { params: equipmentId ? { equipment_id: equipmentId } : {} });

// ---- Compliance ----
export const getChecklists = () => api.get("/compliance/checklists");
export const runComplianceEvaluation = (documentId, checklistName = "general_industrial_safety") =>
  api.post("/compliance/evaluate", { document_id: documentId, checklist_name: checklistName });
export const listComplianceReports = () => api.get("/compliance/reports");
export const getComplianceReport = (id) => api.get(`/compliance/reports/${id}`);

// ---- Dashboard ----
export const getDashboardStats = () => api.get("/dashboard/stats");

export default api;
