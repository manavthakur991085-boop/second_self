# SecondSelf — Phase-Wise Implementation Plan

This document is the step-by-step build guide for SecondSelf. Each phase maps to one week in `Problem_statement.md` and follows the technical design in `architecture.md`.

**Pipeline:** capture → classify → link → graph → ask → deploy

---

## Overview

| Phase | Codename | Primary Output | Gate to Next Phase |
|-------|----------|----------------|-------------------|
| 0 | Foundation | Repo scaffold, config, shared models | Folders + deps install cleanly |
| 1 | The Archivist | `capture.py` + 10+ items in `raw/` | One CLI, three input types, id + timestamp |
| 2 | The Librarian | `classify.py` + `link.py` + 15+ wiki notes | PARA, embeddings, auto-links working |
| 3 | The Cartographer | `build_graph.py` + interactive graph | Real notes rendered with hover/drag/zoom |
| 4 | The Oracle | `ask.py` + `app.py` + public URL | Full E2E on deployed app |

```mermaid
flowchart LR
    P0[Phase 0\nScaffold] --> P1[Phase 1\nCapture]
    P1 --> P2[Phase 2\nClassify + Link]
    P2 --> P3[Phase 3\nGraph]
    P3 --> P4[Phase 4\nAsk + Deploy]
```

---

## Prerequisites (Before Phase 0)

- [ ] Python 3.11+ installed
- [ ] Git installed
- [ ] Code editor (Cursor / VS Code)
- [ ] Groq account + API key ([console.groq.com](https://console.groq.com)) — needed from Phase 2
- [ ] GitHub account — needed from Phase 4
- [ ] Streamlit Cloud account — needed from Phase 4

---

## Phase 0 — Foundation (Day 0)

**Goal:** Scaffold the repo so every later phase has a consistent home for code and data.

### Tasks

#### 0.1 Initialize repository

```bash
mkdir secondself && cd secondself
git init
```

#### 0.2 Create folder structure

```
secondself/
├── raw/
├── wiki/
│   ├── Projects/
│   ├── Areas/
│   ├── Resources/
│   └── Archives/
├── metadata/
│   └── embeddings/
├── static/
└── .streamlit/
```

- [ ] Create all directories above
- [ ] Add `.gitkeep` in empty dirs if needed for Git tracking

#### 0.3 Create `requirements.txt`

```
streamlit>=1.28
groq>=0.4
sentence-transformers>=2.2
numpy>=1.24
scikit-learn>=1.3
python-frontmatter>=1.0
python-dotenv>=1.0
requests>=2.31
pypdf>=3.0
```

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
```

#### 0.4 Create `config.py`

Centralize paths and tunables (from `architecture.md` §9):

- [ ] `RAW_DIR`, `WIKI_DIR`, `METADATA_DIR`, `GRAPH_PATH`
- [ ] `SIMILARITY_THRESHOLD = 0.75`
- [ ] `RAG_TOP_K = 5`, `RAG_MIN_SCORE = 0.5`
- [ ] `EMBEDDING_MODEL = "all-MiniLM-L6-v2"`
- [ ] `LLM_MODEL` (Groq model name)
- [ ] `PARA_CATEGORIES = ["Projects", "Areas", "Resources", "Archives"]`

#### 0.5 Create `models.py`

Shared dataclasses:

- [ ] `CaptureMeta` — id, timestamp, type, source, content_hash
- [ ] `ClassificationResult` — para_category, tags, summary, title
- [ ] `GraphNode`, `GraphEdge`
- [ ] `AskResult`, `SourceNote`

#### 0.6 Environment & Git ignore

- [ ] Create `.env.example` with `GROQ_API_KEY=your_key_here`
- [ ] Create `.gitignore`: `.env`, `.venv/`, `__pycache__/`, `metadata/embeddings/*.npy`
- [ ] Create `.streamlit/config.toml` (theme, wide layout)

### Phase 0 Exit Criteria

- [ ] `pip install -r requirements.txt` succeeds
- [ ] All folders exist
- [ ] `config.py` and `models.py` import without errors

---

## Phase 1 — The Archivist: Capture Pipeline (Week 1)

**Goal:** One command captures any note, link, or file into `raw/` with timestamp + unique ID.

**Badge:** 🏅 The Archivist

### 1.1 Implement `capture.py`

#### Core helpers

| Function | Responsibility |
|----------|----------------|
| `_generate_id()` | Return `{YYYYMMDD_HHMMSS}_{6-char-uuid}` |
| `_save_capture(type, content, original_path=None)` | Write folder under `raw/{id}/` |
| `capture_note(text)` | Save text note |
| `capture_link(url)` | Save URL (+ optional title fetch via `requests`) |
| `capture_file(path)` | Copy file into raw folder |

#### Storage layout per capture

```
raw/{capture_id}/
├── meta.json       # id, timestamp, type, source, content_hash
├── content.txt     # note text or link URL
└── original.{ext}  # only for file captures
```

#### CLI interface (`argparse`)

```bash
# Text note
python capture.py "Remember to review embeddings paper"

# Link
python capture.py --link https://example.com/article

# File
python capture.py --file C:\Users\you\Documents\notes.pdf
```

- [ ] Implement all three capture modes
- [ ] Print capture ID on success
- [ ] Exit code 1 on invalid file path or empty input
- [ ] Compute SHA-256 content hash in `meta.json`

### 1.2 Test with real data

Capture **10+ real items** from your scattered information — not dummy/test strings:

| # | Type | Example source |
|---|------|----------------|
| 1–3 | Notes | Ideas from phone, sticky notes, half-written thoughts |
| 4–6 | Links | Unread bookmarks, saved articles |
| 7–10+ | Files | PDFs, docs, screenshots you never filed |

```bash
python capture.py "My idea for the RAG pipeline..."
python capture.py --link https://...
python capture.py --file ./some-document.pdf
```

- [ ] Verify each capture has unique ID and ISO timestamp
- [ ] Manually inspect `raw/` folders — content intact, files copied

### 1.3 Phase 1 Deliverables

| Artifact | Status |
|----------|--------|
| `capture.py` | Working CLI |
| `raw/` with 10+ real captures | Populated |
| `wiki/` folder | Exists (empty, ready for Phase 2) |

### Phase 1 Acceptance Criteria

- [ ] `raw/` and `wiki/` folder structure exists
- [ ] One command captures a note, a link, AND a file
- [ ] Every capture has a timestamp + unique ID
- [ ] 10+ real items captured

### Phase 1 → Phase 2 Handoff

**Input for Phase 2:** All items in `raw/` — unprocessed, immutable.  
**Do not** modify raw captures after Phase 1; classification reads from them.

---

## Phase 2 — The Librarian: Self-Organizing Wiki (Week 2)

**Goal:** Auto-classify raw captures with PARA + auto-link related notes via embeddings.

**Badge:** 🏅 The Librarian

**Dependencies:** Groq API key in `.env`, Phase 1 `raw/` populated.

### 2.1 Auto-Classify — `classify.py`

#### Flow

1. List all folders in `raw/`
2. Skip captures that already have a matching note in `wiki/` (idempotent)
3. Read capture content from `raw/{id}/`
4. Send to Groq LLM with structured JSON prompt
5. Write markdown to `wiki/{PARA}/{id}.md`
6. Update `wiki/_index.json`

#### LLM prompt output contract

```json
{
  "para_category": "Resources",
  "tags": ["python", "rag"],
  "summary": "One-line description",
  "title": "Suggested note title"
}
```

#### Wiki note template

```markdown
---
id: {capture_id}
para_category: {category}
tags: [{tags}]
summary: "{summary}"
created: {timestamp}
links: []
raw_ref: raw/{capture_id}
---

# {title}

{original or lightly cleaned content}
```

#### Implementation checklist

- [ ] Load `GROQ_API_KEY` from `.env` via `python-dotenv`
- [ ] Implement `classify_capture(capture_id) -> ClassificationResult`
- [ ] Implement `classify_all_unprocessed()` batch runner
- [ ] Retry LLM call up to 3× on failure; log errors to `metadata/errors.log`
- [ ] Validate `para_category` is one of PARA categories before writing
- [ ] Optional: extract text from PDFs in file captures using `pypdf`

```bash
python classify.py              # classify all unprocessed
python classify.py --id {id}    # classify single capture
```

### 2.2 Auto-Link — `link.py`

#### Flow

1. For each wiki note without an embedding in `metadata/embeddings/`:
   - Build embed text: `title + summary + first ~500 tokens of body`
   - Compute embedding with `sentence-transformers` (`all-MiniLM-L6-v2`)
   - Save to `metadata/embeddings/{note_id}.npy`
2. Compare new note against all existing embeddings (cosine similarity)
3. If similarity ≥ `SIMILARITY_THRESHOLD` (0.75):
   - Append `[[other_note_id]]` to both notes' body
   - Update `links` in frontmatter
   - Record edge in `metadata/links.json`

#### Implementation checklist

- [ ] Implement `embed_note(note_id) -> np.ndarray`
- [ ] Implement `find_similar_notes(note_id, threshold) -> list[tuple[id, score]]`
- [ ] Implement `insert_bidirectional_link(id_a, id_b)`
- [ ] Implement `link_all_notes()` batch runner
- [ ] Skip self-links; deduplicate existing links

```bash
python link.py                  # link all notes
python link.py --id {id}        # link single new note
```

### 2.3 Optional orchestrator — `pipeline.py`

```python
def run_full_pipeline():
    classify_all_unprocessed()
    link_all_notes()
```

- [ ] Wire classify → link for one-command processing

### 2.4 Test with real data

- [ ] Capture 5+ **additional** real items (total 15+ across project)
- [ ] Run `python classify.py` on all raw captures
- [ ] Run `python link.py` on all wiki notes
- [ ] Inspect `wiki/` — notes filed under correct PARA folders
- [ ] Verify at least 2–3 semantic auto-links appeared without manual tagging

### Phase 2 Deliverables

| Artifact | Status |
|----------|--------|
| `classify.py` | PARA + tags + summary |
| `link.py` | Embeddings + auto-links |
| `wiki/` with 15+ organized notes | Linked markdown files |
| `metadata/embeddings/` | Per-note vectors |
| `metadata/links.json` | Edge registry |

### Phase 2 Acceptance Criteria

- [ ] Any raw capture → category + tags + summary automatically
- [ ] PARA categorization working
- [ ] Embeddings computed per note
- [ ] Related notes auto-linked (no manual tagging)
- [ ] Runs on 15+ real items → organized `wiki/`

### Phase 2 → Phase 3 Handoff

**Input for Phase 3:** Populated `wiki/` with frontmatter, wikilinks, and `metadata/links.json`.

---

## Phase 3 — The Cartographer: Living Brain Graph (Week 3)

**Goal:** Convert the wiki into an interactive force-directed graph built from your real notes.

**Badge:** 🏅 The Cartographer

### 3.1 Graph data model — `build_graph.py`

#### Flow

1. Glob all `wiki/**/*.md` (exclude `_index.json`)
2. Parse YAML frontmatter + body with `python-frontmatter`
3. Extract explicit links from frontmatter `links` field
4. Parse `[[wikilink]]` patterns from body
5. Merge semantic edges from `metadata/links.json`
6. Build in-memory nodes + edges
7. Export to `graph.json`

#### Node schema

```json
{
  "id": "...",
  "label": "note title",
  "category": "Resources",
  "tags": ["..."],
  "summary": "...",
  "path": "wiki/Resources/{id}.md",
  "content_preview": "first 200 chars..."
}
```

#### Edge schema

```json
{
  "source": "note_id_a",
  "target": "note_id_b",
  "weight": 0.87,
  "type": "semantic | explicit"
}
```

#### Implementation checklist

- [ ] Implement `load_wiki_notes() -> list[GraphNode]`
- [ ] Implement `extract_edges(notes) -> list[GraphEdge]`
- [ ] Handle orphan wikilinks gracefully (log warning, skip edge)
- [ ] Implement `export_graph(path="graph.json")`
- [ ] Color/size metadata included for vis-network styling

```bash
python build_graph.py
# → writes graph.json
```

### 3.2 Interactive graph — `static/graph.html` + `static/graph.js`

#### Technology

- **Library:** vis-network (CDN or local)
- **Layout:** Force-directed (Barnes-Hut physics)
- **Data source:** `graph.json` loaded via fetch or injected JSON

#### Features

| Feature | Implementation |
|---------|----------------|
| Nodes as notes | One node per wiki note |
| Edges as links | Lines between related notes |
| PARA colors | Projects=blue, Areas=green, Resources=orange, Archives=gray |
| Node size | Scale by link count |
| Hover popup | Show summary + content preview |
| Drag + zoom | vis-network defaults |
| Pulse effect | CSS animation on nodes added in last 7 days |
| Click | Highlight neighbor subgraph |

#### Implementation checklist

- [ ] Create standalone `static/graph.html` that loads `graph.json`
- [ ] Verify graph renders correctly opening HTML in browser locally
- [ ] Test hover, drag, zoom with your real 15+ notes
- [ ] Confirm graph reflects auto-links from Phase 2

### 3.3 Local integration test (pre-Streamlit)

- [ ] Run full chain: `classify.py` → `link.py` → `build_graph.py` → open graph HTML
- [ ] Graph shows meaningful clusters from your actual knowledge

### Phase 3 Deliverables

| Artifact | Status |
|----------|--------|
| `build_graph.py` | JSON exporter |
| `graph.json` | Nodes + edges from real wiki |
| `static/graph.html` + `static/graph.js` | Interactive viewer |

### Phase 3 Acceptance Criteria

- [ ] Script builds nodes + edges from notes and exports clean JSON
- [ ] Interactive force-directed graph renders from that JSON
- [ ] Hover reveals note content
- [ ] Drag + zoom work
- [ ] Built from your real notes, not dummy data

### Phase 3 → Phase 4 Handoff

**Input for Phase 4:** `graph.json`, working graph HTML component, `wiki/` + `metadata/embeddings/` for RAG.

---

## Phase 4 — The Oracle: Ask Anything + Deploy (Week 4)

**Goal:** RAG Q&A over your notes, unified Streamlit app, live public URL.

**Badge:** 🏅 The Oracle

### 4.1 Natural language search — `ask.py`

#### `ask(question: str) -> AskResult` flow

1. Embed the question with same model as notes (`all-MiniLM-L6-v2`)
2. Load all note embeddings from `metadata/embeddings/`
3. Cosine similarity → top-k notes (default k=5, min score=0.5)
4. Load full note content from `wiki/` for retrieved IDs
5. Build RAG prompt with context snippets (max ~3000 tokens)
6. Call Groq LLM to synthesize answer
7. Return answer + source citations + relevance scores

#### RAG prompt template

```
You are SecondSelf, answering from the user's personal knowledge base.

Context (retrieved notes):
---
[Note {id}: {title}]
{snippet}
---
...

Question: {question}

Answer using ONLY the context above. Cite note IDs.
If insufficient context, say you don't have enough information.
```

#### Implementation checklist

- [ ] Implement `retrieve(question, top_k, min_score) -> list[SourceNote]`
- [ ] Implement `synthesize_answer(question, sources) -> str`
- [ ] Implement public `ask(question) -> AskResult`
- [ ] Handle empty retrieval gracefully
- [ ] CLI test mode: `python ask.py "What did I save about embeddings?"`

#### Test questions (use your own notes)

Write 5+ questions you can verify answers for:

- [ ] Question answerable from a single note
- [ ] Question requiring info from 2+ linked notes
- [ ] Question with no relevant notes (should say "not enough info")
- [ ] Question about a captured link topic
- [ ] Question about a file/PDF you captured

### 4.2 Streamlit app — `app.py`

#### Layout

```
┌─────────────────────────────────────────────────────────┐
│  SecondSelf — Your Self-Organizing Brain                │
├─────────────────────────────────────────────────────────┤
│  [ Ask anything about your notes...          ] [ Ask ]  │
├──────────────────────────┬──────────────────────────────┤
│   Interactive Graph      │   Answer Panel               │
│   (vis-network via       │   - Synthesized answer       │
│    st.components.v1.html)│   - Source notes + scores    │
├──────────────────────────┴──────────────────────────────┤
│  Sidebar: Capture | Run Pipeline | Rebuild Graph        │
└─────────────────────────────────────────────────────────┘
```

#### Pages / sidebar sections

1. **Brain (main)** — graph + ask search bar
2. **Capture** — text input, link input, file upload → calls capture logic
3. **Pipeline** — buttons: Classify → Link → Rebuild Graph

#### Implementation checklist

- [ ] Embed graph via `st.components.v1.html()` loading vis-network + `graph.json`
- [ ] Ask bar calls `ask()` and displays answer + sources
- [ ] Sidebar capture form writes to `raw/` (reuse `capture.py` functions)
- [ ] Pipeline buttons call `classify_all_unprocessed()`, `link_all_notes()`, `build_graph()`
- [ ] Cache embeddings model load with `@st.cache_resource`
- [ ] Show friendly error if `GROQ_API_KEY` missing

```bash
streamlit run app.py
```

### 4.3 Deployment — Streamlit Cloud

#### Pre-deploy checklist

- [ ] Push repo to GitHub
- [ ] Ensure `.env` is **not** committed; `.env.example` is
- [ ] Commit `graph.json` (or document rebuild step in README)
- [ ] For public demo: use sanitized wiki or demo dataset (not private notes)
- [ ] `requirements.txt` complete and pinned if needed

#### Deploy steps

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Connect GitHub repo
3. Set main file: `app.py`
4. Add secret: `GROQ_API_KEY = your_key`
5. Deploy → copy public URL

#### Post-deploy verification

- [ ] Public URL loads without errors
- [ ] Graph renders with nodes and edges
- [ ] Ask bar returns synthesized answer from your notes
- [ ] Sources/citations displayed correctly

### 4.4 Documentation — `README.md`

- [ ] Project description + live demo URL
- [ ] Setup: clone, venv, `pip install`, `.env` config
- [ ] Usage: capture, classify, link, graph, ask commands
- [ ] Architecture diagram or link to `architecture.md`
- [ ] Screenshots of graph + ask UI

### Phase 4 Deliverables

| Artifact | Status |
|----------|--------|
| `ask.py` | RAG Q&A function |
| `app.py` | Unified Streamlit UI |
| Public URL | Live deployment |
| `README.md` | Setup + usage docs |
| GitHub repo | Public, clean history |

### Phase 4 Acceptance Criteria

- [ ] `ask()` returns answers synthesized from your own notes (retrieval + LLM)
- [ ] One Streamlit app contains both the graph and the search bar
- [ ] Deployed live with a public URL
- [ ] Full pipeline works end to end in the deployed app

---

## Final Project Checklist

All four weekly milestones + project-wide deliverables:

### Weekly badges

- [ ] 🏅 The Archivist — Capture Pipeline
- [ ] 🏅 The Librarian — Self-Organizing Wiki
- [ ] 🏅 The Cartographer — Living Brain
- [ ] 🏅 The Oracle — SecondSelf deployed

### End-to-end verification

Run this sequence on the **deployed app** (or locally before deploy):

```
1. Capture a new note via app sidebar
2. Click "Run Pipeline" (classify → link → rebuild graph)
3. Confirm new node appears in graph
4. Ask a question about the new note
5. Verify answer cites the correct note ID
```

- [ ] Public GitHub repo with clean README + setup instructions
- [ ] Live deployed URL — graph + ask both working
- [ ] End-to-end flow verified: capture → classify → link → graph → ask
- [ ] All 4 weekly milestones complete

---

## Suggested Timeline

| Day | Focus | Output |
|-----|-------|--------|
| **Week 1** | | |
| Day 1 | Phase 0 scaffold + `config.py` / `models.py` | Repo ready |
| Day 2–3 | `capture.py` implementation | CLI working |
| Day 4–5 | Capture 10+ real items, verify raw/ | 🏅 Archivist |
| **Week 2** | | |
| Day 1–2 | `classify.py` + Groq integration | PARA filing |
| Day 3–4 | `link.py` + embeddings | Auto-links |
| Day 5 | Run on 15+ items, tune threshold | 🏅 Librarian |
| **Week 3** | | |
| Day 1–2 | `build_graph.py` → `graph.json` | Graph data |
| Day 3–5 | vis-network HTML + polish | 🏅 Cartographer |
| **Week 4** | | |
| Day 1–2 | `ask.py` RAG pipeline | Q&A working |
| Day 3 | `app.py` Streamlit UI | Unified app |
| Day 4 | Deploy to Streamlit Cloud | Public URL |
| Day 5 | README, E2E test, GitHub push | 🏅 Oracle |

---

## File Creation Order (Quick Reference)

Build in this exact order — each file depends on the previous phases:

```
1.  config.py
2.  models.py
3.  requirements.txt
4.  capture.py          ← Phase 1 ship
5.  classify.py          ← Phase 2.1
6.  link.py              ← Phase 2.2
7.  pipeline.py          ← optional
8.  build_graph.py       ← Phase 3.1
9.  static/graph.html    ← Phase 3.2
10. ask.py               ← Phase 4.1
11. app.py               ← Phase 4.2
12. README.md            ← Phase 4
```

---

## Troubleshooting Guide

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Groq 401 error | Missing/invalid API key | Check `.env` and Streamlit secrets |
| No auto-links | Threshold too high or too few notes | Lower `SIMILARITY_THRESHOLD` to 0.65; add more related notes |
| Empty graph | `build_graph.py` not run or empty wiki | Run classify + link first, then rebuild |
| Ask returns generic answer | Retrieval found no notes | Check embeddings exist; lower `RAG_MIN_SCORE` |
| vis-network blank in Streamlit | JSON not injected / path wrong | Embed graph data inline in HTML component |
| PDF capture has no text | Binary file not parsed | Add `pypdf` extraction in `classify.py` |
| Duplicate wiki notes | classify run twice without idempotency | Skip if `wiki/{PARA}/{id}.md` already exists |

---

## Related Documents

- `Problem_statement.md` — weekly problems, acceptance criteria, badges
- `architecture.md` — system design, schemas, tech stack, deployment architecture
