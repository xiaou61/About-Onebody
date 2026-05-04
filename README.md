# About Her

Long-term memory system for building multiple persona agents from imported personal data.

## Model/RAG configuration

The backend runs in local fallback mode by default so tests and offline demos stay deterministic.
For a model-backed RAG path, install dependencies and configure:

```powershell
$env:AI_PROVIDER="openai"
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_RESPONSE_MODEL="gpt-4o-mini"
$env:OPENAI_EMBEDDING_MODEL="text-embedding-3-small"
$env:MODEL_EXTRACTION_ENABLED="true"
$env:MODEL_RETRIEVAL_PLANNING_ENABLED="true"
$env:RAG_MEMORY_LIMIT="8"
$env:RAG_EVIDENCE_LIMIT_PER_MEMORY="2"
$env:RAG_SOURCE_CHUNK_LIMIT="4"
$env:RAG_SOURCE_CHUNK_SCAN_LIMIT="200"
$env:RAG_SOURCE_CHUNK_CANDIDATE_MULTIPLIER="12"
```

With those variables set:

- chat replies use the configured OpenAI Responses model;
- import ingestion can use structured model extraction before falling back to local rules;
- retrieval can use model query planning to create semantic queries, keywords, and expanded query variants;
- memory recall uses cached embeddings for semantic ranking, then merges with database lexical recall.
- imported raw source chunks are pre-indexed into the source chunk vector backend, then used as evidence-level RAG context.

Embeddings are persisted in the `memory_embeddings` table by model and memory summary hash, so
restarts can rebuild the in-process index without recomputing unchanged vectors.

Use `GET /api/agents/{agent_id}/rag-preview?query=...` to inspect which durable memories
and raw source chunks are recalled for a query before they are assembled into the chat prompt.

The vector index defaults to an in-process local backend for development. To use Qdrant:

```powershell
$env:VECTOR_BACKEND="qdrant"
$env:QDRANT_URL="http://localhost:6333"
$env:QDRANT_API_KEY=""
$env:QDRANT_COLLECTION="about_onebody_memories"
$env:QDRANT_SOURCE_CHUNK_COLLECTION="about_onebody_source_chunks"
```
