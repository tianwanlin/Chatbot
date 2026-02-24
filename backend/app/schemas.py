from pydantic import BaseModel
from typing import Optional, TypedDict, List
from langchain_core.messages import BaseMessage

class QueryRequest(BaseModel):
    query: str
    session_id: str

class QueryResponse(BaseModel):
    response: str

class FeedbackRequest(BaseModel):
    messageId: str
    feedback: str 
    comment: Optional[str] = None
    content: str
    sessionId: Optional[str] = None
    messageId: Optional[str] = None

class FeedbackResponse(BaseModel):
    success: bool
    error: Optional[str] = None

class ModelRequest(BaseModel):
    model: str

class ModelResponse(BaseModel):
    success: bool
    model: str | None = None
    error: str | None = None

class RAGState(TypedDict):
    query: str
    context: str
    vector_context:str
    mcp_context: str
    answer: str
    messages: List[BaseMessage]
    session_id: str
    intent: str
    
    
