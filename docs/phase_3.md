# Phase 3 — Persistent AI Memory Architecture

## Overview
Phase 3 transforms the agent from temporary chatbot memory into a **persistent evolving semantic knowledge system**. Every interaction becomes a structured markdown document, embedded into a vector store for semantic retrieval, and synced to cloud storage.

## Components Built

### Memory Document Schemas (`memory/schemas.py`)
- `MemoryDocument` — structured knowledge unit with title, query, reasoning, response, insights
- `MemoryMetadata` — timestamp, session, tags, importance, persona, model, memory type
- `to_markdown()` — renders any memory as a structured markdown file
- `get_searchable_text()` — combines fields for embedding generation

### Memory Processor (`memory/processor.py`)
- Converts raw interactions into `MemoryDocument` instances
- **Tag extraction** — 22 keyword patterns mapped to tags (ML, DL, NLP, RAG, Python, etc.)
- **Topic extraction** — stopword filtering to identify main subject
- **Insight extraction** — signal-based sentence detection (important, key, because, etc.)
- **Importance scoring** — 5-factor formula:
  - Confidence contribution (30%)
  - Response quality/length (20%)
  - Tag richness (20%)
  - Query complexity (15%)
  - Conceptual keyword boost (15%)
- **Category classification** — auto-routes to: sessions, projects, research, coding, reasoning, reflections, summaries, archives
- **Persistent storage** — saves markdown files to `data/memory/documents/<category>/`
- **Document indexing** — maintains a JSON index for fast lookups

### Embedding Engine (`memory/embeddings.py`)
- Abstract `BaseEmbeddingProvider` interface
- **OllamaEmbeddingProvider** — local embeddings via `nomic-embed-text` (768d)
- **OpenAIEmbeddingProvider** — cloud embeddings via `text-embedding-3-small` (1536d)
- **TFIDFEmbeddingProvider** — zero-dependency fallback using hash-based TF-IDF (256d)
- `cosine_similarity()` — vector comparison utility
- `EmbeddingEngine` — unified interface with auto-provider selection (Ollama → OpenAI → TF-IDF)

### Vector Store (`memory/vectorstore.py`)
- Abstract `BaseVectorStore` interface
- **JSONVectorStore** — brute-force cosine search, JSON-backed, zero dependencies, good for ≤10K docs
- **ChromaVectorStore** — HNSW-indexed, persistent, production-grade (requires `pip install chromadb`)
- `create_vector_store()` — factory with auto-selection (tries ChromaDB, falls back to JSON)

### Semantic Retrieval (`memory/retrieval.py`)
- **Multi-factor ranking formula:**
  ```
  final_score = semantic_similarity × 0.6
              + importance_score × 0.2
              + recency_score × 0.2
  ```
- Recency scoring: exponential decay (full score at 0h, half at 24h, ~0.1 at 7 days)
- `retrieve()` — ranked results with score breakdown
- `build_context()` — formats retrieved memories as LLM-injectable context
- `index_document()` / `index_batch()` — add documents to vector store

### Memory Compression (`memory/compression.py`)
- **Tag-based grouping** — clusters related memories by primary tag
- **Importance decay** — old, rarely-accessed memories lose importance over time
- **LLM-powered compression** — generates prompts for summarizing groups of related memories
- **Compressed documents** — creates high-value semantic knowledge from merged memories

### Google Drive Sync (`memory/gdrive.py`)
- Abstract `BaseCloudSync` interface
- **LocalSync** — filesystem mirror to `data/memory/sync/` (default, always available)
- **GoogleDriveSync** — service account auth, upload to shared Drive folder
- **MemorySyncManager** — auto-detects backend, maintains sync log with timestamps

## Data Flow (Per Query)

```
User Query → Agent processes → Response generated
  │
  ├── MemoryProcessor
  │     → Extract tags, topic, insights
  │     → Calculate importance score
  │     → Classify category
  │     → Save markdown to data/memory/documents/<category>/<id>.md
  │
  ├── EmbeddingEngine
  │     → Generate vector from searchable text
  │
  ├── VectorStore
  │     → Index embedding with metadata
  │
  └── SyncManager
        → Upload markdown to Google Drive (or local mirror)
```

## New CLI Commands

| Command | Description |
|---------|-------------|
| `recall <query>` | Semantic search across all past memories |
| `knowledge` | Show memory stats (documents, vectors, embedding provider) |

## Configuration (`app/config.py`)

```python
VECTOR_STORE_BACKEND = "auto"   # auto, json, chromadb
EMBEDDING_PROVIDER = "auto"     # auto, ollama, openai, tfidf
SEMANTIC_WEIGHT = 0.6           # Retrieval ranking weights
IMPORTANCE_WEIGHT = 0.2
RECENCY_WEIGHT = 0.2
MEMORY_DECAY_RATE = 0.05        # Importance loss per day
MEMORY_AUTO_INDEX = True        # Auto-index every interaction
```

## Tests Added

18 new tests in `tests/test_phase3_memory.py`:

| Test Class | Tests | Covers |
|------------|-------|--------|
| TestMemorySchemas | 3 | Document creation, markdown rendering, searchable text |
| TestMemoryProcessor | 3 | Interaction processing, tag extraction, importance scoring |
| TestEmbeddings | 4 | TF-IDF vectors, similarity ordering, engine fallback, batch |
| TestVectorStore | 3 | Add/search, delete, persistence across reloads |
| TestSemanticRetriever | 2 | Index + ranked retrieval, context building |
| TestMemoryCompressor | 3 | Tag grouping, decay application, compressed documents |

## Files Created

| File | Size | Purpose |
|------|------|---------|
| `app/memory/schemas.py` | 3.5KB | Document + metadata Pydantic models |
| `app/memory/processor.py` | 11KB | Interaction → document pipeline |
| `app/memory/embeddings.py` | 7KB | Multi-provider embedding engine |
| `app/memory/vectorstore.py` | 6KB | JSON + ChromaDB vector stores |
| `app/memory/retrieval.py` | 5KB | Semantic retrieval with ranking |
| `app/memory/compression.py` | 4.5KB | Memory summarization + decay |
| `app/memory/gdrive.py` | 5.5KB | Cloud sync interface |
| `tests/test_phase3_memory.py` | 5.5KB | 18 test cases |
