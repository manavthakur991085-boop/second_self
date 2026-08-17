from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw"
WIKI_DIR = BASE_DIR / "wiki"
METADATA_DIR = BASE_DIR / "metadata"
EMBEDDINGS_DIR = METADATA_DIR / "embeddings"
GRAPH_PATH = BASE_DIR / "graph.json"
ERROR_LOG_PATH = METADATA_DIR / "errors.log"
WIKI_INDEX_PATH = WIKI_DIR / "_index.json"

SIMILARITY_THRESHOLD = 0.75
RAG_TOP_K = 5
RAG_MIN_SCORE = 0.5
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
LLM_MODEL = "llama-3.1-8b-instant"
PARA_CATEGORIES = ["Projects", "Areas", "Resources", "Archives"]
