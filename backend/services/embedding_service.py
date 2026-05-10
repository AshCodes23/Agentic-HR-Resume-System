"""
Embedding Service — Generates text embeddings via Gemini embedding model.
"""
import numpy as np
import google.generativeai as genai
import config


def get_embedding(text, task_type="retrieval_document"):
    """
    Generate an embedding vector for a single text.
    
    Args:
        text: Input text to embed
        task_type: One of 'retrieval_document', 'retrieval_query', 
                   'semantic_similarity', 'classification', 'clustering'
                   
    Returns:
        numpy.ndarray: Float32 embedding vector
    """
    # Truncate very long texts to avoid API limits (roughly 10k tokens)
    if len(text) > 30000:
        text = text[:30000]
    
    genai.configure(api_key=config.GEMINI_API_KEY)
    
    result = genai.embed_content(
        model=config.EMBEDDING_MODEL,
        content=text,
        task_type=task_type
    )
    
    return np.array(result['embedding'], dtype=np.float32)


def get_query_embedding(text):
    """Generate embedding optimized for search queries."""
    return get_embedding(text, task_type="retrieval_query")


def get_document_embedding(text):
    """Generate embedding optimized for document storage/retrieval."""
    return get_embedding(text, task_type="retrieval_document")


def get_batch_embeddings(texts, task_type="retrieval_document"):
    """
    Generate embeddings for a batch of texts.
    
    Args:
        texts: List of text strings
        task_type: Embedding task type
        
    Returns:
        numpy.ndarray: Array of shape (n, embedding_dim), dtype float32
    """
    embeddings = []
    for text in texts:
        emb = get_embedding(text, task_type=task_type)
        embeddings.append(emb)
    
    return np.array(embeddings, dtype=np.float32)
