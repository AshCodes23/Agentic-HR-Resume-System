"""
FAISS Vector Store — Manages the FAISS index for resume embeddings.
Supports add, search, save, and load operations.
"""
import os
import json
import numpy as np
import faiss
from config import FAISS_INDEX_PATH, EMBEDDING_DIMENSION, TOP_K_PER_QUERY, MAX_CANDIDATES
from services.embedding_service import get_document_embedding, get_query_embedding


class FAISSStore:
    """Manages a FAISS index with metadata for resume documents."""
    
    def __init__(self):
        self.index = faiss.IndexFlatIP(EMBEDDING_DIMENSION)  # Inner product (cosine after normalization)
        self.metadata = []  # List of dicts: {id, filename, text, ...}
        self._load_if_exists()
    
    def _normalize(self, vectors):
        """L2-normalize vectors for cosine similarity via inner product."""
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)
        return vectors / norms
    
    def _load_if_exists(self):
        """Load existing index and metadata from disk if available."""
        index_file = os.path.join(FAISS_INDEX_PATH, "index.faiss")
        meta_file = os.path.join(FAISS_INDEX_PATH, "metadata.json")
        
        if os.path.exists(index_file) and os.path.exists(meta_file):
            try:
                self.index = faiss.read_index(index_file)
                with open(meta_file, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
                print(f"[FAISSStore] Loaded {self.index.ntotal} vectors from disk")
            except Exception as e:
                print(f"[FAISSStore] Failed to load from disk: {e}. Starting fresh.")
                self.index = faiss.IndexFlatIP(EMBEDDING_DIMENSION)
                self.metadata = []
    
    def add_resume(self, resume_id, filename, text):
        """
        Embed and add a single resume to the FAISS index.
        
        Args:
            resume_id: Unique identifier for the resume
            filename: Original filename
            text: Extracted resume text
            
        Returns:
            int: Index position of the added vector
        """
        embedding = get_document_embedding(text)
        embedding = self._normalize(embedding.reshape(1, -1))
        
        idx = self.index.ntotal
        self.index.add(embedding)
        
        self.metadata.append({
            "id": resume_id,
            "filename": filename,
            "text": text,
            "index": idx
        })
        
        return idx
    
    def search(self, query_text, top_k=None):
        """
        Search the FAISS index with a text query.
        
        Args:
            query_text: Natural language search query
            top_k: Number of results to return (default: TOP_K_PER_QUERY)
            
        Returns:
            list: List of dicts with {id, filename, text, score}
        """
        if top_k is None:
            top_k = TOP_K_PER_QUERY
            
        if self.index.ntotal == 0:
            return []
        
        # Clamp top_k to available vectors
        top_k = min(top_k, self.index.ntotal)
        
        query_emb = get_query_embedding(query_text)
        query_emb = self._normalize(query_emb.reshape(1, -1))
        
        scores, indices = self.index.search(query_emb, top_k)
        
        results = []
        for i in range(top_k):
            idx = int(indices[0][i])
            if idx < 0 or idx >= len(self.metadata):
                continue
            results.append({
                **self.metadata[idx],
                "score": float(scores[0][i])
            })
        
        return results
    
    def multi_query_search(self, queries, max_candidates=None):
        """
        Run multiple queries and deduplicate results.
        
        Args:
            queries: List of query strings
            max_candidates: Maximum unique candidates to return
            
        Returns:
            list: Deduplicated list of candidate dicts, sorted by best score
        """
        if max_candidates is None:
            max_candidates = MAX_CANDIDATES
        
        seen_ids = set()
        all_results = []
        
        for query in queries:
            results = self.search(query)
            for r in results:
                if r["id"] not in seen_ids:
                    seen_ids.add(r["id"])
                    all_results.append(r)
        
        # Sort by score descending and limit
        all_results.sort(key=lambda x: x["score"], reverse=True)
        return all_results[:max_candidates]
    
    def save_index(self):
        """Persist the FAISS index and metadata to disk."""
        os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
        
        index_file = os.path.join(FAISS_INDEX_PATH, "index.faiss")
        meta_file = os.path.join(FAISS_INDEX_PATH, "metadata.json")
        
        faiss.write_index(self.index, index_file)
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        
        print(f"[FAISSStore] Saved {self.index.ntotal} vectors to disk")
    
    def clear(self):
        """Clear the entire index and metadata."""
        self.index = faiss.IndexFlatIP(EMBEDDING_DIMENSION)
        self.metadata = []
        print("[FAISSStore] Index cleared")
    
    @property
    def count(self):
        """Return the number of vectors in the index."""
        return self.index.ntotal
