import { useEffect, useRef, useState } from "react";
import { uploadDocument, listDocuments, deleteDocument } from "../lib/api";
import { Card, CardHeader, Button, Badge, EmptyState } from "../components/ui/primitives.jsx";
import { UploadCloud, Trash2, FileText } from "lucide-react";

const CATEGORIES = [
  { value: "general", label: "General Document" },
  { value: "maintenance_log", label: "Maintenance Log (CSV)" },
  { value: "sop_safety", label: "SOP / Safety Document" },
  { value: "engineering", label: "Engineering Document" },
  { value: "inspection", label: "Inspection Report" },
];

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [category, setCategory] = useState("general");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const fileInput = useRef(null);

  const refresh = () => listDocuments().then((res) => setDocuments(res.data.documents));

  useEffect(() => {
    refresh();
  }, []);

  const handleUpload = async (file) => {
    if (!file) return;
    setUploading(true);
    setError("");
    setMessage("");
    try {
      const res = await uploadDocument(file, category);
      setMessage(res.data.message);
      refresh();
    } catch (err) {
      setError(err?.response?.data?.detail || "Upload failed. Check backend logs.");
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  };

  const handleDelete = async (id) => {
    await deleteDocument(id);
    refresh();
  };

  const statusTone = (status) => (status === "indexed" ? "ok" : status === "failed" ? "crit" : "watch");

  return (
    <div className="space-y-6">
      <div>
        <div className="font-mono text-[11px] text-amber tracking-widest mb-1">MOD-01 // DOCUMENT INGESTION</div>
        <h1 className="font-display text-2xl font-bold">Upload & Process Documents</h1>
        <p className="text-muted text-sm mt-1 max-w-2xl">
          Upload PDFs, DOCX, images (OCR-processed), or CSV maintenance logs. Text is extracted,
          cleaned, chunked, and embedded into the knowledge base automatically.
        </p>
      </div>

      <Card>
        <CardHeader title="New Upload" />
        <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="bg-panel2 border border-borderBright text-sm px-3 py-2 text-text font-sans focus:outline-none focus:border-amber"
          >
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>

          <label className="cursor-pointer">
            <input
              ref={fileInput}
              type="file"
              className="hidden"
              accept=".pdf,.docx,.png,.jpg,.jpeg,.tiff,.bmp,.csv,.txt"
              onChange={(e) => handleUpload(e.target.files[0])}
            />
            <span className="inline-flex items-center gap-2 font-mono text-xs border border-amber text-amber px-4 py-2 hover:bg-amber hover:text-bg transition-colors">
              <UploadCloud size={14} />
              {uploading ? "UPLOADING..." : "CHOOSE FILE"}
            </span>
          </label>

          {category === "maintenance_log" && (
            <span className="text-xs text-muted">
              CSV columns expected: equipment_id, equipment_name, date, failure_type, description, technician, downtime_hours, action_taken
            </span>
          )}
        </div>
        {message && <div className="text-xs text-green mt-3 font-mono">{message}</div>}
        {error && <div className="text-xs text-red mt-3 font-mono">{error}</div>}
      </Card>

      <Card>
        <CardHeader title="Document Library" badge={`${documents.length} FILES`} />
        {documents.length === 0 ? (
          <EmptyState
            title="No documents yet"
            description="Upload your first document above, or run the seed script from the backend to load the demo dataset."
          />
        ) : (
          <div className="divide-y divide-border">
            {documents.map((doc) => (
              <div key={doc.id} className="flex items-center gap-3 py-3 text-sm">
                <FileText size={16} className="text-teal shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="truncate font-medium">{doc.filename}</div>
                  <div className="font-mono text-[10px] text-faint mt-0.5">
                    {doc.doc_type.toUpperCase()} · {doc.category.replace(/_/g, " ")} · {doc.file_size_kb} KB
                    {doc.ocr_used && " · OCR"} · {doc.chunk_count} chunks
                  </div>
                </div>
                <Badge tone={statusTone(doc.status)}>{doc.status.toUpperCase()}</Badge>
                <Button variant="danger" size="sm" onClick={() => handleDelete(doc.id)}>
                  <Trash2 size={12} />
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
