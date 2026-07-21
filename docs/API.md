# PLANTMIND API Reference

Base URL (local dev): `http://localhost:8000`
Interactive Swagger UI: `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`

All responses are JSON. All endpoints are prefixed with `/api`.

---

## Documents — `/api/documents`

### `POST /api/documents/upload`
Uploads and processes a document (extract → clean → chunk → embed/index).

**Form-data body:**
| Field      | Type   | Required | Notes                                                                 |
|------------|--------|----------|------------------------------------------------------------------------|
| `file`     | file   | yes      | `.pdf`, `.docx`, `.png/.jpg/.jpeg/.tiff/.bmp`, `.csv`, `.txt`          |
| `category` | string | no       | `general` (default) · `maintenance_log` · `sop_safety` · `engineering` · `inspection` |

**Response 200:**
```json
{
  "document": { "id": "...", "filename": "...", "status": "indexed", "chunk_count": 12, "...": "..." },
  "message": "Document processed and indexed successfully."
}
```

### `GET /api/documents?category=`
Lists all documents, optionally filtered by category.

### `GET /api/documents/{document_id}`
Fetch a single document's metadata.

### `DELETE /api/documents/{document_id}`
Deletes the document, its DB rows, the file on disk, and its chunks from the
search index.

---

## Expert Copilot — `/api/chat`

### `POST /api/chat/ask`
```json
{ "session_id": "default", "question": "Why does PUMP-201 keep failing?" }
```
**Response 200:**
```json
{
  "answer": "...",
  "citations": [
    { "document_id": "...", "filename": "WorkOrder_WO-88213.txt", "chunk_index": 0, "snippet": "...", "relevance_score": 0.81 }
  ],
  "confidence": 0.81,
  "grounded": true,
  "session_id": "default"
}
```
If nothing relevant is found in the corpus, `grounded` is `false` and the answer explicitly
says the information wasn't found — the copilot never invents facts.

### `GET /api/chat/history/{session_id}`
Returns the full conversation history for a session.

### `DELETE /api/chat/history/{session_id}`
Clears a session's history.

---

## Maintenance Intelligence — `/api/maintenance`

### `POST /api/maintenance/analyze/{document_id}`
Runs recurring-failure detection + AI-assisted RCA over all log rows linked to the given
maintenance-log document, and persists the results.

### `GET /api/maintenance/summary`
Aggregated stats + all detected patterns.

### `GET /api/maintenance/patterns?severity=`
List patterns, optionally filtered by `low | medium | high | critical`.

### `GET /api/maintenance/logs?equipment_id=&limit=`
Raw ingested log rows.

---

## Compliance Intelligence — `/api/compliance`

### `GET /api/compliance/checklists`
Lists available checklists (currently: `general_industrial_safety`, 16 items across 8 categories).

### `POST /api/compliance/evaluate`
```json
{ "document_id": "...", "checklist_name": "general_industrial_safety" }
```
Runs keyword-based matching against the checklist + a Gemini-generated summary, and
persists a `ComplianceReport` with per-item results.

### `GET /api/compliance/reports`
All past reports (most recent first).

### `GET /api/compliance/reports/{report_id}`
A single report with full item breakdown.

---

## Dashboard — `/api/dashboard`

### `GET /api/dashboard/stats`
Aggregated counts across all four modules, used by the frontend home screen.

---

## Error format
All errors return:
```json
{ "detail": "human-readable message" }
```
