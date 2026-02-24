# mcp_server/db.py
import logging
import os
import asyncpg
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

DB_URL = os.getenv("DATABASE_URL")
DATABASE_TABLE = os.getenv("DATABASE_TABLE", "qna")
DATABASE_COL1 = os.getenv("DATABASE_COL1", "question")
DATABASE_COL2 = os.getenv("DATABASE_COL2", "answer")

# Sanitize SQL identifiers (table / column names)
def _safe_id(name: str) -> str:
    clean = name.replace("-", "_")
    if not all(c.isalnum() or c == "_" for c in clean):
        raise ValueError(f"Unsafe SQL identifier: {name!r}")
    return clean

_TABLE = _safe_id(DATABASE_TABLE)
_COL_Q = _safe_id(DATABASE_COL1)
_COL_A = _safe_id(DATABASE_COL2)

# Perform a SQL LIKE search across question + answer columns
async def search_db_by_keywords(keywords: list[str], limit: int = 10) -> list[dict]:
    if not keywords:
        return []

    conditions = []
    values = []
    for i, kw in enumerate(keywords, start=1):
        conditions.append(f"({_COL_Q} LIKE ${i} OR {_COL_A} LIKE ${i})")
        values.append(f"%{kw}%")

    where = " OR ".join(conditions)
    limit_param = f"${len(values) + 1}"
    values.append(limit)

    sql = f"SELECT {_COL_Q}, {_COL_A} FROM {_TABLE} WHERE {where} LIMIT {limit_param}"
    
    try:
        # Open a new async DB connection
        conn = await asyncpg.connect(DB_URL)
        
        try:
            # Execute query with parameters
            rows = await conn.fetch(sql, *values)
            
            logger.info("DB search: keywords=%s → %d rows", keywords, len(rows))
            
            return [dict(r) for r in rows]
        
        finally:
            await conn.close()
            
    except Exception:
        logger.exception("DB search failed (keywords=%s)", keywords)
        return []