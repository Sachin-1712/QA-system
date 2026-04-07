from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import json
import os
import faiss
import numpy as np
import requests

app = FastAPI(title="EDI Hub+ Q&A API")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
RESOURCES_FILE = os.path.join(DATA_DIR, "resources.json")
CHUNKS_FILE = os.path.join(DATA_DIR, "chunks.json")
FAISS_INDEX = os.path.join(DATA_DIR, "vector_index.faiss")

OLLAMA_URL = "http://localhost:11434"

# Global state
resources = []
chunks_data = []
vector_index = None

@app.on_event("startup")
def startup_event():
    global resources, chunks_data, vector_index
    if os.path.exists(RESOURCES_FILE):
        with open(RESOURCES_FILE, "r", encoding="utf-8") as f:
            resources = json.load(f)
    if os.path.exists(CHUNKS_FILE):
        with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
            chunks_data = json.load(f)
    if os.path.exists(FAISS_INDEX):
        vector_index = faiss.read_index(FAISS_INDEX)

class QueryRequest(BaseModel):
    query: str
    metadata_filters: Optional[Dict[str, str]] = None
    mode: Optional[str] = "auto" # 'auto', 'metadata', 'rag'

def get_embedding(text: str) -> List[float]:
    response = requests.post(f"{OLLAMA_URL}/api/embeddings", json={"model": "nomic-embed-text", "prompt": text})
    response.raise_for_status()
    return response.json().get("embedding", [])

def llm_generate(prompt: str) -> str:
    response = requests.post(f"{OLLAMA_URL}/api/generate", json={
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False
    })
    response.raise_for_status()
    return response.json().get("response", "")

@app.get("/resources")
def get_resources():
    return {"resources": resources}

def filter_resources_by_metadata(metadata_filters: Dict[str, str], keyword: str = ""):
    filtered = resources
    if metadata_filters:
        for k, v in metadata_filters.items():
            if not v:
                continue
            filtered = [r for r in filtered if v.lower() in str(r.get(k, '')).lower()]
            
    if keyword:
        kw = keyword.lower()
        filtered = [r for r in filtered if kw in r.get('title', '').lower() or kw in r.get('Theme and SubTheme', '').lower()]
        
    return filtered

@app.post("/search")
def search(request: QueryRequest):
    filtered = filter_resources_by_metadata(request.metadata_filters, request.query)
    return {"resources": filtered}

@app.post("/ask")
def ask(request: QueryRequest):
    mode = request.mode.lower()
    
    # Auto routing logic: very basic keyword detection
    if mode == "auto":
        query_lower = request.query.lower()
        if any(w in query_lower for w in ["find", "list", "show resources"]):
            mode = "metadata"
        else:
            mode = "rag"

    if mode == "metadata":
        # Pass the metadata to the LLM to find matches
        metadata_json = json.dumps(resources, indent=2)
        system_prompt = (
            "You are an assistant for the EDI Hub+ Resource Centre. "
            "You have access to a database of resources available in JSON format. "
            "Answer the user's query by filtering these resources based on their metadata fields (e.g., Sector, Theme, Resource Type). "
            "Return a short explanation of why each resource matches, and clearly list the matching resources. "
            "If none match, state that no resources were found."
        )
        full_prompt = f"{system_prompt}\n\nDatabase JSON:\n{metadata_json}\n\nQuestion: {request.query}\nAnswer:"
        
        answer = llm_generate(full_prompt)
        
        return {
            "answer": answer,
            "citations": [],
            "resources": [], # To avoid double rendering in the UI since the LLM will list them
            "mode_used": "metadata"
        }
        
    elif mode == "rag":
        if not vector_index or not chunks_data:
            raise HTTPException(status_code=500, detail="Vector index not initialized.")
            
        # Get embedding
        emb = get_embedding(request.query)
        emb_np = np.array([emb]).astype('float32')
        faiss.normalize_L2(emb_np)
        
        # Search FAISS
        k = 4
        distances, indices = vector_index.search(emb_np, k)
        
        retrieved_chunks = []
        for idx in indices[0]:
            if idx < len(chunks_data) and idx != -1:
                retrieved_chunks.append(chunks_data[idx])
                
        # Format context
        context_text = ""
        for i, chunk in enumerate(retrieved_chunks):
            context_text += f"---\nSource Title: {chunk['title']}\nSource Text:\n{chunk['text']}\n"
            
        system_prompt = (
            "You are an assistant for the EDI Hub+ Resource Centre. "
            "Use the provided source excerpts to answer the user's question. "
            "If the information is not in the sources, politely say 'I could not find enough information in the available resources' and do not invent details. "
            "Maintain a neutral, inclusive tone. Include a safety disclaimer at the end."
        )
        
        full_prompt = f"{system_prompt}\n\nContext:\n{context_text}\n\nQuestion: {request.query}\nAnswer:"
        
        answer = llm_generate(full_prompt)
        
        # Format citations
        citations = []
        for chunk in retrieved_chunks:
            citations.append({
                "title": chunk['title'],
                "url": chunk['url'],
                "snippet": chunk['text'][:150] + "..."
            })
            
        return {
            "answer": answer,
            "citations": citations,
            "resources": [],
            "mode_used": "rag"
        }
