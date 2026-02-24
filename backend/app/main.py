from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json
import asyncio
from dotenv import load_dotenv
from datetime import datetime
from contextlib import asynccontextmanager

from app.config import LLM_CONFIG
from app.schemas import QueryRequest, QueryResponse, FeedbackRequest, FeedbackResponse, ModelRequest, ModelResponse
from app.index import load_index, INDEX_DIR
from app.llm import generate_answer
from app.graph import build_rag_graph
from app.mcp_client.main import start_mcp, close_mcp

from llama_index.core import Settings
from llama_index.embeddings.openai import OpenAIEmbedding

# Application lifespan hook
# Runs once when the FastAPI app starts and stops.
# Used here to start and stop the MCP client cleanly.
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await start_mcp()
        print("MCP client started")
    except Exception as e:
        print(f"MCP client failed: {e} — continuing without MCP")
    
    yield
    
    await close_mcp()

# Load environment variables from .env
load_dotenv()

# Create FastAPI application
app = FastAPI(title="Chatbot POC Backend", lifespan=lifespan)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],  
    allow_headers=["*"], 
)
 
# Set the global embedding model used by LlamaIndex
Settings.embed_model = OpenAIEmbedding(
    model=os.getenv("EMBEDDING_MODEL_NAME")
)

# Load vector index on startup
if os.path.exists(INDEX_DIR):
    index = load_index()
else:
    raise RuntimeError(
        f"Index folder {INDEX_DIR} not found! Please build the index first."
    )

# Build RAG execution graph
rag_app = build_rag_graph(
    generate_answer=generate_answer,
    index=index 
)

# Feedback persistence (file-based)
FEEDBACK_FILE = "./feedback.json"

# Query endpoint
@app.post("/query", response_model=QueryResponse)
async def query_bot(request: QueryRequest):
    result = await rag_app.ainvoke(
        {"query": request.query},
        config={"configurable": {"thread_id": request.session_id}}
    )
    return QueryResponse(response=result["answer"])

# Feedback endpoint
@app.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(feedback: FeedbackRequest):
    entry = {
        "messageId": feedback.messageId,
        "feedback": feedback.feedback,
        "comment": feedback.comment,
        "content": feedback.content,
        "sessionId": feedback.sessionId,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    try:
        # Load existing feedback file if present
        try:
            with open(FEEDBACK_FILE, "r") as f:
                data = json.load(f)
        except FileNotFoundError:
            data = []

        # Upsert feedback
        found = False
        for e in data:
            if e["messageId"] == feedback.messageId:
                e.update(entry)
                found = True
                break
        if not found:
            data.append(entry)

        with open(FEEDBACK_FILE, "w") as f:
            json.dump(data, f, indent=2)

        return FeedbackResponse(success=True)
    except Exception as e:
        return FeedbackResponse(success=False, error=str(e))

# Model switch endpoint
ALLOWED_MODELS = {"gpt-4o", "gpt-4o-mini"}

@app.post("/setmodel", response_model=ModelResponse)
def set_llm(req: ModelRequest):
    try:
        if req.model not in ALLOWED_MODELS:
            raise HTTPException(
                status_code=400,
                detail=f"Model '{req.model}' is not allowed"
            )

        LLM_CONFIG["model"] = req.model

        return ModelResponse(
            success=True,
            model=req.model
        )

    except Exception as e:
        return ModelResponse(
            success=False,
            error=str(e)
        )

# Debug endpoint that returns the currently active LLM model
@app.get("/currentmodel")
def current_model():
    return {"model": LLM_CONFIG["model"]}