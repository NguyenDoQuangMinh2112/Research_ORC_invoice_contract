import ollama

# Configure Ollama client to connect to local Ollama server
OLLAMA_CLIENT = ollama.Client(host="http://localhost:11434")

def load_prompt(path):

    with open(path, "r", encoding="utf-8") as f:

        return f.read()


def run_llm(prompt):

    messages = [
        {
            "role": "system",
            "content": (
                "You extract fields from OCR text. "
                "Always output one valid JSON object only, without markdown or commentary."
            ),
        },
        {
            "role": "user",
            "content": prompt,
        },
    ]

    try:

        response = OLLAMA_CLIENT.chat(
            model="phi3",
            format="json",
            options={"temperature": 0},
            messages=messages,
        )

    except TypeError:

        response = OLLAMA_CLIENT.chat(
            model="phi3",
            options={"temperature": 0},
            messages=messages,
        )

    return response["message"]["content"]