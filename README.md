# PLANTMIND — Unified Asset & Operations Brain

**ET AI Hackathon 2026** · Problem Statement: *AI for Industrial Knowledge Intelligence*

A hackathon-scoped MVP that demonstrates the core vision — ingesting heterogeneous
industrial documents and turning them into a queryable, actionable knowledge brain —
without over-engineering. Four focused capabilities, built to actually work end-to-end:

1. **Document Upload & Processing** — PDF, DOCX, images (OCR), CSV → cleaned, chunked text
2. **AI Expert Copilot** — a lightweight retrieval chatbot (TF-IDF + Gemini) that only answers from your documents, and always cites its sources
3. **Maintenance Intelligence** — detects recurring equipment failures and generates AI-assisted root-cause + recommendations
4. **Compliance Intelligence** — scores an SOP/safety document against a checklist and explains the gaps

Comes with **256 rows of realistic maintenance log data, 5 SOP documents at varying
compliance levels, and 5 engineering/reference documents** pre-generated, plus a
one-command seed script that loads all of it through the real pipeline.

No login/auth, no external database, no Docker — everything runs locally with SQLite,
exactly as scoped for a one-week hackathon build.

---

## 1. Tested Environment

| | |
|---|---|
| **OS tested** | Windows 11 |
| **Python required** | **3.11** (3.11.9 confirmed working) — do not use 3.12+ or 3.13+/3.14, some pinned wheels below don't ship for them yet |
| **Node.js** | 18+ |
| **Tesseract OCR** | 5.x (confirmed against 5.5.0) |

`pip install -r requirements.txt` installs cleanly with **no `ResolutionImpossible`
errors** on this combination — every package below was chosen so its dependency range
overlaps with all the others (see the comments in `requirements.txt`).

---

---

# 📸 Project Screenshots

## 🏠 MOD-00: Dashboard

The central command center of PLANTMIND. It provides a real-time overview of all indexed documents, knowledge chunks, maintenance intelligence, compliance reports, and system health.

![Dashboard](Images/Mod-00.png)

**Highlights**
- Live system statistics
- Indexed documents overview
- Maintenance analytics summary
- Compliance score snapshot
- Knowledge base status
- Industrial-themed monitoring dashboard

---

## 📄 MOD-01: Document Ingestion

Upload industrial documents including SOPs, maintenance logs, engineering manuals, inspection reports, work orders, and PDFs. The system automatically extracts text, performs OCR when required, chunks the content, and indexes it into the knowledge base.

![Document Ingestion](Images/Mod-01.png)

**Capabilities**
- PDF / DOCX / TXT / CSV support
- OCR using Tesseract
- Automatic metadata extraction
- Smart document categorization
- Vector indexing for RAG
- Processing status tracking

---

## 🛠️ MOD-02: Expert Copilot

The AI-powered Expert Copilot allows engineers to ask questions in natural language across all uploaded industrial documents. Responses are generated using Retrieval-Augmented Generation (RAG) with citations.

> *(Add screenshot when available)*

**Capabilities**
- Natural language querying
- RAG-based retrieval
- Source document citations
- Context-aware responses
- Industrial knowledge assistant
- Gemini-powered reasoning with fallback mode

---

## ⚙️ MOD-03: Maintenance Intelligence & RCA

Automatically analyzes maintenance logs to detect recurring equipment failures, identify trends, estimate severity, and generate Root Cause Analysis (RCA) with actionable recommendations.

![Maintenance Intelligence](Images/Mod-03.png)

**Capabilities**
- Maintenance log parsing
- Failure pattern detection
- Severity scoring
- Root Cause Analysis
- AI-generated recommendations
- Rule-based fallback
- Predictive maintenance insights

---

## ✅ MOD-04: Compliance Intelligence

Compares uploaded SOPs and safety documents against predefined industrial compliance checklists to identify missing requirements and generate compliance summaries.

![Compliance Intelligence](Images/Mod-04.png)

**Capabilities**
- SOP compliance evaluation
- Checklist matching
- Compliance scoring
- Missing requirement detection
- AI-generated audit summary
- Rule-based compliance fallback
- Audit-ready reporting

---

## 🧠 Backend Architecture

The backend consists of multiple intelligent services working together:

- Document Processing Engine
- OCR Pipeline
- Knowledge Chunking
- FAISS Vector Store
- Retrieval-Augmented Generation (RAG)
- Gemini AI Integration
- Maintenance Intelligence Engine
- Compliance Intelligence Engine
- SQLite Database
- FastAPI REST APIs

---

## 🎯 End-to-End Workflow

```text
Industrial Documents
        │
        ▼
Document Upload
        │
        ▼
OCR & Text Extraction
        │
        ▼
Chunk Generation
        │
        ▼
Vector Embedding (FAISS)
        │
        ▼
Knowledge Base
        │
 ┌──────┼───────────────┐
 ▼      ▼               ▼
Copilot Maintenance  Compliance
  AI       AI            AI
```

---

## 📊 Project Modules

| Module | Purpose |
|---------|----------|
| Dashboard | Live operational overview |
| Document Ingestion | Upload & process industrial documents |
| Expert Copilot | Ask questions over uploaded knowledge |
| Maintenance Intelligence | Detect recurring failures & RCA |
| Compliance Intelligence | Audit SOPs against safety checklists |


---

## Project Workflow

1. User uploads industrial documents (PDF, DOCX, Images, CSV).

2. OCR extracts text from scanned documents.

3. Documents are categorized automatically.

4. Text is chunked and indexed using TF-IDF.

5. Gemini generates grounded answers using retrieved context.

6. Maintenance logs are analysed for recurring failures.

7. Compliance engine evaluates SOPs against industrial safety checklists.

8. Dashboard visualizes operational insights.

---

## 3. Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | **3.11.x exactly** | use `py -3.11` on Windows if you have multiple Pythons installed |
| Node.js | 18+ | for the Vite frontend |
| Tesseract OCR | 5.x | required for scanned image/PDF text extraction |
| Poppler | any recent | only needed for OCR-fallback on scanned PDFs; skip if you won't upload scanned PDFs |
| Gemini API key | — | free tier at https://aistudio.google.com/app/apikey (optional — app runs in rule-based fallback mode without it) |

### Installing Tesseract + Poppler

**Windows:**
- Tesseract: https://github.com/UB-Mannheim/tesseract/wiki → install, then set `TESSERACT_CMD` in `.env` to the install path (e.g. `C:\Program Files\Tesseract-OCR\tesseract.exe`) if it isn't on PATH
- Poppler (optional, only for scanned PDFs): https://github.com/oschwartz10612/poppler-windows/releases → add the `bin` folder to your PATH

**macOS:**
```bash
brew install tesseract poppler
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr poppler-utils
```

---

## 4. Backend Setup (Windows — exact commands)

```powershell
cd backend

# Use Python 3.11 specifically, even if another version is your system default
py -3.11 -m venv venv
venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt

copy .env.example .env
:: Open .env and paste your Gemini API key into GEMINI_API_KEY (optional but recommended)
```

**macOS/Linux equivalent:**
```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

### Load the pre-generated demo dataset (recommended first run)

The repo already ships with generated sample data in `backend/data/sample_datasets/`.
To ingest it into the database + search index in one shot:

```bash
python scripts/seed_demo_data.py
```

This will:
- Ingest `maintenance_logs.csv` (256 rows across 12 pieces of equipment)
- Ingest 5 SOP/safety documents and run compliance scoring on each
- Ingest 5 engineering/reference documents and index them for the Copilot
- Run maintenance pattern detection + AI-assisted RCA on all equipment

> Want fresh/different synthetic data instead? Run `python scripts/generate_datasets.py`
> first to regenerate the CSV/SOP/engineering files (uses a fixed random seed by default —
> edit `random.seed(42)` in that script to change it), then run the seeder.

### Start the API

```bash
python run.py
```
The API is now running at `http://localhost:8000` (Swagger docs at `/docs`).

---

## 5. Frontend Setup

Open a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

The app is now running at `http://localhost:5173` and proxies `/api/*` calls to the
backend on port 8000 (see `vite.config.js`).

---

## 6. Using the App

1. **Dashboard** — live counts across documents, copilot queries, maintenance patterns, compliance scores.
2. **Document Ingestion** — upload a PDF/DOCX/image/CSV, pick a category, watch it get processed.
   - For maintenance logs, use category **"Maintenance Log (CSV)"** with columns:
     `equipment_id, equipment_name, date, failure_type, description, technician, downtime_hours, action_taken`
     (a few common column-name variants are auto-detected too, e.g. `asset_id`, `issue_type`).
3. **Expert Copilot** — ask questions in plain English; answers cite the source document(s) used, or say clearly if nothing relevant was found.
4. **Maintenance & RCA** — select an uploaded maintenance-log document and click "Run Analysis" to (re-)generate failure patterns and root-cause recommendations.
5. **Compliance** — select an uploaded SOP/safety document and click "Run Evaluation" to get a compliance score, missing-item list, and an AI-written gap summary.

---

## 7. Running Without a Gemini API Key

Every AI-touching feature has an explicit, labelled rule-based fallback:

| Feature | With Gemini key | Without a key |
|---|---|---|
| Expert Copilot | Grounded, generated answer | Returns the single most relevant document excerpt verbatim, clearly labelled |
| Maintenance RCA | Gemini-written root cause + recommendation | Rule-based template using the same detected pattern statistics |
| Compliance summary | Gemini-written gap narrative | Rule-based summary grouped by severity |

This means the whole app is demoable even with zero API calls — the key just upgrades
the reasoning quality, it's never a hard dependency.

---

## 9. Deployment Instructions

This MVP intentionally avoids Docker/Kubernetes per the hackathon scope. To deploy it
simply on a single VM (e.g. for a live demo):

### Backend
```bash
cd backend
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 2 -b 0.0.0.0:8000
```
Set `CORS_ORIGINS` in `.env` to your deployed frontend URL.

### Frontend
```bash
cd frontend
npm install
npm run build       # outputs static files to frontend/dist/
```
Serve `frontend/dist/` with any static host (Nginx, Netlify, Vercel, or `npm run preview`
for a quick local check). Point its API base URL at your deployed backend — either:
- Update the `axios` `baseURL` in `src/lib/api.js` to the full backend URL, or
- Put both behind the same Nginx host and proxy `/api` to the backend (mirrors the dev proxy setup).

### Minimal Nginx example
```nginx
server {
    listen 80;
    root /path/to/frontend/dist;
    location / { try_files $uri /index.html; }
    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
    }
}
```

---

## 10. Known Limitations (by design, per hackathon scope)

- Document processing is synchronous (no background job queue) — fine for hackathon-sized
  files, would need a task queue (Celery/RQ) for production-scale throughput.
- No authentication layer, and no external/cloud database — everything is local SQLite +
  local disk, per the explicit scope of this MVP (college-project / hackathon-ready, not
  production-hardened).
- Deleting a document now cleanly removes it from the TF-IDF index too (an improvement
  over the old FAISS-based version, which couldn't do cheap deletes).

---

## 11. Architecture & ER Diagrams

See `docs/architecture-diagram.svg` and `docs/er-diagram.svg` (open in any browser).
Full REST API reference: `docs/API.md`.

---

## 12. Tech Stack Summary

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS (shadcn-style UI primitives, hand-rolled for zero extra runtime deps) |
| Backend | FastAPI, SQLAlchemy, SQLite |
| AI / Retrieval | scikit-learn (TF-IDF + cosine similarity), Google Gemini API (direct SDK) |
| OCR | Tesseract (pytesseract), pdf2image/Poppler |
| Document parsing | pypdf, python-docx, pandas |
