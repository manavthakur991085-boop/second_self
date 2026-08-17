# SecondSelf — Detailed System Architecture

A self-organizing personal knowledge brain: capture → classify → link → visualize → answer. This document describes the end-to-end architecture aligned with the 4-week build plan in `Problem_statement.md`.

---

## 1. Vision & Design Principles

| Principle | What it means architecturally |
|-----------|------------------------------|
| **Capture-first** | Every input lands in `raw/` unchanged; downstream stages never mutate raw data |
| **Progressive enrichment** | Raw → classified wiki note → linked wiki note → graph node → RAG chunk |
| **Local-first, cloud-optional** | Embeddings run locally (free); LLM calls are the only external dependency |
| **Pipeline over monolith** | Each week ships an independent script/module with clear inputs/outputs |
| **Idempotent stages** | Re-running classify/link/graph should not duplicate or corrupt data |
| **Human-readable storage** | Markdown files in `wiki/` are the source of truth, not a database |

---

## 2. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Input["Capture Layer (Week 1)"]
        CLI["capture.py CLI"]
        Note["Text note"]
        Link["URL"]
        File["File (PDF, image, etc.)"]
    end

    subgraph Storage["File Storage"]
        Raw["raw/ — immutable captures"]
        Wiki["wiki/ — enriched markdown"]
        GraphJSON["graph.json"]
        Meta["metadata/ — embeddings, index"]
    end

    subgraph Processing["Processing Pipeline (Week 2)"]
        Classify["classify.py — PARA + tags + summary"]
        Linker["link.py — embeddings + auto-link"]
        LLM["Groq / Llama 3 API"]
        Embed["sentence-transformers (local)"]
    end

    subgraph Visualization["Graph Layer (Week 3)"]
        BuildGraph["build_graph.py"]
        VisNet["vis-network / Cytoscape.js"]
    end

    subgraph QA["Oracle Layer (Week 4)"]
        Ask["ask.py — RAG pipeline"]
        Retriever["Vector similarity search"]
        Synth["LLM answer synthesis"]
    end

    subgraph UI["Presentation & Deployment"]
        Streamlit["app.py — Streamlit"]
        Deploy["Streamlit Cloud / HF Spaces"]
        PublicURL["Public URL"]
    end

    Note --> CLI
    Link --> CLI
    File --> CLI
    CLI --> Raw

    Raw --> Classify
    Classify --> LLM
    Classify --> Wiki
    Wiki --> Linker
    Linker --> Embed
    Linker --> Wiki

    Wiki --> BuildGraph
    BuildGraph --> GraphJSON
    GraphJSON --> VisNet

    Wiki --> Retriever
    Meta --> Retriever
    Retriever --> Ask
    Ask --> Synth
    Synth --> LLM

    VisNet --> Streamlit
    Ask --> Streamlit
    Streamlit --> Deploy
    Deploy --> PublicURL
```

---

## 3. Repository Structure (Expanded)

```
secondself/
├── raw/                          # Week 1 — immutable capture store
│   └── {YYYYMMDD_HHMMSS}_{uuid}/
│       ├── meta.json             # id, timestamp, type, source
│       ├── content.txt           # or content.md for notes
│       └── original.{ext}        # copied file if type=file
│
├── wiki/                         # Week 2 — organized knowledge base
│   ├── Projects/
│   ├── Areas/
│   ├── Resources/
│   ├── Archives/
│   └── _index.json               # note registry (id → path, tags, summary)
│
├── metadata/                     # Week 2+ — derived, regeneratable
│   ├── embeddings/
│   │   └── {note_id}.npy         # or single embeddings.pkl
│   └── links.json                # edge list for fast lookup
│
├── static/                       # Week 3 — frontend assets for graph
│   ├── graph.html                # standalone graph viewer (optional)
│   └── graph.js
│
├── graph.json                    # Week 3 — exported nodes + edges
│
├── capture.py                    # Week 1
├── classify.py                   # Week 2.1
├── link.py                       # Week 2.2
├── build_graph.py                # Week 3.1
├── ask.py                        # Week 4.1
├── app.py                        # Week 4.2 — Streamlit entry point
├── pipeline.py                   # Optional: orchestrates full flow
├── config.py                     # Paths, thresholds, API keys
├── models.py                     # Shared dataclasses / schemas
├── requirements.txt
├── .env.example                  # GROQ_API_KEY, etc.
├── .streamlit/config.toml        # Theme, layout
└── README.md
```

---

## 4. Data Models & Schemas

### 4.1 Raw Capture (`raw/{capture_id}/meta.json`)

```json
{
  "id": "20250811_142301_a3f9c2",
  "timestamp": "2025-08-11T14:23:01+05:30",
  "type": "note | link | file",
  "source": "cli",
  "original_filename": "research.pdf",
  "content_hash": "sha256:..."
}
```

**Capture ID format:** `{YYYYMMDD_HHMMSS}_{6-char-uuid}` — sortable and unique.

### 4.2 Wiki Note (Markdown + YAML frontmatter)

```markdown
---
id: 20250811_142301_a3f9c2
para_category: Resources
tags: [machine-learning, embeddings]
summary: "Notes on sentence-transformers for semantic search"
created: 2025-08-11T14:23:01+05:30
links: [20250810_091200_b7e1d4, 20250809_163045_c2a8f1]
raw_ref: raw/20250811_142301_a3f9c2
---

# Original or summarized content

Related: [[20250810_091200_b7e1d4]]
```

**PARA folder mapping:**

| Category | Folder | Use case |
|----------|--------|----------|
| Projects | `wiki/Projects/` | Active work with deadlines |
| Areas | `wiki/Areas/` | Ongoing responsibilities |
| Resources | `wiki/Resources/` | Reference material |
| Archives | `wiki/Archives/` | Inactive/completed |

### 4.3 Graph Export (`graph.json`)

```json
{
  "nodes": [
    {
      "id": "20250811_142301_a3f9c2",
      "label": "sentence-transformers notes",
      "category": "Resources",
      "tags": ["machine-learning"],
      "summary": "...",
      "path": "wiki/Resources/20250811_142301_a3f9c2.md",
      "content_preview": "First 200 chars..."
    }
  ],
  "edges": [
    {
      "source": "20250811_142301_a3f9c2",
      "target": "20250810_091200_b7e1d4",
      "weight": 0.87,
      "type": "semantic"
    }
  ]
}
```

### 4.4 Ask Request/Response (internal)

```python
@dataclass
class AskResult:
    question: str
    answer: str
    sources: list[SourceNote]  # id, path, snippet, score
    retrieval_scores: dict[str, float]
```

---

## 5. Component Architecture (By Week)

### Week 1 — Capture Pipeline (`capture.py`)

```mermaid
sequenceDiagram
    participant User
    participant CLI as capture.py
    participant FS as raw/

    User->>CLI: python capture.py "note text"
    User->>CLI: python capture.py --link https://...
    User->>CLI: python capture.py --file doc.pdf
    CLI->>CLI: generate id + timestamp
    CLI->>CLI: detect type, hash content
    CLI->>FS: write meta.json + content
    CLI->>User: capture_id
```

**Design decisions:**

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Storage unit | One folder per capture | Easy to inspect, copy files intact |
| CLI interface | `argparse` with subcommands | One command, three input modes |
| File handling | Copy into `raw/`, don't reference external paths | Portability for deploy |
| Link handling | Store URL + optional fetched title/snippet | Week 2 LLM can enrich |

**Key functions:**

```python
def capture_note(text: str) -> str: ...
def capture_link(url: str) -> str: ...
def capture_file(path: Path) -> str: ...
def _save_capture(capture_type, content, original_path=None) -> str: ...
```

---

### Week 2.1 — Classification (`classify.py`)

```mermaid
sequenceDiagram
    participant Script as classify.py
    participant Raw as raw/
    participant LLM as Groq API
    participant Wiki as wiki/

    Script->>Raw: list unprocessed captures
    loop each capture
        Script->>LLM: classify prompt (PARA + tags + summary)
        LLM->>Script: structured JSON response
        Script->>Wiki: write markdown + frontmatter
        Script->>Script: update _index.json
    end
```

**LLM prompt contract (structured output):**

```json
{
  "para_category": "Resources",
  "tags": ["python", "rag"],
  "summary": "One-line description",
  "title": "Suggested note title"
}
```

**Design decisions:**

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM provider | Groq + Llama 3 | Free tier, fast |
| Output format | JSON in prompt + parse | Simple, no tool-calling needed |
| Processing model | Batch over all unclassified raw items | Idempotent: skip if wiki note exists |
| Error handling | Retry 3x, log failures to `metadata/errors.log` | Don't lose captures |

---

### Week 2.2 — Auto-Linking (`link.py`)

```mermaid
flowchart LR
    New["New wiki note"] --> EmbedNew["Embed new note"]
    Existing["All wiki notes"] --> EmbedAll["Load/compute embeddings"]
    EmbedNew --> Compare["Cosine similarity matrix"]
    EmbedAll --> Compare
    Compare --> Threshold{"score >= 0.75?"}
    Threshold -->|yes| Link["Insert [[wikilink]] in both notes"]
    Threshold -->|no| Skip["Skip"]
    Link --> UpdateIndex["Update links.json + frontmatter"]
```

**Embedding strategy:**

| Aspect | Choice |
|--------|--------|
| Model | `all-MiniLM-L6-v2` (sentence-transformers) |
| Text to embed | `title + summary + first 500 tokens of body` |
| Storage | `metadata/embeddings/{note_id}.npy` or single `.pkl` |
| Threshold | 0.75 default (configurable in `config.py`) |
| Link direction | Bidirectional wikilinks in markdown |

**Similarity pipeline:**

1. On new note: embed → compare against all existing embeddings
2. For matches above threshold: append `[[note_id]]` to both notes' `links` frontmatter and body
3. Persist edge to `metadata/links.json`

---

### Week 3 — Graph Visualization

#### 3.1 `build_graph.py`

Reads all `wiki/**/*.md` → parses frontmatter + `[[wikilinks]]` → emits `graph.json`.

**Node sources:** every markdown file in `wiki/`  
**Edge sources:**
- Explicit `links` in frontmatter
- Parsed `[[wikilink]]` patterns in body
- Semantic links from `metadata/links.json`

#### 3.2 Interactive Graph (inside Streamlit or standalone HTML)

| Feature | Implementation |
|---------|----------------|
| Library | **vis-network** (simpler Streamlit integration via `streamlit-components` or `st.components.v1.html`) |
| Layout | Force-directed (Barnes-Hut) |
| Node styling | Color by PARA category; size by link count |
| Hover | Tooltip with summary + content preview |
| Interactions | Drag, zoom, click → highlight neighbors |
| "Alive" effect | CSS pulse animation on recently added nodes |

**Streamlit embedding pattern:**

```python
# app.py renders graph via custom HTML component
st.components.v1.html(graph_html, height=600, scrolling=False)
```

---

### Week 4 — RAG Q&A + Deployment

#### 4.1 `ask.py` — Retrieval-Augmented Generation

```mermaid
sequenceDiagram
    participant User
    participant Ask as ask.py
    participant Embed as Embeddings
    participant Wiki as wiki/
    participant LLM as Groq

    User->>Ask: question (plain English)
    Ask->>Embed: embed question
    Ask->>Embed: load note embeddings
    Ask->>Ask: top-k retrieval (k=5)
    Ask->>Wiki: load full note content for top-k
    Ask->>LLM: prompt with context + question
    LLM->>Ask: synthesized answer
    Ask->>User: answer + source citations
```

**RAG prompt structure:**

```
You are SecondSelf, answering from the user's personal knowledge base.

Context (retrieved notes):
---
[Note 1: id, title, content snippet]
[Note 2: ...]
---

Question: {user_question}

Answer using ONLY the context above. Cite note IDs. If insufficient context, say so.
```

**Retrieval parameters (configurable):**

| Parameter | Default |
|-----------|---------|
| `top_k` | 5 |
| `min_score` | 0.5 |
| `max_context_tokens` | 3000 |

#### 4.2 `app.py` — Streamlit UI

```
┌─────────────────────────────────────────────────────────┐
│  SecondSelf — Your Self-Organizing Brain                │
├─────────────────────────────────────────────────────────┤
│  [ Ask anything about your notes...          ] [ Ask ]  │
├──────────────────────────┬──────────────────────────────┤
│                          │                              │
│   Interactive Graph      │   Answer Panel               │
│   (vis-network)          │   - Synthesized answer       │
│   - hover / drag / zoom  │   - Source notes (clickable) │
│                          │   - Relevance scores         │
│                          │                              │
├──────────────────────────┴──────────────────────────────┤
│  Sidebar: Capture | Re-classify | Rebuild graph         │
└─────────────────────────────────────────────────────────┘
```

**Streamlit pages/tabs:**

1. **Brain** — graph + ask (primary)
2. **Capture** — text input / file upload (calls `capture.py` logic)
3. **Pipeline** — buttons: Run classify → link → rebuild graph

---

## 6. Inter-Module Interfaces

| From | To | Contract |
|------|-----|----------|
| `capture.py` | `raw/` | Writes `{id}/meta.json` + content |
| `classify.py` | `raw/` → `wiki/` | Reads unprocessed raw; writes `{PARA}/{id}.md` |
| `link.py` | `wiki/` + `metadata/` | Reads/writes markdown + embeddings |
| `build_graph.py` | `wiki/` → `graph.json` | Read-only wiki; write JSON |
| `ask.py` | `wiki/` + `metadata/embeddings/` | Read-only |
| `app.py` | All modules | Imports functions; orchestrates UI |

**Optional orchestrator (`pipeline.py`):**

```python
def run_full_pipeline():
    classify_all_unprocessed()
    link_new_notes()
    build_graph()
```

---

## 7. Technology Stack

| Layer | Technology | Cost |
|-------|-----------|------|
| Language | Python 3.11+ | Free |
| Capture CLI | argparse / typer | Free |
| LLM | Groq API (Llama 3.x) | Free tier |
| Embeddings | sentence-transformers | Free, local |
| Similarity | numpy / scikit-learn cosine | Free |
| Graph viz | vis-network (JS) | Free |
| UI | Streamlit | Free |
| Deploy | Streamlit Community Cloud | Free |
| VCS | GitHub | Free |

**`requirements.txt` (core):**

```
streamlit>=1.28
groq>=0.4
sentence-transformers>=2.2
numpy>=1.24
scikit-learn>=1.3
python-frontmatter>=1.0
python-dotenv>=1.0
requests>=2.31
pypdf>=3.0          # optional: PDF text extraction
```

---

## 8. Deployment Architecture

```mermaid
flowchart TB
    subgraph Local["Developer Machine"]
        CaptureCLI["capture.py"]
        RawLocal["raw/ + wiki/"]
    end

    subgraph GitHub["GitHub Repo"]
        Code["Python source"]
        WikiData["wiki/ + graph.json"]
        Secrets["Secrets NOT in repo"]
    end

    subgraph StreamlitCloud["Streamlit Cloud"]
        App["app.py"]
        EnvVars["GROQ_API_KEY in secrets"]
        StaticGraph["graph.json served"]
    end

    CaptureCLI --> RawLocal
    RawLocal --> GitHub
    Code --> StreamlitCloud
    WikiData --> StreamlitCloud
    EnvVars --> App
    App --> Public["https://secondself.streamlit.app"]
```

**Deployment checklist:**

1. Push repo to GitHub (exclude `.env`, include `.env.example`)
2. Connect Streamlit Cloud to repo; set `app.py` as entry
3. Add `GROQ_API_KEY` in Streamlit secrets
4. Pre-build `graph.json` and commit (or run `build_graph.py` in deploy hook)
5. Verify graph + ask work on public URL

**Important:** For a public demo, use sanitized wiki content or a separate demo dataset — personal notes should not be committed unless intended.

---

## 9. Configuration (`config.py`)

Centralize all tunables:

```python
RAW_DIR = Path("raw")
WIKI_DIR = Path("wiki")
METADATA_DIR = Path("metadata")
GRAPH_PATH = Path("graph.json")

SIMILARITY_THRESHOLD = 0.75
RAG_TOP_K = 5
RAG_MIN_SCORE = 0.5
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
LLM_MODEL = "llama-3.3-70b-versatile"  # or groq's current free model
PARA_CATEGORIES = ["Projects", "Areas", "Resources", "Archives"]
```

---

## 10. End-to-End Data Flow

```
User input
    │
    ▼
[capture.py] ──► raw/{id}/          (immutable)
    │
    ▼
[classify.py] ──► wiki/{PARA}/{id}.md  (+ _index.json)
    │
    ▼
[link.py] ──► wiki/ (wikilinks) + metadata/embeddings/ + links.json
    │
    ├──► [build_graph.py] ──► graph.json ──► vis-network UI
    │
    └──► [ask.py] ──► embed question → retrieve → LLM → answer
```

---

## 11. Error Handling & Observability

| Stage | Failure mode | Handling |
|-------|-------------|----------|
| Capture | Invalid file path | Clear CLI error, exit 1 |
| Classify | LLM rate limit | Exponential backoff, queue remaining |
| Classify | Bad JSON from LLM | Retry with stricter prompt |
| Link | No existing notes | Skip linking, still save embedding |
| Graph | Orphan wikilink | Log warning, skip edge |
| Ask | No relevant notes | Return "I don't have enough in your notes to answer" |
| Deploy | Missing API key | Streamlit shows config instructions |

**Logging:** Use Python `logging` to `metadata/pipeline.log` with timestamps per stage.

---

## 12. Security & Privacy

| Concern | Mitigation |
|---------|------------|
| API keys | `.env` locally; Streamlit secrets in cloud |
| Personal data in repo | `.gitignore` for `raw/` if sensitive; or use demo wiki for public deploy |
| LLM data leakage | Groq privacy policy; don't send data you can't share |
| Public URL | Read-only UI; no capture on public deploy unless auth added later |

---

## 13. Future Extensions (Post–Week 4)

| Extension | Architecture impact |
|-----------|---------------------|
| Auth | Add Streamlit-Authenticator; per-user `wiki/` |
| Database | SQLite for index if notes exceed ~1000 |
| Incremental graph | WebSocket updates when new notes added |
| PDF OCR | Add `pytesseract` or cloud OCR in capture stage |
| Scheduled ingest | Cron / GitHub Action to run pipeline nightly |
| Mobile capture | Simple FastAPI endpoint wrapping `capture.py` |

---

## 14. Build Order & Milestone Gates

| Week | Ship | Gate (must pass before next week) |
|------|------|-----------------------------------|
| 1 | `capture.py` + 10+ real items in `raw/` | One command, three input types, id + timestamp |
| 2 | `classify.py` + `link.py` + 15+ wiki notes | PARA works, embeddings + auto-links |
| 3 | `build_graph.py` + interactive graph | Real notes, hover/drag/zoom |
| 4 | `ask.py` + `app.py` + public URL | Full E2E on deployed app |

---

## 15. Summary

SecondSelf is a **file-based knowledge pipeline** with five stages:

1. **Capture** — immutable raw store
2. **Classify** — LLM-enriched PARA wiki
3. **Link** — embedding-driven semantic graph edges
4. **Visualize** — JSON graph → interactive force-directed UI
5. **Answer** — RAG over your own notes

Each stage is a standalone Python module with clear file I/O contracts, which makes the 4-week incremental build tractable and the final Streamlit deployment a thin orchestration layer over existing logic.
