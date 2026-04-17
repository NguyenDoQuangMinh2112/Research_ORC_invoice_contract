import json
import re

from utils.pdf_loader import pdf_to_images
from utils.ocr import extract_text_from_images
from utils.llm import load_prompt, run_llm


def _parse_llm_json(raw_text):
    """
    Parse a JSON object from raw LLM output.

    Handles two common LLM quirks:
    1. Response wrapped in a ```json ... ``` code fence.
    2. Extra prose before/after the JSON object.
    """
    cleaned = raw_text.strip()

    # Strip optional markdown code fence
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    # Fast path – clean JSON
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Slow path – extract first {...} block (LLM added commentary around it)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        return json.loads(match.group(0))

    raise ValueError(f"Could not parse JSON from LLM output:\n{raw_text[:500]}")


def process_invoice(pdf_path):

    print("Converting PDF to images...")
    images = pdf_to_images(pdf_path)

    print("Running OCR...")
    text = extract_text_from_images(images)
    print("OCR DONE")

    # -- Debug: show the structured OCR text ---------------------------------
    print("\n-- Structured OCR text ------------------------------------------")
    print(text)
    print("-----------------------------------------------------------------\n")

    prompt_template = load_prompt("prompts/invoice_prompt.txt")
    prompt = prompt_template.replace("{ocr_text}", text)

    print("Running LLM extraction...")
    result = run_llm(prompt)
    print("LLM DONE")

    try:
        json_data = _parse_llm_json(result)
    except Exception as exc:
        json_data = {
            "error": "Invalid JSON",
            "parse_error": str(exc),
            "raw_output": result,
        }

    return json_data