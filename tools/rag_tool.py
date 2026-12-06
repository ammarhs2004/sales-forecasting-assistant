"""
Phase 1 - ChromaDB RAG Retrieval Tool
Exposes search_sales_docs(query, top_k=3) to run semantic search over artifacts/chroma_db.
Catches all errors and returns a clean JSON string with source_file and text.
"""

import json
import os
import chromadb

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMA_DIR = os.path.join(BASE_DIR, "artifacts", "chroma_db")
COLLECTION_NAME = "sales_policies"


def search_sales_docs(query: str, top_k: int = 3) -> str:
    """Searches retail policy documents in ChromaDB and returns top matching chunks as JSON."""
    try:
        # 1. Validate inputs
        clean_query = str(query).strip() if query is not None else ""
        if not clean_query:
            return json.dumps({
                "status": "error",
                "error": "Query cannot be empty. Provide a search question or keyword.",
            })

        k = int(top_k)
        if k < 1 or k > 10:
            return json.dumps({
                "status": "error",
                "error": f"Invalid top_k '{top_k}'. Must be between 1 and 10.",
            })

        # 2. Ensure ChromaDB index was built first
        if not os.path.exists(CHROMA_DIR):
            return json.dumps({
                "status": "error",
                "error": f"ChromaDB directory not found at {CHROMA_DIR}. Run tools/build_rag.py first.",
            })

        client = chromadb.PersistentClient(path=CHROMA_DIR)
        collection = client.get_collection(name=COLLECTION_NAME)

        # 3. Query semantic index
        raw_results = collection.query(
            query_texts=[clean_query],
            n_results=k,
        )

        docs = raw_results.get("documents", [[]])[0]
        metas = raw_results.get("metadatas", [[]])[0]
        distances = raw_results.get("distances", [[]])[0]

        matches = []
        for idx in range(len(docs)):
            meta = metas[idx] if idx < len(metas) and metas[idx] else {}
            dist = distances[idx] if idx < len(distances) else None
            matches.append({
                "source_file": meta.get("source_file", "unknown"),
                "text": docs[idx],
                "distance": round(float(dist), 4) if dist is not None else None,
            })

        return json.dumps({
            "status": "ok",
            "query": clean_query,
            "top_k": k,
            "results": matches,
        })

    except Exception as e:
        return json.dumps({
            "status": "error",
            "error": f"Document search failed: {str(e)}",
        })
