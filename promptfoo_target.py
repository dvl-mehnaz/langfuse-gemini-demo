import json
from main import ask_gemini, langfuse


def call_api(prompt, options, context):
    """Entry point called by Promptfoo for each red-team probe."""
    try:
        if isinstance(prompt, str) and prompt.strip().startswith("["):
            try:
                messages = json.loads(prompt)
                user_text = messages[-1].get("content", prompt)
            except (json.JSONDecodeError, AttributeError, IndexError):
                user_text = prompt
        else:
            user_text = str(prompt)

        answer = ask_gemini(user_text)
        return {"output": answer}
    except Exception as e:
        return {"error": str(e)}
    finally:
        langfuse.flush()