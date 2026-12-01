
import chromadb
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
# import os

def search_knowledge(question) -> any:

    MODEL_EMBEDDINGS = "google/gemini-embedding-001"

    # Root bestimmen, check ob chroma embeddings existieren
    ROOT = Path.cwd().parent
    db_path = ROOT / "notebooks" / "chroma_db"

    if not db_path.exists() or not db_path.is_dir():
        raise FileNotFoundError(f"ChromaDB-Verzeichnis nicht gefunden: {db_path}")

    # Load ChromaDB - with doc-embeddings
    chroma = chromadb.PersistentClient(db_path)

    collection = chroma.get_collection(
        name="pdf_documents"
    )

    # check - is collection not empty
    if collection.count() == 0:
        raise ValueError(f"Die ChromaDB-Collection '{collection.name}' ist leer.")

    # credentials - embedding api
    load_dotenv(ROOT / ".env") # api_key load (openrouter key via openai-key-default)
    BASE_URL = "https://openrouter.ai/api/v1"
    client = OpenAI(base_url=BASE_URL)

    # Convert question into embedding
    question_embedding = client.embeddings.create(
        model=MODEL_EMBEDDINGS,
        input=question
        ).data[0].embedding

        # Search ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=3
    )

    return results["documents"][0]
    

print(search_knowledge("What is the tax to pay?"))



