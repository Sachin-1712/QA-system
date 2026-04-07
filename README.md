# EDI Hub+ Resource Q&A System

A functional Minimum Viable Product (MVP) of a Q&A system for the EDI Hub+ Resource Centre. This project helps users discover EDI resources, case studies, and toolkits via structured metadata filtering and AI-powered Content RAG (Retrieval-Augmented Generation).

## Visual Demo

### 1. Metadata Discovery Mode
Efficiently filter resources by sector, theme, or author using natural language.
![Metadata Mode Demo](METADATA.png)

### 2. Content RAG Mode
Ask complex questions and receive grounded answers synthesized directly from the source documents with full citations.
![RAG Mode Demo](RAG.png)

## Features

This system runs entirely locally, utilizing local LLMs and vector embeddings to avoid API costs and prioritize data privacy.

* **Dual-Mode Answering:**
  * **Metadata Discovery (Database Search):** Answers queries by filtering resources based on structured criteria like Theme, Sector, and Adoption Readiness Level using LLaMA. Results are presented with matching details and direct links.
  * **Content Q&A (RAG Search):** Embeds the query, retrieves matching paragraphs from web pages and PDFs in the underlying resources, and synthetically generates an answer based strictly on the text, providing exact references.
* **Cost-Free Artificial Intelligence:** Built entirely with local inferencing via Ollama (`llama3.2` for generations, `nomic-embed-text` for vector embeddings).
* **Safe & Grounded:** Implements refusal behaviors gracefully and refuses to hallucinate data not found within the local vectors.

## Project Architecture

* **UI Interface:** [Streamlit](https://streamlit.io)
* **Backend API:** [FastAPI](https://fastapi.tiangolo.com)
* **LLM Engine:** [Ollama](https://ollama.com/) (running in Docker)
* **Vector Store:** [FAISS](https://github.com/facebookresearch/faiss)

## Getting Started

### Prerequisites

1. Python 3.9+
2. [Docker Desktop](https://www.docker.com/products/docker-desktop) installed and running.

### 1. Start the Local AI Server (Ollama)

Run Ollama inside a Docker container and pull the necessary models:

```bash
docker run -d -p 11434:11434 --name ollama ollama/ollama
docker exec -it ollama ollama run llama3.2
docker exec -it ollama ollama pull nomic-embed-text
```

### 2. Set Up the Application Environment

In the root of the project, initialize your virtual environment and install the dependencies:

```bash
python -m venv venv
source venv/bin/activate  # On Windows use: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Generate Data & Embeddings (Ingestion Phase)

If the `data/` folder (with `resources.json`, `chunks.json`, and `vector_index.faiss`) doesn't exist, run the ingestion to parse the snapshot file and generate embeddings:

```bash
# 1. Parse markdown snapshot into JSON resources
python scripts/parse_snapshot.py

# 2. Extract content from links and embed them using Ollama
python scripts/ingest.py
```

### 4. Run the Application

You need two terminals running simultaneously to serve both the backend and frontend:

**Terminal 1 (Backend API):**
```bash
uvicorn src.main:app --reload
```
*(The backend will run on http://localhost:8000)*

**Terminal 2 (Frontend App):**
```bash
streamlit run src/app.py
```
*(The UI will open in your browser at http://localhost:8501)*

## Evaluation 

You can run automated sanity checks against predefined queries using the evaluation script:
```bash
python scripts/evaluate.py
```
