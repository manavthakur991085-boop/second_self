# SecondSelf — Your Self-Organizing Brain

A personal knowledge management system that captures, classifies, links, visualizes, and answers questions about your notes. Built with RAG (Retrieval-Augmented Generation) and semantic embeddings.

```
capture → classify → link → visualize → ask
```

## 🎯 Vision

Transform scattered information into a living, interconnected knowledge base. SecondSelf uses AI to automatically organize your notes with bidirectional linking, semantic clustering, and natural language Q&A.

## 🏗️ Architecture

```mermaid
flowchart LR
    Capture["📝 Capture<br/>(notes, links, files)"]
    Classify["🏷️ Classify<br/>(PARA + tags)"]
    Link["🔗 Link<br/>(embeddings)"]
    Graph["🧠 Graph<br/>(vis-network)"]
    Ask["❓ Ask<br/>(RAG Q&A)"]
    
    Capture --> Classify
    Classify --> Link
    Link --> Graph
    Link --> Ask
    Graph --> Ask
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Git
- Groq API key (for Phase 2+): https://console.groq.com

### Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/secondself.git
   cd secondself
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

## 📦 Phases & Status

| Phase | Codename | Status | Output |
|-------|----------|--------|--------|
| 0 | Foundation | ✅ Complete | Repo structure, config, shared models |
| 1 | The Archivist | ✅ Complete | `capture.py` + 29 test captures in `raw/` |
| 2 | The Librarian | 🔄 In Progress | `classify.py`, `link.py` (PARA, embeddings, auto-links) |
| 3 | The Cartographer | ⏳ Planned | `build_graph.py`, interactive vis-network graph |
| 4 | The Oracle | ⏳ Planned | `ask.py`, Streamlit app, deployment to cloud |

**Badges Earned:**
- 🏅 The Archivist (Phase 1)

## 💾 Usage

### Capture Items

```bash
# Text note
python capture.py "Your note content here"

# URL link
python capture.py --link https://example.com/article

# File (PDF, image, document)
python capture.py --file document.pdf
```

Each capture gets a unique immutable ID and stored in `raw/{capture_id}/` with:
- `meta.json` — metadata (timestamp, type, content hash)
- `content.txt` — textual content
- `original.*` — original file (for file captures)

### Classify Captures (Phase 2)

```bash
# Classify all unprocessed captures
python classify.py

# Classify specific capture
python classify.py --id 20260816_144334_2673c1
```

Creates markdown notes in `wiki/{PARA_Category}/` with:
- PARA categorization (Projects, Areas, Resources, Archives)
- Auto-generated tags
- One-line summary
- Wikilinks to related notes

### Link & Embed (Phase 2)

```bash
# Generate embeddings and find semantic links
python link.py
```

- Computes embeddings for each note
- Finds similar notes (threshold: 0.75 cosine similarity)
- Creates bidirectional wikilinks
- Records edge relationships in `metadata/links.json`

### Visualize Knowledge Graph (Phase 3)

```bash
# Build graph from wiki notes
python build_graph.py

# Open in browser
start static/graph.html
```

Interactive force-directed graph with:
- Nodes = notes
- Edges = semantic + explicit links
- Colors = PARA categories
- Hover = content preview
- Drag/zoom = navigation

### Ask Questions (Phase 4)

```bash
# Question answering via RAG
python ask.py "What did I save about embeddings?"
```

Returns:
- Synthesized answer from your notes
- Source citations with relevance scores
- Links to related notes

### Full Pipeline

```bash
# One command: capture → classify → link → graph
python pipeline.py
```

## 🗂️ Project Structure

```
secondself/
├── raw/                          # Immutable captures (Phase 1)
│   └── {id}/
│       ├── meta.json
│       ├── content.txt
│       └── original.*
├── wiki/                         # Organized knowledge base (Phase 2)
│   ├── Projects/
│   ├── Areas/
│   ├── Resources/
│   ├── Archives/
│   ├── _index.json
├── metadata/                     # Generated artifacts
│   ├── embeddings/              # Per-note vectors (Phase 2)
│   └── links.json               # Edges registry (Phase 2)
├── static/                       # Frontend assets (Phase 3)
│   ├── graph.html
│   └── graph.js
├── capture.py                   # Phase 1: Capture CLI
├── classify.py                  # Phase 2: Auto-classify
├── link.py                      # Phase 2: Semantic linking
├── build_graph.py               # Phase 3: Graph export
├── ask.py                       # Phase 4: Q&A engine
├── app.py                       # Phase 4: Streamlit UI
├── config.py                    # Global config & paths
├── models.py                    # Shared dataclasses
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
├── .gitignore                   # Git ignore rules
├── .streamlit/config.toml       # Streamlit theme
└── README.md                    # This file
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
SIMILARITY_THRESHOLD = 0.75      # For semantic linking
RAG_TOP_K = 5                    # Number of retrieved notes
RAG_MIN_SCORE = 0.5              # Minimum retrieval score
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
LLM_MODEL = "llama-3.1-8b-instant"  # via Groq
PARA_CATEGORIES = ["Projects", "Areas", "Resources", "Archives"]
```

## 🚀 Deployment

### Streamlit Cloud (Phase 4)

1. Push code to GitHub
2. Go to https://share.streamlit.io
3. Click "New app"
4. Select this repo + `app.py`
5. Add secret: `GROQ_API_KEY`
6. Deploy → get public URL

## 🧠 Design Principles

| Principle | Implementation |
|-----------|-----------------|
| **Capture-first** | Raw captures immutable; never modified |
| **Progressive enrichment** | raw → wiki → graph → RAG |
| **Local-first** | Embeddings compute locally (free) |
| **Pipeline over monolith** | Each phase independent, idempotent |
| **Human-readable storage** | Markdown files as source of truth |

## 🐛 Known Limitations & Edge Cases

See [edge-case.md](edge-case.md) for:
- Input validation edge cases
- Handling malformed/missing data
- Idempotence & re-run safety
- API failure recovery
- Data integrity guarantees

## 📚 Related Documents

- [Problem_statement.md](Problem_statement.md) — Initial project brief
- [architecture.md](architecture.md) — Detailed system design
- [implementation-plan.md](implementation-plan.md) — Weekly build plan
- [edge-case.md](edge-case.md) — Corner cases & recovery
- [GITHUB_SETUP.md](GITHUB_SETUP.md) — Initial GitHub setup guide

## 🛠️ Tech Stack

- **Language:** Python 3.11+
- **LLM:** Groq (free API with llama-3.1)
- **Embeddings:** sentence-transformers (local)
- **Graph:** vis-network (browser)
- **UI:** Streamlit
- **Storage:** Markdown + JSON
- **Search:** Cosine similarity (scikit-learn)

## 📝 License

MIT License — feel free to fork and adapt!

## 🤝 Contributing

This is a personal project, but feel free to:
- Open issues for bugs
- Suggest improvements
- Fork and experiment

---

**Current Status:** Phase 1 Complete ✅  
**Next:** Phase 2 Classification & Linking  
**ETA to Full Deployment:** ~3 weeks (4 phases)
