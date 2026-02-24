import json
import os
import time
from openai import OpenAI
from llama_index.core import Document
from app.index import load_index
from app.config import LLM_CONFIG


client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
index = load_index()

FEEDBACK_FILE = os.path.join(os.path.dirname(__file__), "..", "feedback.json")
FEEDBACK_FILE = os.path.abspath(FEEDBACK_FILE) 

# LLM Correction 
def correct_answer(original: str, comment: str) -> str:
    prompt = f"""
The following AI answer was marked incorrect by a user.

Incorrect answer:
{original}

User feedback explaining the issue:
{comment}

Write a corrected answer that fully fixes the issue.
- Do NOT repeat incorrect information
- Be concise and factual
- Do NOT mention feedback or corrections
"""

    response = client.responses.create(
        model=LLM_CONFIG["model"],
        input=[{"role": "user", "content": prompt}],
        max_output_tokens=300,
        temperature=0.0
    )
    return response.output[0].content[0].text.strip()

# Load Feedback 
with open(FEEDBACK_FILE, "r") as f:
    feedback_list = json.load(f)

updated_feedback = []
processed_count = 0

# Process Bad Feedback 
for fb in feedback_list:
    if fb.get("processed"):
        updated_feedback.append(fb)
        continue
    
    if fb.get("feedback") != "bad" or not fb.get("comment"):
        updated_feedback.append(fb)
        continue

    try:
        corrected_text = correct_answer(
            fb["content"],
            fb["comment"]
        )

        corrected_doc = Document(
            text=corrected_text,
            metadata={
                "messageId": fb["messageId"] + "_corrected",
                "sessionId": fb.get("sessionId", ""),
                "feedback": "corrected",
                "source": "feedback_correction",
                "deprecated": False,
            }
        )
        index.insert(corrected_doc)

        tombstone = Document(
            text="",
            metadata={
                "messageId": fb["messageId"],
                "deprecated": True,
                "source": "feedback_deprecation",
            }
        )
        index.insert(tombstone)

        # Mark feedback as processed
        fb["processed"] = True
        fb["processed_at"] = time.time()
        processed_count += 1

        time.sleep(0.5)

    except Exception as e:
        print(f"Failed processing {fb['messageId']}: {e}")

    updated_feedback.append(fb)

with open(FEEDBACK_FILE, "w") as f:
    json.dump(updated_feedback, f, indent=2)
    

index.storage_context.persist(persist_dir="./index_storage")

print(f"Batch complete. Processed {processed_count} corrections.")
