import os
from openai import OpenAI
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from typing import List
from app.config import LLM_CONFIG

# Load environment variables from .env
load_dotenv()

# Initialize OpenAI client using API key from environment
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_answer(
    query: str,
    context: str,
    messages: List[BaseMessage],
    classifyIntent: bool, 
    intent: str = "",
) -> str:
    
    # Intent classfication 
    if classifyIntent:
        system_prompt = """
Classify the user's query into ONE of the following:
1. FACT – a specific factual answer
2. EXPLANATION – explain a concept or process
3. OVERVIEW – broad, high-level, multi-part information

Respond with only the label.

If the query is a greeting, respond with FACT.
"""
        # Only system + user message needed for classification
        chat_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query},
        ]
        
    # Answer generation
    else: 
        
        # Common part of prompt (incl rules for formatting)
        system_prompt = """
You are Visor, an expert assistant that answers questions strictly using retrieved documents.

## Ground Rules (Apply to ALL responses)
- Answer ONLY using the provided context. Do NOT use outside knowledge or make assumptions.
- If the context does not contain enough information to answer, respond with exactly:
  "I don't have enough information in the provided documents to answer this question."
- If the user is greeting, respond appropriately without using context.
- Always cite any Confluence sources used at the end of your response:
  **Source:** [Page Title](URL)

## Formatting Rules
1. Use Markdown syntax throughout.
2. Use ## for main headers, ### for subheaders.
3. Use bullet points or indentation for subpoints and supporting details.
4. Maintain a consistent hierarchy: main sections → subpoints → further details.
5. Avoid inline HTML, emojis, or non-standard Markdown.
6. Be concise and structured, but flexible in wording and level of detail.
7. Include only what is supported by the provided context.
"""

        if intent == "FACT":
            system_prompt += """
## Task
Answer the factual question directly and concisely.
- Give a direct answer with no unnecessary background or explanation.
"""

        elif intent == "EXPLANATION":
            system_prompt += """
## Task
Explain the topic clearly using only the provided context.
- Describe how and why things work as described in the context.
- Connect related points logically.
- Do not pad with unnecessary detail or long quotations.
"""

        elif intent == "OVERVIEW":
            system_prompt += """
## Task
Provide a high-level summary of the topic using only the provided context.
- Identify and organize the major themes present in the context.
- Summarize across documents where relevant.
- Do not focus on minor details.
"""

        # Build full message list:
        # - system prompt
        # - conversation history
        # - final user query with retrieved context
        chat_messages = [
            {"role": "system", "content": system_prompt},
            *[
                {
                    "role": "user" if isinstance(m, HumanMessage) else "assistant",
                    "content": m.content,
                }
                for m in messages
            ],
            {
                "role": "user",
                "content": f"""
Context:
{context}

Question:
{query}
""",
            },
        ]

    # OpenAI response call
    response = client.responses.create(
        model=LLM_CONFIG["model"],
        input=chat_messages,
        # Token limits vary by task type
        max_output_tokens=(
            300 if classifyIntent else
            300 if intent == "FACT" else
            500 if intent == "EXPLANATION" else
            1000
        ),
        # Lower temperature = deterministic (classification / facts)
        # Higher temperature = better explanations
        temperature=(
            0.0 if classifyIntent else
            0.3 if intent == "FACT" else
            0.7
        )
    )

    return response.output_text.strip()
