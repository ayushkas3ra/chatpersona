# ChatPersona

ChatPersona is a full-stack AI application that analyzes WhatsApp conversation exports to create communication-style personas and enables authenticated users to interact with AI-generated simulations.

These simulations do not represent the actual participants.

**Deployment:** https://chatpersona.up.railway.app

## Features

- Session-based authentication with CSRF protection.
- WhatsApp conversation import with participant consent confirmation.
- Automated communication-style analysis.
- AI-generated persona conversations.
- Retrieval-augmented generation (RAG) using semantic memory.
- Persistent conversation history.
- Persona and conversation management.
- API rate limiting and persistent daily request quotas.
- Responsive, WhatsApp-inspired interface.
- Local and hosted LLM provider abstraction.
- Docker-based deployment and automated CI validation.

## Technology Stack

| Layer             | Technology                                |
| ----------------- | ----------------------------------------- |
| Frontend          | React, JavaScript, Vite, CSS              |
| Backend           | Python, Django, Django REST Framework     |
| Authentication    | Django sessions                           |
| Database          | SQLite                                    |
| Vector database   | ChromaDB                                  |
| Embeddings        | FastEmbed, ONNX Runtime                   |
| Embedding model   | all-MiniLM-L6-v2                          |
| Local inference   | Ollama                                    |
| Hosted inference  | OpenAI-compatible API adapter using HTTPX |
| Production server | Gunicorn                                  |
| Static files      | WhiteNoise                                |
| Containerization  | Docker                                    |
| CI/CD             | GitHub Actions                            |
| Hosting           | Railway                                   |

## Architecture

ChatPersona uses a single-origin production architecture. React is compiled into static assets and served alongside the Django REST API.

The frontend and backend remain separate codebases while sharing the same production domain.

### Request flow

1. React sends an authenticated request to the Django REST API.
2. Django validates the request, persona ownership and usage quotas.
3. FastEmbed generates a query embedding.
4. ChromaDB retrieves relevant persona-scoped memories.
5. The response generator constructs the LLM prompt.
6. The configured inference adapter generates a response.
7. Conversation messages are persisted in SQLite.
8. User message embeddings are stored in ChromaDB.
9. The generated response is returned to the frontend.

### Production architecture

- React production build served through Django and WhiteNoise.
- Gunicorn handles incoming HTTP requests.
- SQLite, ChromaDB and the embedding model cache use persistent storage.
- Text generation is abstracted through `llm_client.py`.
- Railway provides public HTTPS access and deployment infrastructure.

## Project Structure

    chatpersona/
    ├── backend/
    │   ├── accounts/
    │   ├── chat/
    │   ├── config/
    │   ├── chat_parser.py
    │   ├── personality_analyzer.py
    │   ├── response_generator.py
    │   ├── llm_client.py
    │   ├── vector_memory.py
    │   ├── requirements.txt
    │   └── manage.py
    ├── frontend/
    │   ├── src/
    │   ├── public/
    │   └── package.json
    ├── .github/workflows/
    ├── Dockerfile
    ├── entrypoint.sh
    └── README.md

## Local Development

### Prerequisites

- Python
- Node.js and npm
- Ollama

### Backend setup

From the repository root using PowerShell:

    cd backend
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    Copy-Item .env.example .env

Generate a Django secret key:

    python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

Configure the generated key in `backend/.env`.

Example local configuration:

    DJANGO_SECRET_KEY=<generated-secret>
    DJANGO_DEBUG=True
    LLM_PROVIDER=ollama
    OLLAMA_MODEL=qwen3:1.7b

Never commit real environment files or API credentials.

### Local LLM setup

Download the recommended model:

    ollama pull qwen3:1.7b

An optional alternative is:

    ollama pull llama3.2:3b

Ensure Ollama is running before using chat functionality.

### Database initialization

    python manage.py check
    python manage.py migrate

### Start the backend

    python manage.py runserver 8000

### Start the frontend

In a separate terminal, from the repository root:

    cd frontend
    npm ci
    npm run dev

Open `http://localhost:5173`.

Vite proxies local `/api` requests to Django at `http://127.0.0.1:8000`.

## Semantic Memory

ChatPersona uses local embeddings for retrieval-augmented generation.

- Model: `sentence-transformers/all-MiniLM-L6-v2`
- Dimensions: 384
- Runtime: ONNX Runtime
- Vector storage: ChromaDB
- Initialization: Lazy loading with per-process caching

The embedding model is downloaded automatically on first use. Subsequent embedding inference runs locally without an external embedding API.

Retrieval is scoped to the selected persona, and retrieved message IDs are validated against SQLite.

### Rebuilding embeddings

Stop the application and back up the databases before running:

    python manage.py rebuild_embeddings

The command uses deterministic IDs and upserts to avoid duplicate records.

Legacy nomic-embed-text embeddings are stored separately and are not used for current retrieval.

## LLM Architecture

The inference adapter separates text generation from application logic.

Supported adapter modes:

- `ollama`: Local text generation.
- `hosted`: OpenAI-compatible HTTP inference.

Hosted configuration is environment-based. Credentials remain on the backend and are never included in the frontend bundle.

External inference requires an eligible provider account, appropriate usage permissions and acceptable data-processing terms.

## API Overview

| Method | Endpoint                      | Purpose               |
| ------ | ----------------------------- | --------------------- |
| GET    | `/health/`                    | Application readiness |
| GET    | `/api/auth/csrf/`             | CSRF initialization   |
| POST   | `/api/auth/register/`         | Register account      |
| POST   | `/api/auth/login/`            | Authenticate          |
| POST   | `/api/auth/logout/`           | End session           |
| GET    | `/api/auth/me/`               | Current user          |
| POST   | `/api/uploads/`               | Import conversation   |
| GET    | `/api/imports/`               | List imports          |
| GET    | `/api/personas/`              | List personas         |
| GET    | `/api/history/`               | Retrieve chat history |
| POST   | `/api/chat/`                  | Generate response     |
| DELETE | `/api/personas/<id>/`         | Delete persona        |
| DELETE | `/api/imports/<id>/`          | Delete import         |
| DELETE | `/api/personas/<id>/history/` | Clear conversation    |

## Rate Limiting and Quotas

| Operation                    | Default limit           |
| ---------------------------- | ----------------------- |
| Registration                 | 1 request/hour/IP       |
| Login                        | 10 requests/minute/IP   |
| Chat                         | 10 requests/minute/user |
| Upload                       | 5 requests/hour/user    |
| Daily user chat quota        | 100 requests            |
| Daily application chat quota | 1000 requests           |

Daily quotas are configurable through `CHAT_DAILY_USER_LIMIT` and `CHAT_DAILY_APP_LIMIT`.

Daily usage is persisted in SQLite. Failed inference attempts count toward quotas. Quota exhaustion returns HTTP 429 with a Retry-After header.

Short-term throttling uses Django's local-memory cache. Its counters are not shared across worker processes and do not survive process restarts.

Forwarded client IP headers are ignored by default. Trusted proxy configuration must be verified before enabling forwarded-IP handling.

## Docker Deployment

The application uses a multi-stage Docker build:

1. Install frontend dependencies and compile React.
2. Install backend dependencies in a Python production image.
3. Copy the compiled frontend into the production image.
4. Collect static files.
5. Apply database migrations at startup.
6. Start Gunicorn on the assigned port.

Node.js is required during the build stage but not in the final runtime container.

### Production environment

Production configuration requires:

- A strong, unique `DJANGO_SECRET_KEY`.
- `DJANGO_DEBUG=False`.
- Correct allowed hosts and trusted origins.
- HTTPS-enabled hosting.
- Persistent storage.
- Appropriate inference provider configuration.

See `backend/.env.example` for configuration options.

### Persistent storage

The Railway deployment uses a volume mounted at `/var/data`.

| Component       | Path                        |
| --------------- | --------------------------- |
| SQLite          | `/var/data/db.sqlite3`      |
| ChromaDB        | `/var/data/chroma_db`       |
| FastEmbed cache | `/var/data/fastembed_cache` |

Persisting the embedding cache avoids downloading the model again after container replacement.

### Health check

The application exposes:

    GET /health/

Expected response:

    {"status": "ok"}

The endpoint is used for Railway deployment readiness checks. It does not perform database queries or AI inference and is not a comprehensive dependency health check.

## Testing and Continuous Integration

### Backend

From the backend directory:

    python manage.py check
    python manage.py test

Use an isolated ChromaDB path when running tests to avoid modifying application data.

### Frontend

From the frontend directory:

    npm ci
    npm run lint
    npm run build

### GitHub Actions

The Docker CI workflow validates:

- Production container builds.
- Application startup and HTTP responsiveness.
- Linux embedding inference.
- Embedding dimensions.
- Container memory and CPU constraints.

### Verified milestones

- Backend regression test suite passed.
- Frontend lint and production build passed.
- Docker startup and embedding smoke tests passed.
- Production authentication and logout verified.
- SQLite data retention across redeployments verified.
- Persistent volume configuration verified.
- Public health endpoint verified.

## Security and Privacy

- Session-based authentication and CSRF protection.
- Persona-scoped authorization and memory retrieval.
- Secure production cookie configuration.
- Upload size validation and consent confirmation.
- Request throttling and persistent daily quotas.
- Environment-based secret management.
- Generic client-facing inference errors.

Only upload synthetic conversations or conversations you have appropriate permission to process.

The consent checkbox records the uploader's confirmation; it does not independently verify participant permission.

Original exports are parsed to create communication profiles rather than retained as uploaded files. Import metadata, profiles, conversation history and semantic memories are stored in the configured databases.

When hosted inference is enabled, prompt data, conversation context and retrieved memories may be transmitted to an external provider. Provider privacy policies and data-processing requirements must be reviewed before processing real conversations.

AI-generated responses may be inaccurate and must not be treated as statements from real participants.

## Known Limitations

- Supports WhatsApp text exports up to 5 MB.
- Some export formatting variations may not parse.
- The embedding model is primarily English-focused.
- SQLite and local ChromaDB are intended for small-scale workloads.
- Each backend worker maintains its own embedding model instance.
- Free hosting may introduce cold starts and resource limitations.
- Rebuilding embeddings does not automatically remove orphaned vectors.
- Production email delivery is not configured.
- HSTS and trusted reverse proxy configuration require further review.
- Sustained production inference performance and vector persistence across redeployments require further validation.
- External inference eligibility and privacy requirements must be resolved before a general public launch.

## Project Status

ChatPersona is a deployed portfolio project demonstrating full-stack development, authentication, semantic retrieval, LLM abstraction, automated testing and container-based deployment.

It is not intended to be a production-grade impersonation service or a replacement for real human communication.
