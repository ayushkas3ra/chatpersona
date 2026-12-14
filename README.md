# ChatPersona

ChatPersona is a local portfolio demo that builds communication-style personas from WhatsApp `.txt` exports and lets an authenticated user chat with AI-generated simulations. It does not recreate or represent the real participants.

## Features

- Session-based registration, login and logout with CSRF protection.
- Upload and parse WhatsApp text exports (up to 5 MB) after confirming participant consent.
- Create a communication profile for each participant.
- Chat with a persona, view and clear history, and manage or delete personas and imports.
- Retrieve persona-scoped semantic memories to provide context for replies.

## Technology and architecture

- **Frontend:** React, JavaScript, Vite and external CSS.
- **Backend:** Django REST Framework and Django session authentication.
- **Storage:** SQLite for accounts, imports, personas and chat history; ChromaDB for local semantic memory.
- **AI:** Ollama for chat responses and embeddings.

The Vite development server proxies `/api` requests to Django at `http://127.0.0.1:8000`. Django's API is under `/api/`, with authentication routes under `/api/auth/`. SQLite is stored at `backend/db.sqlite3`; ChromaDB data is stored at `data/chroma_db/`.

## API throttling

Registration is limited to 5 requests per hour and login to 10 per minute per client IP. Chat generation is limited to 3 requests per minute and uploads to 5 per hour per authenticated user. Each endpoint has its own counter. Django REST Framework uses Django's local-memory cache for these MVP limits; counters are not shared between multiple Django worker processes.

Chat also has daily quotas of 20 requests per user and 100 across the application, configurable with `CHAT_DAILY_USER_LIMIT` and `CHAT_DAILY_APP_LIMIT`. SQLite preserves usage across restarts. Failed inference attempts count, and quota exhaustion returns HTTP 429 with `Retry-After` until the next UTC midnight.

Forwarded client IP headers are ignored by default. Before deployment behind a reverse proxy, configure the proxy to remove untrusted incoming `X-Forwarded-For` values and set Django REST Framework's `NUM_PROXIES` to match the trusted proxy setup. Do not enable forwarded-IP handling for arbitrary client-supplied headers; otherwise clients could evade IP-based authentication throttles.

## Prerequisites

Install Python, Node.js/npm and Ollama. This project was checked in an environment using Python 3.14.7, Node.js 24.20.0, npm 11.5.2 and Ollama 0.40.19; compatible versions may also work.

## Ollama models

Chat generation uses the model tag set in `OLLAMA_MODEL`; the source does not define a default. The recommended chat model is `qwen3:1.7b`. `llama3.2:3b` is an optional alternative:

```powershell
ollama pull qwen3:1.7b
```

For the optional alternative:

```powershell
ollama pull llama3.2:3b
```

Start the Ollama application/service before using chat features. If it is not already running, `ollama serve` starts it. To use another chat model, pull that model and set `OLLAMA_MODEL` to its exact Ollama tag.

## Semantic Memory

ChatPersona uses FastEmbed and ChromaDB for local semantic memory retrieval.

- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Embedding dimensions: 384
- Runtime: ONNX Runtime
- Vector database: ChromaDB
- Model initialization: Lazy and cached per process

The embedding model is downloaded automatically on first use if it is not already cached. Subsequent inference runs locally without requiring Ollama or an external embedding API.

### Rebuilding Embeddings

To regenerate embeddings from existing user messages, stop the application, back up the databases and run the following command from the backend directory:

`python manage.py rebuild_embeddings`

The command uses deterministic IDs and upserts, allowing it to be rerun without creating duplicate records.

Legacy nomic-embed-text embeddings are stored separately and are not used for retrieval.

### Limitations

- The embedding model is primarily English-focused and may perform poorly with multilingual or Hinglish conversations.
- Each backend worker maintains its own cached model instance.
- Production memory requirements depend on workload and concurrency.
- Rebuilding embeddings does not automatically remove orphaned vectors.

Ollama remains the current text generation provider.

## Backend setup

From the repository root in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and replace the example `DJANGO_SECRET_KEY` with a randomly generated local key. For example, from `backend/`:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

`DJANGO_DEBUG=True` in the example is for local development only. Do not expose a debug server or use the example key outside a local environment. `DJANGO_DEBUG` defaults to `False` if omitted. `OLLAMA_MODEL` must name a model that is available to the local Ollama service.

## Database setup

Run these commands from `backend/` after installing the requirements and configuring `.env`:

```powershell
python manage.py check
python manage.py migrate
```

## LLM Configuration

ChatPersona separates text generation from its core
application logic through `llm_client.py`.

Current supported provider: Ollama.

Environment variables:

- LLM_PROVIDER=ollama
- OLLAMA_MODEL=qwen3:1.7b

The provider interface supports future extensions
without modifying the response generator.

## Production Configuration

ChatPersona supports environment-based configuration
for local development and production deployments.

Production components:

- Gunicorn WSGI server
- WhiteNoise static file serving
- Secure session and CSRF cookies
- Configurable allowed hosts and trusted origins
- Configurable SQLite and ChromaDB storage paths

Production requirements:

- DJANGO_DEBUG=False
- Strong DJANGO_SECRET_KEY
- Correct allowed hosts and trusted origins
- Persistent database storage
- HTTPS-enabled hosting

HTTPS redirection, HSTS and trusted proxy configuration
must be finalized according to the hosting environment.

Production email delivery and hosted LLM inference
are not yet configured.

## Run the application

In one terminal, from `backend/`:

```powershell
python manage.py runserver 8000
```

In a second terminal, from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). Keep Django and Ollama running while using the app.

## Tests and frontend checks

From `backend/`, run the backend system check and complete test suite:

```powershell
python manage.py check
python manage.py test
```

From `frontend/`, run ESLint and create a production build:

```powershell
npm run lint
npm run build
```

The frontend currently has no separate automated test script.

## Privacy, consent and AI limitations

Only upload a conversation when you have permission to process it. The consent checkbox records the uploader's confirmation; it does not independently verify other participants' permission. Uploaded text is parsed to create profiles; the original export is not saved as an uploaded file. The database retains import metadata, consent details, profiles and chat history. User chat messages are also stored in local ChromaDB for semantic retrieval.

Persona responses are AI-generated simulations and can be inaccurate or produce unsupported statements. They are not the real participants and should not be used to infer facts about them. Data is stored locally in the configured SQLite and ChromaDB paths; deleting a record in the app is not a substitute for checking backups or other copies.

## Known limitations and status

- The importer supports WhatsApp `.txt` exports only and has a 5 MB limit; variations in export formatting may not parse.
- The app expects a local Ollama service and downloaded models.
- SQLite and local ChromaDB suit a small demo, not a multi-user production deployment.
- This repository is a development/portfolio project. No production deployment is documented or verified.
