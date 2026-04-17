import json

from utils.pdf_loader import pdf_to_images
from utils.ocr import extract_text_from_images
from utils.llm import load_prompt, run_llm


def process_contract(pdf_path):

    print("Converting PDF to images...")

    images = pdf_to_images(pdf_path)

    print("Running OCR...")

    text = extract_text_from_images(images)

    print("OCR DONE")

    prompt_template = load_prompt(
        "prompts/contract_prompt.txt"
    )

    prompt = prompt_template.replace(
        "{ocr_text}",
        text
    )

    print("Running LLM extraction...")

    result = run_llm(prompt)

    print("LLM DONE")

    try:

        json_data = json.loads(result)

    except:

        json_data = {
            "error": "Invalid JSON",
            "raw_output": result
        }

    return json_data