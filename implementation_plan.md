# EDI Hub+ Q&A System MVP

This document outlines the architecture and implementation plan for the EDI Hub+ Resource Centre Q&A system.

## Goal
Build a local MVP of a Q&A system that supports:
1. **Metadata Discovery Mode**: Precise filtering based on structured metadata.
2. **Content Q&A Mode (RAG)**: Retrieval-augmented generation for answering specific questions based on resource content.

## Architecture & Stack

- **Backend**: FastAPI (Python)
- **Frontend**: Streamlit (for fast MVP UI)
- **Data Storage**: Local JSON for metadata. Local FAISS index for embeddings.
- **Ingestion Tools**: `BeautifulSoup` for HTML parsing, `trafilatura` for page text extraction, `pypdf` for PDF text extraction.
- **Embeddings & LLM**: Local Ollama Docker container running `llama3.2` for generation and `nomic-embed-text` for embeddings. This eliminates the need for OpenAI API keys and runs completely free locally.

> [!NOTE]
> We are using the Ollama Docker container (`ollama/ollama`) and have pulled the necessary models (`llama3.2` and `nomic-embed-text`). Our FastAPI backend and ingestion script will communicate with Ollama via its REST API at `http://localhost:11434`.

## Phased Implementation

### Phase 1: Ingestion & Parsing (`scripts/ingest.py`)
- Parse the EDI Hub+ staging URL to extract resource metadata (Title, Author, Format, Type, Theme, Characteristics, Sector, Readiness, Links).
- Download and cache target resource pages.
- Extract main text using `trafilatura` for HTML and `pypdf` for PDFs.
- Chunk the text (e.g., ~1000 tokens) with overlaps.
- Generate embeddings for each chunk and save to a local vector index `data/vector_index.faiss` and metadata registry (`data/resources.json` + `data/chunks.json`).

### Phase 2: Backend API (`src/main.py`)
- **GET `/resources`**: Return all resources.
- **POST `/search`**: Accept metadata filters and keyword, return matching resources.
- **POST `/ask`**: The main routing endpoint.
  - Determines if the query is a metadata query ("find resources about X") or a RAG query ("what does the report say about Y?").
  - **Metadata Route**: Filters the `resources.json` catalog and returns the list with explanations.
  - **RAG Route**: Converts query to embedding -> searches FAISS -> passes top K chunks to LLM to formulate an answer with citations.

### Phase 3: Frontend UI (`src/app.py`)
- A Streamlit app containing:
  - Sidebar filters for manual metadata search.
  - A chat/Q&A interface in the main panel.
  - A toggle to explicitly choose between 'Auto', 'Metadata', and 'RAG' modes.
  - Display areas for LLM answers, citations (with hyperlinks), and recommended matching resources.
  
### Phase 4: Safeguards & Evaluation (`scripts/evaluate.py`)
- Implement strict system prompts for the LLM to refuse answering if evidence is missing, include safety/EDI disclaimers, and avoid bias.
- Create an evaluation script testing ~10 queries to verify precision@k for metadata and citation presence for RAG responses.

## Open Questions

> [!IMPORTANT]
> 1. **Data Source Access**: The staging site is built dynamically with Elementor/JetEngine. I will attempt to reverse-engineer the `admin-ajax.php` endpoint to grab the raw metadata directly. Alternatively, I can use a standard web scraper. Which do you prefer?
> 2. **LLM Choice**: We will use local Ollama running `llama3.2` for text generation and `nomic-embed-text` for embeddings.

## User Review Required

Does this plan accurately reflect your expectations for the MVP? Once approved, I will begin by initializing the project structure, setting up dependencies (`requirements.txt`), and writing the extraction script.
