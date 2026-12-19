from dotenv import load_dotenv
from langfuse import get_client
import os
import json
import urllib.request
import urllib.error

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"

# Automatically picks up LANGFUSE_* variables from .env
langfuse = get_client()

SYSTEM_PROMPT = """
You are an AI agent who solves user queries within 40 words.
"""

def ask_gemini(user_input: str) -> str:
    data = {
        "system_instruction": {
            "parts": [{"text": SYSTEM_PROMPT.strip()}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": user_input}]
            }
        ]
    }

    url = (
        f"https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL_NAME}:generateContent"
        f"?key={API_KEY}"
    )

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    # Start a Langfuse generation observation for this LLM call
    with langfuse.start_as_current_observation(
        as_type="generation",
        name="gemini-chat",
        model=MODEL_NAME,
        input={"system": SYSTEM_PROMPT.strip(), "user": user_input},
    ) as generation:
        with urllib.request.urlopen(request) as response:
            result = json.loads(response.read().decode("utf-8"))

        answer = result["candidates"][0]["content"]["parts"][0]["text"]

        # Extract token counts from Gemini's response
        usage = result.get("usageMetadata", {})
        generation.update(
            output=answer,
            usage_details={
                "input": usage.get("promptTokenCount", 0),
                "output": usage.get("candidatesTokenCount", 0),
                "total": usage.get("totalTokenCount", 0),
            },
        )
        return answer


def main():
    try:
        while True:
            user_input = input("> ")

            if user_input.lower() == "exit":
                break

            try:
                answer = ask_gemini(user_input)
                print(answer)
            except urllib.error.HTTPError as e:
                print("API Error:", e.code, e.read().decode())
            except Exception as e:
                print("Error:", e)
    finally:
        # Flush ensures all pending traces are sent before the script exits
        langfuse.flush()


if __name__ == "__main__":
    main()