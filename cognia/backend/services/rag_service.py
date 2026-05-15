"""
RagService — ChromaDB cross-session memory.
Replaces the stub that returned None for everything.
Stores patient utterances across sessions and detects repeated stories.
This powers Marker 2: Cross-Session Repetition.
"""

from __future__ import annotations
import os

from config import get_settings

settings = get_settings()

# Lazy init
_chroma_client = None
_embeddings = None


def _get_client():
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=settings.chroma_path)
    return _chroma_client


def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        if settings.gemini_api_key:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            _embeddings = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=settings.gemini_api_key,
            )
        else:
            # Fallback: simple TF-IDF style (no API needed)
            _embeddings = None
    return _embeddings


SIMILARITY_THRESHOLD = 0.82  # cosine similarity above this = repetition detected


class RagService:

    def store_session_memory(self, transcript: str, patient_id: int, session_id: int) -> None:
        """
        Store session transcript in ChromaDB for future cross-session comparison.
        Called at end of every session.
        """
        if not transcript or not transcript.strip():
            return

        # Split transcript into meaningful utterances (Patient: lines)
        utterances = [
            line.replace("Patient:", "").strip()
            for line in transcript.split("\n")
            if line.startswith("Patient:") and len(line) > 20
        ]
        if not utterances:
            utterances = [transcript[:500]]  # fallback: store whole transcript

        try:
            client = _get_client()
            collection = client.get_or_create_collection(
                name=f"patient_{patient_id}",
                metadata={"hnsw:space": "cosine"},
            )
            embeddings_model = _get_embeddings()

            if embeddings_model:
                # Real embeddings via Gemini
                vectors = embeddings_model.embed_documents(utterances)
                collection.add(
                    embeddings=vectors,
                    documents=utterances,
                    ids=[f"s{session_id}_u{i}" for i in range(len(utterances))],
                    metadatas=[{"session_id": session_id} for _ in utterances],
                )
            else:
                # Store documents without embeddings (ChromaDB uses its own)
                collection.add(
                    documents=utterances,
                    ids=[f"s{session_id}_u{i}" for i in range(len(utterances))],
                    metadatas=[{"session_id": session_id} for _ in utterances],
                )
        except Exception as e:
            print(f"RAG store error (non-fatal): {e}")

    def find_similar_session(self, transcript: str, patient_id: int, current_session_id: int = -1) -> dict | None:
        """
        Check if patient is repeating stories from previous sessions.
        Returns match info if repetition detected, None otherwise.
        Used to compute cross_session_repetition score in marker_service.
        """
        if not transcript or not transcript.strip():
            return None

        try:
            client = _get_client()
            collection_name = f"patient_{patient_id}"

            # Check if collection exists
            existing = [c.name for c in client.list_collections()]
            if collection_name not in existing:
                return None

            collection = client.get_collection(collection_name)
            if collection.count() == 0:
                return None

            embeddings_model = _get_embeddings()
            query_text = transcript[:500]

            if embeddings_model:
                query_vector = embeddings_model.embed_query(query_text)
                results = collection.query(
                    query_embeddings=[query_vector],
                    n_results=min(3, collection.count()),
                    where={"session_id": {"$ne": current_session_id}} if current_session_id != -1 else None,
                )
            else:
                results = collection.query(
                    query_texts=[query_text],
                    n_results=min(3, collection.count()),
                )

            if not results["distances"] or not results["distances"][0]:
                return None

            best_distance   = results["distances"][0][0]
            best_similarity = 1 - best_distance  # cosine distance → similarity

            if best_similarity >= SIMILARITY_THRESHOLD:
                return {
                    "matched_text":  results["documents"][0][0][:120],
                    "similarity":    round(best_similarity, 3),
                    "session_id":    results["metadatas"][0][0].get("session_id"),
                }
        except Exception as e:
            print(f"RAG query error (non-fatal): {e}")

        return None

    def clear_patient_memory(self, patient_id: int) -> None:
        """Delete all stored memories for a patient. Used in testing."""
        try:
            client = _get_client()
            client.delete_collection(f"patient_{patient_id}")
        except Exception:
            pass
