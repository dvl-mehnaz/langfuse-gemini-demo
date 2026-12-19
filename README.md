Gemini Chatbot with Langfuse & Promptfoo

What Are These Two Tools? 

Langfuse -- is an open-source tracking and debugging tool for AI apps (like a "flight recorder" for your chatbot). Running it on your own computer or cloud keeps all prompts, replies, errors, response times, and token counts in one private dashboard.

Promptfoo -- is an open-source AI security testing tool (like a "practice hacker" you run before launching). Instead of blocking live users, it automatically sends tricky attack prompts—like jailbreaks, fake role tags, and data-leak requests—to find weak spots early.   

How they work together: Promptfoo sends test attacks → promptfoo_target.py calls main.py → Gemini replies → Langfuse records every call so you can inspect latency, tokens, and errors in one place.

Part 1: How I Implemented Langfuse

Install the Langfuse Python package
Inside the active virtual environment (.venv), run python -m pip install langfuse (this works around the Device Guard policy that blocked pip.exe directly).

Start Langfuse locally with Docker

Save the official docker-compose.yaml in C:\Users\Mehnaz\Desktop\langfuse and run:

DOS
docker compose up -d
This starts all 7 containers (redis, postgres, minio, clickhouse, langfuse-web, langfuse-worker, and langfuse-ai-gateway).

Fix for MinIO download timeout (EOF): Pull it by itself with docker pull cgr.dev/chainguard/minio, then re-run docker compose up -d.

Fix for port 9000 already in use: Change ClickHouse's left host port in docker-compose.yaml from 9000:9000 to 9002:9000.

Create a project and add keys to .env
Open http://localhost:3000, create an account, organization (test), and project (simple-chatbot-call), then go to Settings → API Keys to create a Public Key and Secret Key. Add them to your .env file:   


Code snippet
GEMINI_API_KEY="your-gemini-key"
LANGFUSE_PUBLIC_KEY="pk-lf-..."
LANGFUSE_SECRET_KEY="sk-lf-..."
LANGFUSE_BASE_URL="http://localhost:3000"
Connect main.py to Langfuse

Import get_client from langfuse and initialize langfuse = get_client().

Wrap the Gemini gemini-3.5-flash-lite REST API call (urllib.request) inside langfuse.start_as_current_observation(as_type="generation", name="gemini-chat", ...).

Send Gemini's usageMetadata token counts (promptTokenCount, candidatesTokenCount, totalTokenCount) using generation.update(...).

Catch urllib.error.HTTPError inside the observation block to log the full error JSON (level="ERROR", status_message=...), instead of only a short status line.

Call langfuse.flush() in a finally: block so the last trace is sent when the program exits.

Test and view traces
Run python main.py, ask a few questions, type exit, and open http://localhost:3000 to view traces, errors, latency, and token usage.   


Part 2: How I Implemented Promptfoo
Check Node.js
Verify Node.js and npx are installed (my setup uses Node v24.16.0 and npx 11.13.0):

DOS
node --version
npx --version
Create promptfoo_target.py
This small helper lets Promptfoo test your real chatbot function (ask_gemini() from main.py) and flush each test trace to Langfuse. It accepts (prompt, options, context) and returns {"output": answer} or {"error": str(e)}.

Create promptfooconfig.yaml
Configure Promptfoo to:

Target file://promptfoo_target.py:call_api using ./.venv/Scripts/python.exe.

Reuse GEMINI_API_KEY from .env via provider: google:gemini-3.5-flash-lite.

Run numTests: 3 per plugin across prompt-extraction, hijacking, pii (which expands into 4 sub-plugins: pii:api-db, pii:direct, pii:session, pii:social), and special-token-injection.

Apply basic and jailbreak-templates strategies (42 total tests: 21 baseline + 21 jailbreak templates).

Run the security scan

DOS
npx promptfoo@latest redteam run
On first run, Promptfoo (0.128.0) prompts for email verification, generates 42 attack prompts into redteam.yaml, runs them against the chatbot, and grades the responses.

Open the visual report

DOS
npx promptfoo@latest redteam report
Open http://localhost:15500 in your browser (keep the terminal window open while viewing).


