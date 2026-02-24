import json
import logging
import os
import re
from dotenv import load_dotenv
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

# Create async OpenAI client
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Model used for keyword extraction (same as response generation model)
llmModel = os.getenv("LLM_MODEL_NAME", "gpt-4o-mini")

system_prompt = """\
You are a keyword extractor for a SQL LIKE search engine.

Given a user question, return 3–7 concise, specific keywords or short phrases \
that would match relevant rows in a Q&A database using SQL LIKE queries.

Rules:
- Prefer nouns, technical terms, and domain-specific phrases
- Avoid stop words (the, a, is, are, what, how, etc.)
- Each keyword must be 1–3 words, lowercase
- Return ONLY a valid JSON array of strings, no other text
  Example: ["deployment", "kubernetes", "production rollback"]
"""

# Extract search keywords using OpenAI
async def extract_keywords(query: str) -> list[str]:
    
    try:
        resp = await client.chat.completions.create(
            model=llmModel,
            temperature=0,
            max_tokens=100,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ],
        )
        raw: str = resp.choices[0].message.content.strip()

        # Strip markdown code fences if model adds them
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)

        keywords: list[str] = json.loads(raw)
        keywords = [k.strip().lower() for k in keywords if isinstance(k, str) and k.strip()]
        keywords = keywords[:7] 
        
        logger.info("Extracted keywords: %s", keywords)
        
        return keywords

    except json.JSONDecodeError:
        logger.warning("Keyword JSON parse failed, falling back to heuristic. raw=%r", raw)
    except Exception:
        logger.exception("Keyword extraction API call failed")

    # If OpenAI API call fails or returns unparseable output,
    # Heuristic fallback: keep tokens > 3 chars, drop very common words
    stopwords = {"what", "when", "where", "which", "how", "does", "the",
                 "are", "is", "was", "were", "can", "could", "would", "should"}
    tokens = [t.lower() for t in re.split(r"\W+", query) if len(t) > 3 and t.lower() not in stopwords]
    
    return tokens[:7]