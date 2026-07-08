# AI-First CRM HCP Module — Log Interaction Screen

A production-grade Customer Relationship Management (CRM) system for the Healthcare Professional (HCP) module. Features a **split-screen Log Interaction Screen** where the left-hand form is entirely controlled by an AI Sales Copilot conversational assistant on the right.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React (Vite) + Redux Toolkit + Vanilla CSS + Google Inter |
| **Backend** | Python 3.10+ / FastAPI |
| **AI Agent** | LangGraph StateGraph |
| **LLM** | Groq API — `gemma2-9b-it` |
| **Database** | SQLite (SQLAlchemy ORM) |

---

## Project Structure

```text
AIVOA AI/
├── backend/
│   ├── app/
│   │   ├── __init__.py       # Package init
│   │   ├── main.py           # FastAPI server, CORS, endpoints
│   │   ├── database.py       # SQLAlchemy engine & session
│   │   ├── models.py         # HCP, ProductBrochure, Interaction schemas
│   │   ├── agent.py          # LangGraph workflow & state graph
│   │   └── tools.py          # 6 CRM tools with input sanitization
│   ├── .env                  # GROQ_API_KEY (template)
│   ├── requirements.txt      # Python dependencies
│   ├── seed.py               # Database creation & seed data
│   └── test_agent.py         # 9-test integration suite
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── FormPanel.jsx  # Left panel — read-only AI-driven form
│   │   │   └── ChatPanel.jsx  # Right panel — chat, chips, tool badges
│   │   ├── store/
│   │   │   ├── index.js       # Redux store config
│   │   │   ├── chatSlice.js   # Chat state slice
│   │   │   └── formSlice.js   # Form state slice with change detection
│   │   ├── App.jsx            # Root component & layout
│   │   ├── index.css          # Styling, fonts, animations
│   │   └── main.jsx           # Entry point
│   ├── index.html             # SEO-optimized HTML
│   └── package.json
├── .gitignore
└── README.md
```

---

## LangGraph Tools (6 Implemented)

| # | Tool | Description |
|---|------|-------------|
| 1 | `search_hcp_tool` | Searches HCPs by name or specialty |
| 2 | `list_brochures_tool` | Lists all product brochures in catalog |
| 3 | `log_interaction_tool` | Populates all form fields from natural language |
| 4 | `edit_interaction_tool` | Updates only specified fields, preserves others |
| 5 | `schedule_followup_tool` | Sets follow-up date and action notes |
| 6 | `finalize_interaction_tool` | Saves to database, marks as Completed |

---

## Security Hardening

- ✅ **SQL Injection Protection** — All queries use SQLAlchemy `.ilike()` parameterized patterns
- ✅ **Input Sanitization** — All user inputs are stripped of control characters and length-limited
- ✅ **Field Whitelisting** — `edit_interaction_tool` only accepts known field names, blocks `id`/`status`
- ✅ **Pydantic Validation** — Chat messages enforce role enums (`user`/`assistant`), max lengths, min 1 message
- ✅ **CORS Restriction** — Only `localhost:5173/5174/3000` origins allowed (not wildcard `*`)
- ✅ **Global Exception Handler** — Server errors return generic messages, full details logged server-side
- ✅ **Recursion Limit** — LangGraph graph invoked with `recursion_limit=25` to prevent infinite loops
- ✅ **`.gitignore`** — Prevents committing `.env`, `venv/`, `node_modules/`, `*.db`

---

## Setup & Running

### Prerequisites
- **Node.js** v18+
- **Python** 3.10+
- **Groq API Key** from [console.groq.com](https://console.groq.com/)

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set your API key
echo 'GROQ_API_KEY=your_key_here' > .env

# Seed the database
python seed.py

# Run integration tests (9 tests)
python test_agent.py

# Start the server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup (new terminal)

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Demo Walkthrough (For 10–15 min Video)

Follow these steps in order to demonstrate all 5+ tools:

### Step 1 — Search HCP
> Type: *"Search for cardiologists in the CRM database"*
> - Tool: `search_hcp_tool` → Finds Dr. Michael Patel → Auto-fills Name + Specialty

### Step 2 — List Brochures
> Type: *"What brochures do we have?"*
> - Tool: `list_brochures_tool` → Lists 5 clinical materials

### Step 3 — Log Interaction
> Type: *"Log a visit with Dr Patel today. Sentiment was positive. Discussed CardioVast clinical trials. Shared the CardioVast 10mg Brochure."*
> - Tool: `log_interaction_tool` → Fills Date, Sentiment, Summary, Brochures with green pulse animations

### Step 4 — Edit Fields
> Type: *"Change the sentiment to Neutral and add a follow-up for next Monday"*
> - Tool: `edit_interaction_tool` → Updates ONLY sentiment and follow-up (other fields preserved)

### Step 5 — Schedule Follow-up
> Type: *"Add follow-up notes: Deliver printed efficacy handbooks to his office"*
> - Tool: `schedule_followup_tool` → Updates follow-up notes

### Step 6 — Finalize
> Type: *"Finalize and submit this interaction log"*
> - Tool: `finalize_interaction_tool` → Status badge changes to "Completed & Saved" ✅, data persisted to DB

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check (includes Groq key status) |
| `POST` | `/api/chat` | Process chat → LangGraph agent → form updates |
| `GET` | `/api/hcps` | List all HCPs |
| `GET` | `/api/brochures` | List all product brochures |
| `GET` | `/api/interactions` | List all logged interactions |
