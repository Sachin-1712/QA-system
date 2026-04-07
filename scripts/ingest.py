import json
import os
import requests
import io
from pypdf import PdfReader
import trafilatura
import faiss
import numpy as np

OLLAMA_URL = "http://localhost:11434/api/embeddings"
OLLAMA_MODEL = "nomic-embed-text"
OLLAMA_EMBED_DIM = 768

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

import time

def get_embedding(text, retries=3):
    for attempt in range(retries):
        try:
            response = requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "prompt": text}, timeout=10)
            response.raise_for_status()
            return response.json().get("embedding")
        except Exception as e:
            print(f"Error getting embedding (Attempt {attempt+1}/{retries}): {e}")
            time.sleep(2)  # Wait before retrying
    return None

def extract_text(url):
    print(f"Extracting: {url}")
    if url.endswith('.pdf'):
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            reader = PdfReader(io.BytesIO(response.content))
            return "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
        except Exception as e:
            print(f"PDF extraction failed for {url}: {e}")
            return ""
    else:
        try:
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                text = trafilatura.extract(downloaded)
                return text or ""
        except Exception as e:
            print(f"Web extraction failed for {url}: {e}")
            return ""
    return ""

def chunk_text(text, chunk_size=3000, overlap=500):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks

def main():
    resources_file = os.path.join(DATA_DIR, "resources.json")
    if not os.path.exists(resources_file):
        print("Run parse_snapshot.py first to generate resources.json")
        return
        
    with open(resources_file, "r", encoding="utf-8") as f:
        resources = json.load(f)

    chunks_data = []
    embeddings = []
    chunk_id_counter = 0

    print(f"Embedding {len(resources)} resources...")
    for res in resources:
        url = res.get("url")
        if not url:
            continue
            
        text = extract_text(url)
        if not text:
            print(f"No text extracted for {res['title']}")
            continue
            
        chunks = chunk_text(text)
        print(f" - Created {len(chunks)} chunks")
        
        for i, chunk in enumerate(chunks):
            chunk_text_to_embed = f"Title: {res['title']}\n\n{chunk}"
            emb = get_embedding(chunk_text_to_embed)
            if emb:
                embeddings.append(emb)
                chunks_data.append({
                    "chunk_id": str(chunk_id_counter),
                    "resource_id": res['id'],
                    "title": res['title'],
                    "url": res['url'],
                    "text": chunk
                })
                chunk_id_counter += 1

    if embeddings:
        print(f"Saving {len(embeddings)} embeddings to FAISS...")
        embeddings_np = np.array(embeddings).astype('float32')
        index = faiss.IndexFlatIP(OLLAMA_EMBED_DIM)
        faiss.normalize_L2(embeddings_np)
        index.add(embeddings_np)
        faiss.write_index(index, os.path.join(DATA_DIR, "vector_index.faiss"))
        
        with open(os.path.join(DATA_DIR, "chunks.json"), "w", encoding="utf-8") as f:
            json.dump(chunks_data, f, indent=2)
        print("Done!")
    else:
        print("No embeddings generated.")

if __name__ == "__main__":
    main()
