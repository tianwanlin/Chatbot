import os
import logging
from atlassian import Confluence
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


async def search_confluence_by_keywords(keywords: list[str], query: str, limit: int) -> list[dict]:
    confluence = Confluence(
        url=os.getenv("CONFLUENCE_URL"),
        username=os.getenv("CONFLUENCE_USERNAME"),
        password=os.getenv("CONFLUENCE_API_TOKEN"),
        cloud=True
    )

    # Scope all searches to descendants of this page, preventing results
    # from outside the intended knowledge base section.
    root_page_id = os.getenv("CONFLUENCE_ROOT_PAGE_ID")

    # Build the text filter: OR-join each keyword for broader matching,
    # or fall back to a single phrase match if no keywords were extracted.
    if keywords:
        text_filter = " OR ".join([f'text ~ "{kw}"' for kw in keywords])
    else:
        text_filter = f'text ~ "{query}"'

    # Combine text filter with ancestor scope using CQL.
    cql_query = (
        f'(({text_filter}) AND ancestor = "{root_page_id}") '
        f'OR (({text_filter}) AND id = "{root_page_id}")'
    ) 
    logger.info("Final CQL: %s", cql_query)

    try:
        pages = confluence.cql(cql_query, limit=limit)

        results = []
        for p in pages.get("results", []):
            try:
                page_id = p["content"]["id"]
                
                # Fetch full page body; storage format returns raw Confluence HTML/XHTML.
                page_detail = confluence.get_page_by_id(page_id, expand="body.storage")
                raw_html = page_detail.get("body", {}).get("storage", {}).get("value", "")
                
                # Strip all HTML tags and collapse whitespace into readable plain text.
                clean_text = BeautifulSoup(raw_html, "html.parser").get_text(separator="\n", strip=True)
                
                # webui gives the relative path to the page in the Confluence UI.
                webui = p["content"]["_links"].get("webui", "")

                results.append({
                    "title": p["content"]["title"],
                    "link": f'{os.getenv("CONFLUENCE_URL")}/wiki{webui}',
                    "content": clean_text[:3000] # Truncate content to stay within LLM context limits.
                })

            except Exception as e:
                logger.error("Failed to process page: %s", e)
                continue

    except Exception as e:
        logger.error("Confluence search failed: %s", e)
        results = []

    return results