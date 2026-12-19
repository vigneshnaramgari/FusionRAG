# FusionRAG

FusionRAG is a full-stack multimodal Retrieval-Augmented Generation (RAG) application. It ingests text, images, audio, and video, stores modality-specific embeddings in Qdrant, retrieves relevant evidence, and streams grounded answers from a LiteLLM-supported LLM provider.

The repository is currently designed for a native local workflow on Windows. It uses FastAPI, Celery, Redis, Qdrant, Hugging Face Transformers, Whisper, React, Vite, and Tailwind CSS.

## What the app can do

- Upload text, PDF, image, audio, and video files through a React UI.
- Queue ingestion work in Celery and track task progress from the frontend.
- Chunk text and PDF content, transcribe audio/video with Whisper, and extract video keyframes.
- Store local embeddings in separate Qdrant collections for text, image, audio, and video.
- Search selected modalities with dedicated text embeddings or CLIP embeddings.
- Merge per-modality hits, apply lexical reranking for text-like results, and return source metadata.
- Stream an answer from Groq, OpenAI, Anthropic, or Ollama through LiteLLM.
- Display retrieved chunks, timestamps, PDF pages, and image/video previews.

## Architecture

```mermaid
flowchart LR
    U[User] --> F[React + Vite UI]
    F -->|/api requests| B[FastAPI]
    B -->|enqueue| C[Celery worker]
    C --> R[Redis broker and result backend]
    C -->|store chunks| Q[Qdrant]
    B -->|retrieve| Q
    C --> E[Text encoder + CLIP + Whisper]
    B --> L[LiteLLM router]
    L --> P[Groq / OpenAI / Anthropic / Ollama]
```

The frontend uses a Vite proxy for `/api`; by default it forwards requests to `http://localhost:8000`.

For a deployed frontend, set `VITE_API_URL` to the public backend origin before running the frontend build. The frontend will call `${VITE_API_URL}/api` instead of the local `/api` proxy.

## Runtime flow

### Ingestion

1. The frontend uploads a file to `POST /api/ingest`.
2. FastAPI validates the extension and size, saves it under `UPLOAD_DIR`, and dispatches a modality-specific Celery task.
3. The worker extracts chunks:
   - Text/PDF: sentence-oriented chunks with overlap.
   - Image: one image chunk with its base64 representation.
   - Audio: Whisper transcript segments.
   - Video: Whisper transcript segments plus keyframes sampled every five seconds.
4. The worker embeds the chunks and upserts them into the matching Qdrant collection.
5. The frontend polls `GET /api/task/{task_id}` for progress and completion.

Uploaded files are deleted by the worker after processing, including when task execution fails.

### Retrieval

1. The frontend sends a query, selected modalities, `top_k`, and optional score threshold.
2. The backend creates:
   - A dedicated sentence-transformer vector for text retrieval.
   - A CLIP text vector for image, audio, and video retrieval.
3. Qdrant searches each selected collection.
4. Hits are merged and reranked:
   - Text, audio, and video transcript hits receive a lexical score boost.
   - Hits with no lexical match are heavily downweighted.
   - Non-text-like hits retain their raw CLIP score.
5. The top results are returned with source file, modality, timestamps/pages, and image data where available.

### Generation

1. The backend performs retrieval using the same query and modality filters.
2. Retrieved payloads are converted into a numbered context prompt.
3. LiteLLM generates a response with the configured provider/model.
4. The frontend consumes the backend's Server-Sent Events stream.

Vision input is only enabled for a configured model name containing `llama-4-scout`. For that model, up to five retrieved image data URLs are added to the user message.

## Technology stack

| Layer | Main technologies |
|---|---|
| Frontend | React 18, TypeScript, Vite 5, Tailwind CSS 3, Lucide |
| API | FastAPI, Pydantic 2, Uvicorn |
| Tasks | Celery 5, Redis |
| Vector store | Qdrant client 1.9 |
| Text embeddings | Hugging Face Transformers, `sentence-transformers/all-MiniLM-L6-v2` |
| Cross-modal embeddings | Hugging Face Transformers, `openai/clip-vit-base-patch32` |
| Audio/video transcription | OpenAI Whisper (`base` model) |
| Video processing | MoviePy, Pillow, FFmpeg |
| Generation | LiteLLM |

`backend/embeddings/openai_encoder.py` and `backend/cache/redis_client.py` contain reusable OpenAI embedding and Redis query-cache helpers, but neither helper is currently wired into the API flow. The active embedding path is local Hugging Face inference.

## Project structure

```text
FusionRAG/
├── backend/
│   ├── config.py                  # Pydantic settings and .env loading
│   ├── main.py                    # FastAPI routes and retrieval/reranking
│   ├── requirements.txt           # Python dependencies
│   ├── cache/redis_client.py      # Unused Redis cache helper
│   ├── embeddings/
│   │   ├── text_encoder.py        # Dedicated text embeddings
│   │   ├── clip_encoder.py        # CLIP text/image embeddings
│   │   └── openai_encoder.py      # Unused OpenAI embedding helper
│   ├── ingestion/
│   │   ├── text_ingestor.py
│   │   ├── image_ingestor.py
│   │   ├── audio_ingestor.py
│   │   └── video_ingestor.py
│   ├── llm/router.py              # LiteLLM provider/model routing
│   ├── models/schemas.py          # API request/response models
│   ├── tasks/
│   │   ├── celery_app.py
│   │   └── ingest_tasks.py
│   └── vector_store/qdrant_client.py
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts             # /api proxy configuration
│   └── src/
│       ├── App.tsx
│       ├── api/client.ts
│       └── components/
├── start-local.ps1                # Launches backend, worker, and frontend
├── dump.rdb                       # Local Redis runtime artifact
├── storage/                      # Local Qdrant runtime data
└── snapshots/                     # Local Qdrant snapshots
```

The `storage/`, `snapshots/`, `dump.rdb`, `.venv/`, and `frontend/node_modules/` paths are local runtime/development artifacts and are ignored by Git where appropriate.

## Supported file types

The backend recognizes these extensions:

| Modality | Extensions |
|---|---|
| Text | `.txt`, `.md`, `.pdf`, `.json`, `.csv`, `.html`, `.htm`, `.xml` |
| Image | `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.bmp` |
| Audio | `.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg` |
| Video | `.mp4`, `.mov`, `.avi`, `.mkv`, `.webm` |

The frontend file-picker accept list is narrower than the backend list. Drag-and-drop can still submit any file, but the backend will reject unsupported extensions.

## Prerequisites

### Required

- Windows PowerShell
- Python 3.11 recommended
- Node.js 20 or newer
- Redis on `localhost:6379`
- Qdrant HTTP service on `localhost:6333`
- FFmpeg available on `PATH`

The first ingestion or retrieval can download the configured Hugging Face models. Whisper also downloads its `base` model on first use. An internet connection is therefore needed for the initial model downloads.

### LLM provider

Choose one provider and configure its credentials/model:

- Groq: `GROQ_API_KEY`
- OpenAI: `OPENAI_API_KEY`
- Anthropic: `ANTHROPIC_API_KEY`
- Ollama: a running Ollama server at `OLLAMA_BASE_URL`

The backend starts without a provider key, but generation will fail until the selected provider is configured.

## Configuration

Create `backend/.env`. Pydantic loads this file when the backend process starts from `backend/`.

```env
# LLM
LLM_PROVIDER=groq
LLM_MODEL=groq/openai/gpt-oss-20b
GROQ_API_KEY=your_key_here
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434

# Local embedding models
HF_CLIP_MODEL_ID=openai/clip-vit-base-patch32
TEXT_EMBEDDING_MODEL_ID=sentence-transformers/all-MiniLM-L6-v2

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_RECREATE_ON_DIM_MISMATCH=true

# Redis / Celery
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# Upload handling
UPLOAD_DIR=./uploads
MAX_UPLOAD_MB=500
```

Configuration defaults are defined in `backend/config.py`. `QDRANT_RECREATE_ON_DIM_MISMATCH=true` recreates a collection when its vector dimension differs from the configured model; this deletes all points in that collection.

## Local setup

### 1. Create the Python environment

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

If PowerShell blocks activation, use:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
```

### 2. Install frontend dependencies

```powershell
cd frontend
npm ci
cd ..
```

### 3. Start external services

Start Redis and Qdrant locally before starting the app. Ensure FFmpeg is available on `PATH`.

For example, Qdrant can be started with a local Qdrant executable using its default HTTP port `6333`, and Redis with a local Redis server on port `6379`. The repository does not start either service automatically.

### 4. Start the application

The helper script launches three separate PowerShell terminals:

```powershell
./start-local.ps1
```

It starts:

- FastAPI on `http://localhost:8000`
- A Celery worker in Windows-compatible `solo` pool mode
- Vite on `http://localhost:5173`

The script requires `.venv\Scripts\python.exe`, copies the FFmpeg binary bundled by `imageio_ffmpeg` into `.venv\Scripts` if needed, and runs `npm install` if `frontend/node_modules` is missing. It does not install Python dependencies or start Redis/Qdrant.

### Manual startup

Run each command in a separate terminal.

Backend:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Celery worker:

```powershell
cd backend
..\.venv\Scripts\python.exe -m celery -A tasks.celery_app worker --loglevel=info --pool=solo --concurrency=1
```

Frontend:

```powershell
cd frontend
npm run dev -- --host 0.0.0.0
```

Open:

- Frontend: `http://localhost:5173`
- FastAPI docs: `http://localhost:8000/docs`
- FastAPI ReDoc: `http://localhost:8000/redoc`
- Qdrant: `http://localhost:6333`

## API

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/info` | GET | Returns the configured provider, model, and full LiteLLM model string |
| `/api/ingest` | POST | Uploads a file and queues a Celery ingestion task |
| `/api/task/{task_id}` | GET | Returns task state, progress, result, or error |
| `/api/retrieve` | POST | Retrieves and reranks chunks across selected modalities |
| `/api/generate` | POST | Retrieves context and generates an answer; supports SSE streaming |
| `/health` | GET | Checks only whether the upload directory exists |

### Retrieval request

```json
{
  "query": "What are the main findings?",
  "top_k": 5,
  "modalities": ["text", "image", "audio", "video"],
  "score_threshold": 0.0
}
```

`top_k` accepts 1-20. `score_threshold` accepts 0.0-1.0. An empty modality list is not useful because the backend has no collection to search.

### Generation request

```json
{
  "query": "Summarize the evidence",
  "top_k": 5,
  "modalities": ["text", "image", "audio", "video"],
  "score_threshold": 0.0,
  "stream": true,
  "system_prompt": null
}
```

With `stream=true`, the response is `text/event-stream` and sends `data:` lines followed by `data: [DONE]`. With `stream=false`, it returns a JSON `GenerateResponse`.

## Frontend behavior

- The upload panel supports multiple files and polls task status every ten seconds.
- The query panel lets users select modalities and set `top_k` from 1 to 20.
- `Retrieve only` calls `/api/retrieve`.
- `Ask LLM` calls `/api/generate` with streaming enabled and separately retrieves chunks for display.
- The retrieval viewer renders image previews, source names, timestamps, PDF page numbers, and chunk content.
- The answer panel renders headings, lists, bold text, and a streaming cursor.

The frontend does not persist uploads, jobs, queries, or answers across page reloads.

## Implementation caveats

- Redis is required for Celery even though the Redis query-cache helper is not currently used by the API.
- Qdrant must be running before the first vector-store operation. The API itself uses lazy Qdrant initialization so `/docs` can load before Qdrant is available.
- Recreating a Qdrant collection for a vector-size mismatch deletes existing points in that collection.
- Text embeddings and CLIP embeddings have different vector dimensions; the text collection uses the dedicated text model dimension, while image/audio/video use CLIP.
- The `/health` endpoint does not test Redis, Qdrant, model loading, or the LLM provider.
- The active LLM provider is selected only through backend settings; there is no provider-selection API.
- The project has no authentication, authorization, per-user isolation, or upload cleanup policy beyond worker deletion.
- No automated test suite is included.
- The repository is local-development oriented and does not include a production deployment configuration.
- Model loading and Whisper transcription can be slow and resource-intensive.
- The current text embedding model is lightweight; retrieval quality may improve with a larger or domain-tuned model.

## Development commands

Frontend build:

```powershell
cd frontend
npm run build
```

Backend syntax check:

```powershell
python -m compileall backend
```

The frontend build runs TypeScript checking before Vite production bundling.
