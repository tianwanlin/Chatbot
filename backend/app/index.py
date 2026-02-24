import os
from dotenv import load_dotenv

from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
    load_index_from_storage,
    Settings
)
from llama_index.readers.file import PDFReader
from llama_index.embeddings.openai import OpenAIEmbedding

# Load environment variables from .env file
load_dotenv() 

# Directory where the vector index will be stored on disk
INDEX_DIR = "./index_storage"

# Directory containing raw documents (PDFs, etc.)
DATA_DIR = "./data"

# Set the global embedding model used by LlamaIndex
Settings.embed_model = OpenAIEmbedding(
    model=os.getenv("EMBEDDING_MODEL_NAME")
)

# Build vector index
def build_index():
    # chunk_size = max tokens per chunk
    Settings.chunk_size = 1024   
    
    # chunk_overlap = overlapping tokens between chunks
    Settings.chunk_overlap = 200
    
    # Read all documents from DATA_DIR recursively
    # Use PDFReader for .pdf files
    documents = SimpleDirectoryReader(
        DATA_DIR,
        file_extractor={
            ".pdf": PDFReader(),
        },
        recursive=True,
    ).load_data()
    
    # Logging
    print(f"Loaded {len(documents)} documents")

    for d in documents[:3]:
        print("SOURCE:", d.metadata.get("file_name"))

    # Create an embedding model instance using OpenAI
    embed_model = OpenAIEmbedding(
        api_key=os.getenv("OPENAI_API_KEY"), 
        model=os.getenv("EMBEDDING_MODEL_NAME"),
    )

    # Build a vector index from the documents
    index = VectorStoreIndex.from_documents(
        documents,
        embed_model=embed_model,
    )

    # Persist the index to disk so it can be reused later
    index.storage_context.persist(persist_dir=INDEX_DIR)
    return index

# Load existing vector index
def load_index():
    # Ensure the index directory exists
    if not os.path.exists(INDEX_DIR):
        raise FileNotFoundError(
            f"Index folder {INDEX_DIR} not found! "
            "Run build_index() manually first."
        )

    # Load index storage context from disk
    storage_context = StorageContext.from_defaults(persist_dir=INDEX_DIR)
    
     # Reconstruct the index from stored files
    index = load_index_from_storage(storage_context)
    
    return index
