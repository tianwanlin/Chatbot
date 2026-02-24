from uuid import uuid4
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from llama_index.core import Document
from app.mcp_client.main import mcp_node
from app.schemas import RAGState

# RAG graph definition using LangGraph
def build_rag_graph(generate_answer, index):

    # Number of documents to retrieve based on user intent
    INTENT_TOP_K = {
        "FACT": 3,
        "EXPLANATION": 6,
        "OVERVIEW": 15
    }

    # Node: Intent classification
    def classify_intent(state: RAGState):          
        intent = generate_answer(
            query=state["query"],
            context="",
            messages=[],
            classifyIntent=True
        )
        
        VALID_INTENTS = {"FACT", "EXPLANATION", "OVERVIEW"}
        intent = intent.strip().upper()
        if intent not in VALID_INTENTS:
            intent = "EXPLANATION"
        
        return {"intent": intent}  

    # Node: Vector-based retrieval (LlamaIndex) 
    def retrieve_vector(state: RAGState):
        intent = state["intent"]
        top_k = INTENT_TOP_K.get(intent, 5)

        # Build retriever with metadata filtering
        retriever = index.as_retriever(
            similarity_top_k=top_k,
            metadata_filters={"deprecated": False},
        )
        
        # Explicitly filter out deprecated content
        nodes = retriever.retrieve(state["query"])
        nodes = [
            n for n in nodes
            if not n.node.metadata.get("deprecated", False)
        ]

        # Prefer corrected answers over original ones if
        # both exist for the same base message ID.
        deduped = {}
        for n in nodes:
            msg_id = n.node.metadata.get("messageId", "")
            base_id = msg_id.replace("_corrected", "")

            if base_id not in deduped:
                deduped[base_id] = n
            elif n.node.metadata.get("feedback") == "corrected":
                deduped[base_id] = n

        final_nodes = list(deduped.values())

        # Track conversation history for the LLM
        state.setdefault("messages", [])
        state["messages"].append(HumanMessage(content=state["query"]))

        # Combine retrieved documents into a single context string
        vector_context = "\n\n".join(n.node.text for n in final_nodes)

        return {"vector_context": vector_context, "messages": state["messages"]}
    
    # Node: Context merging
    # Combines vector search results and MCP database results
    async def merge_context(state: RAGState):
        vector_ctx = state.get("vector_context", "No context from this source")
        mcp_ctx = state.get("mcp_context", "No context from this source")

        context_parts = []

        if vector_ctx:
            context_parts.append(f"[Vector Search Results]\n{vector_ctx}")

        if mcp_ctx:
            context_parts.append(f"[Database Search Results]\n{mcp_ctx}")

        final_context = "\n\n---\n\n".join(context_parts)

        return {"context": final_context.strip()}

    # Maximum number of characters allowed in the final context
    MAX_CHARS = 10000  
    
    # Node: Answer generation
    def generate(state: RAGState):  
        context = state.get("context", "")
        print(context)
        
        # Trim context to stay within token limits
        if len(context) > MAX_CHARS:
            context = context[-MAX_CHARS:] 
            
        intent = state["intent"]
        
        answer = generate_answer(
            query=state["query"],
            context=context,
            messages=state["messages"],
            classifyIntent=False,
            intent=intent
        )

        # Generate unique message ID for tracking and feedback
        message_id = str(uuid4())
        
        # Append AI response to conversation history
        state.setdefault("messages", []).append(
            AIMessage(content=answer, metadata={"messageId": message_id})
        )

        # Append AI response to conversation history
        if index is not None:
            doc = Document(
                text=answer,
                metadata={
                    "messageId": message_id,
                    "sessionId": state.get("session_id", ""),
                    "feedback": None,
                    "comment": None,
                    "deprecated": False
                }
            )
            index.insert(doc)
        return {"answer": answer}


    # -------------------------------------------------
    # Graph structure
    # -------------------------------------------------
    #    classify_intent
    #         ↓
    # ┌─────────────────┐
    # │ retrieve_vector │──────┐
    # └─────────────────┘      │
    #                          ├──► merge_context ───► generate ───► END
    # ┌─────────────────┐      │
    # │    mcp_node     │──────┘
    # └─────────────────┘
    
    graph = StateGraph(RAGState)

    # Register nodes
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("retrieve_vector", retrieve_vector)
    graph.add_node("mcp", mcp_node)
    graph.add_node("merge_context", merge_context)
    graph.add_node("generate", generate)

    # Entry point
    graph.set_entry_point("classify_intent")

    # Fan-out: run vector search and MCP in parallel
    graph.add_edge("classify_intent", "retrieve_vector")
    graph.add_edge("classify_intent", "mcp")
    
    # Fan-in: merge results
    graph.add_edge("retrieve_vector", "merge_context")
    graph.add_edge("mcp", "merge_context")

    # Final generation
    graph.add_edge("merge_context", "generate")
    graph.add_edge("generate", END)

    # Compile graph with in-memory checkpointing
    return graph.compile(checkpointer=MemorySaver())

