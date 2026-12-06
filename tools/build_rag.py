"""
Phase 1 - ChromaDB Vector Index Builder
Reads all .md policy files in docs/, splits them into overlapping character chunks
(~400 chars with 50 overlap), and stores them in artifacts/chroma_db using ChromaDB's
built-in default embedding function.
"""

import os
import chromadb

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
CHROMA_DIR = os.path.join(BASE_DIR, "artifacts", "chroma_db")
COLLECTION_NAME = "sales_policies"


def split_text_into_chunks(text: str, chunk_size: int = 400, overlap: int = 50) -> list:
    """Plain Python sliding-window character chunker."""
    chunks = []
    start = 0
    step = chunk_size - overlap

    while start < len(text):
        chunk = text[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        start += step

    return chunks


def build_vector_db():
    # 1. Verify policy Markdown files exist
    if not os.path.exists(DOCS_DIR):
        raise FileNotFoundError(f"Docs directory not found at {DOCS_DIR}. Run data/generate_data.py first.")

    md_files = sorted([f for f in os.listdir(DOCS_DIR) if f.endswith(".md")])
    if not md_files:
        raise FileNotFoundError(f"No .md files found inside {DOCS_DIR}.")

    # 2. Connect to persistent local ChromaDB folder
    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Delete existing collection if present so re-running stays clean and idempotent
    existing_names = [c.name if hasattr(c, "name") else c for c in client.list_collections()]
    if COLLECTION_NAME in existing_names:
        client.delete_collection(name=COLLECTION_NAME)

    # Create collection using ChromaDB's built-in default embedding function
    collection = client.create_collection(name=COLLECTION_NAME)

    # 3. Read, chunk, and prepare documents + metadata
    ids = []
    documents = []
    metadatas = []

    for filename in md_files:
        filepath = os.path.join(DOCS_DIR, filename)
        with open(filepath, mode="r", encoding="utf-8") as f:
            text = f.read()

        file_chunks = split_text_into_chunks(text, chunk_size=400, overlap=50)
        for idx, chunk_text in enumerate(file_chunks):
            chunk_id = f"{filename}_chunk_{idx}"
            ids.append(chunk_id)
            documents.append(chunk_text)
            metadatas.append({
                "source_file": filename,
                "chunk_index": idx,
            })

    # 4. Store chunks and auto-generate embeddings inside ChromaDB
    collection.add(ids=ids, documents=documents, metadatas=metadatas)

    print(f"Indexed {len(documents)} chunks from {len(md_files)} files -> {CHROMA_DIR}")


if __name__ == "__main__":
    build_vector_db()
