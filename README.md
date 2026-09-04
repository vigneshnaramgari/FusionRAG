# Fusion RAG - Multi-Modal RAG

A full-stack **multimodal Retrieval-Augmented Generation (RAG)** application that lets users search and generate grounded answers across **text, images, audio, and video**.

## Overview

Fusion RAG provides an end-to-end workflow for:

1. Uploading mixed-media files.
2. Processing each file type through a dedicated ingestion pipeline.
3. Creating searchable embeddings and metadata.
4. Retrieving relevant evidence from one or more modalities.
5. Inspecting the retrieved evidence in the UI.
6. Generating grounded answers with an LLM or vision-capable model (VLM).

Unlike a traditional text-only RAG application, this system treats images, audio, and video as first-class searchable content.

## Key Features

- **Multimodal ingestion** for text, images, audio, and video.
- **Asynchronous processing** with Celery and Redis.
- **Vector search** with Qdrant.
- **CLIP embeddings** for text and images.
- **Whisper transcription** for audio and video.
- **Video keyframe extraction** every 5 seconds.
- **Cross-modal retrieval** from multiple collections through one query interface.
- **Evidence-first generation** so answers are based on retrieved context.
- **Visual evidence previews** for images and video keyframes.
- **Retrieve-only mode** for inspecting search results before generation.
- **Streaming answers** from the configured model.
- **Modality filters** and configurable top-k retrieval in the frontend.
- **Optional VLM support** for sending retrieved visual evidence to the generation model.

## What Makes This Project Different?

The main idea is not simply supporting multiple file extensions. The project combines different media types into a single retrieval and question-answering workflow.

### Main novelty points

- **True multimodal ingestion:** each modality has its own processing pipeline.
- **Dual video understanding:** videos are indexed using both speech transcripts and visual keyframes.
- **Cross-modal retrieval:** one query can search text, image, audio, and video evidence.
- **Evidence visualization:** retrieved images and video frames are displayed directly instead of being represented only by filenames.
- **VLM-ready generation:** supported vision models can receive retrieved visual evidence.
- **Retrieval calibration:** mixed-modal ranking includes additional lexical reranking for text-like results to reduce noisy false positives.

In short, this project moves beyond a typical **"chat with PDFs"** demo toward a practical multimodal search-and-answer system.

## Architecture

```mermaid
flowchart LR
    U["User"] --> F["React Frontend"]
    F --> B["FastAPI Backend"]

    B --> C["Celery Worker"]
    B --> Q["Qdrant"]
    B --> R["Redis"]

    C --> R
    C --> Q
    C --> E["CLIP + Whisper"]

    B --> L["LiteLLM Router"]
    L --> G["Groq / OpenAI / Anthropic / Ollama"]
```

### Main Services

| Service | Technology | Purpose |
|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS | User interface |
| Backend API | FastAPI | Upload, retrieval, and generation API |
| Background jobs | Celery | Asynchronous ingestion |
| Task broker/state | Redis | Celery messaging and task results |
| Vector database | Qdrant | Embedding storage and similarity search |
| Embeddings | Hugging Face CLIP | Text/image embeddings |
| Speech-to-text | Whisper base | Audio/video transcription |
| LLM gateway | LiteLLM | Model/provider routing |
| Deployment | Docker Compose | Local multi-service deployment |

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind, Lucide, clsx |
| Backend API | FastAPI, Uvicorn, Pydantic |
| Background jobs | Celery, Redis, Flower |
| Vector search | Qdrant |
| Embeddings | `openai/clip-vit-base-patch32` |
| Speech | Whisper base |
| Image/video processing | Pillow, MoviePy |
| LLM gateway | LiteLLM |
| Supported providers | Groq, OpenAI, Anthropic, Ollama |
| Packaging | Docker Compose |

## How It Works

### 1. Ingestion

Each modality follows its own ingestion path.

#### Text

- PDFs and text-like files are read and split into chunks.
- Chunks are embedded with the CLIP text encoder.
- Embeddings are stored in the `text` collection.

#### Images

- Images are loaded with PIL.
- Images are embedded with the CLIP image encoder.
- Base64 preview metadata is stored for frontend rendering.
- Embeddings are stored in the `image` collection.

#### Audio

- Audio is transcribed with Whisper.
- Transcript segments are embedded with the CLIP text encoder.
- Embeddings are stored in the `audio` collection.

#### Video

- The audio track is extracted when present.
- Speech is converted into transcript chunks.
- Keyframes are extracted every 5 seconds.
- Transcript chunks and keyframes are stored in the `video` collection.

### 2. Retrieval

When a user searches:

1. The user enters a query and selects the desired modalities.
2. The backend converts the query into a CLIP text vector.
3. Qdrant is searched across the selected collections.
4. Results are merged and reranked.
5. The top-k results are returned to the frontend.

### Current Retrieval Behavior

- The default `score_threshold` is `0.0`.
- Mixed-modality retrieval does not blindly rely on raw CLIP scores.
- Text-like results receive lexical reranking to reduce noisy false positives.
- Images and video frames can remain visible in the top-k results.

### 3. Generation

When the user requests an answer:

1. Retrieved evidence is converted into a context block.
2. The backend sends the query and retrieved context to the configured model.
3. The response is streamed back to the frontend.
4. If a supported vision-capable model is configured, retrieved images and video frames can also be sent as image inputs.

## Frontend Experience

The frontend is organized around three main actions:

1. **Ingest data**
2. **Inspect retrieved evidence**
3. **Generate an answer**

### Current UI Capabilities

- Drag-and-drop upload panel.
- Background ingestion job list with progress/status.
- Modality filters for text, image, audio, and video.
- Configurable top-k slider.
- Separate tabs for:
  - Retrieved chunks.
  - LLM answer.
- Image previews.
- Video keyframe previews.
- Timestamps for audio/video chunks.
- Page numbers for PDF text chunks.
- Markdown-like rendering for model responses.

## Supported File Types

### Text

`.txt`, `.md`, `.pdf`, `.json`, `.csv`, `.html`, `.htm`, `.xml`

### Images

`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.bmp`

### Audio

`.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`

### Video

`.mp4`, `.mov`, `.avi`, `.mkv`, `.webm`

## Current Model Configuration

The current default configuration is:

```env
LLM_PROVIDER=groq
LLM_MODEL=compound
```

`compound` is suitable as a general text-generation path, but it is not the best option when true image understanding is required.

### Recommended Groq Vision Model

For Groq-based visual understanding, use:

```env
LLM_PROVIDER=groq
LLM_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
```

The backend already supports sending retrieved images and video frames to the generation request when a supported vision-capable model is configured.

## Running the Project

Docker Compose is the recommended way to run the complete stack.

Docker provides the application containers, Redis, Qdrant, shared upload storage, and the system packages required for audio/video processing.

The project can also be run without Docker, but Redis, Qdrant, FFmpeg, Python, and Node.js must then be installed and started separately.

### Option A: Run with Docker Compose

#### 1. Configure the environment

Create `backend/.env`:

```env
LLM_PROVIDER=groq
LLM_MODEL=compound
GROQ_API_KEY=your_key_here

HF_CLIP_MODEL_ID=openai/clip-vit-base-patch32

QDRANT_HOST=qdrant
QDRANT_PORT=6333

REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1

UPLOAD_DIR=/app/uploads
MAX_UPLOAD_MB=500
```

For vision-capable answer generation on Groq, change the model:

```env
LLM_PROVIDER=groq
LLM_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
```

> Keep API keys in `backend/.env`. Do not commit this file to the repository.

#### 2. Build and start the stack

```bash
docker compose up --build
```

To run in detached mode:

```bash
docker compose up --build -d
```

To stop the stack:

```bash
docker compose down
```

### Docker Services

| Service | Purpose | Port |
|---|---|---:|
| `frontend` | React/Vite development UI | `3000` |
| `backend` | FastAPI API | `8000` |
| `celery_worker` | Background ingestion jobs | — |
| `redis` | Celery broker and task results | `6379` |
| `qdrant` | Vector database | `6333` |
| `celery_flower` | Optional Celery monitoring UI | `5555` |

### Docker Data and Volumes

Qdrant data, Redis data, and uploaded files are stored in named Docker volumes.

Running:

```bash
docker compose down
```

does **not** remove these volumes.

Use the following only when you intentionally want to delete indexed data, Redis data, and uploads:

```bash
docker compose down -v
```

## Option B: Run Without Docker

### Prerequisites

Install and start:

- Python 3.11
- Node.js 20 or newer
- Redis 7 or newer
- Qdrant on `localhost:6333`
- FFmpeg available on `PATH`

### 1. Configure the environment

For a native installation, use local service addresses:

```env
QDRANT_HOST=localhost
QDRANT_PORT=6333

REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

UPLOAD_DIR=./uploads
```

Keep the remaining model/provider settings in `backend/.env`.

### 2. Install Python dependencies

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

### 3. Start the backend and Celery worker

Run these in separate terminals:

```bash
cd backend
uvicorn main:app --reload --port 8000
```

```bash
cd backend
celery -A tasks.celery_app worker --loglevel=info --concurrency=2
```

### 4. Start the frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend uses the Vite development proxy and forwards `/api` requests to:

```text
http://localhost:8000
```

If the API runs at a different address, set `VITE_API_URL`.

The API and Celery worker must use compatible `.env` values and be able to reach the same Redis and Qdrant instances.

## Accessing the Application

When the stack is running:

| Component | URL |
|---|---|
| Frontend | `http://localhost:3000` |
| Backend API | `http://localhost:8000` |
| API documentation | `http://localhost:8000/docs` |
| Flower | `http://localhost:5555` |
| Qdrant | `http://localhost:6333` |

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/info` | `GET` | Return provider/model information |
| `/api/ingest` | `POST` | Upload a file and queue ingestion |
| `/api/task/{task_id}` | `GET` | Get ingestion task status |
| `/api/retrieve` | `POST` | Retrieve relevant chunks |
| `/api/generate` | `POST` | Retrieve evidence and generate an answer |
| `/health` | `GET` | Basic upload-directory health check |

## Project Structure

```text
backend/
├── embeddings/
├── ingestion/
├── llm/
├── models/
├── tasks/
├── vector_store/
├── config.py
├── main.py
└── requirements.txt

frontend/
├── src/
│   ├── api/
│   ├── components/
│   └── App.tsx
└── package.json

docker-compose.yml
```

## Recent Improvements

The project already includes several important improvements:

- Lowered the default retrieval threshold so relevant image results are less likely to be filtered out.
- Improved mixed-modal ranking so unrelated text is less likely to dominate image retrieval.
- Added image previews for retrieved evidence.
- Added video keyframe previews.
- Made video ingestion tolerant of silent videos.
- Improved answer formatting through better prompt instructions.
- Improved frontend rendering of markdown-like model output.
- Removed misleading confidence/score badges from the frontend.

## Current Limitations

The project is functional, but several areas still need improvement:

- Text retrieval uses CLIP, which is not ideal for long-document semantic search.
- Cross-modality scores are not perfectly calibrated.
- Video transcript chunks and keyframes share one collection.
- There is currently no authentication or user isolation.
- Health checks are minimal.
- Recreating a collection after an embedding-dimension mismatch can delete indexed data.

## Recommended Next Steps

For future development:

1. Move text retrieval to a dedicated text embedding model.
2. Reindex the text collection.
3. Add hybrid retrieval for text.
4. Improve multimodal reranking.
5. Add automated tests for retrieval quality.
6. Harden the application for production use.

## Best Demo Flow

If you are presenting this project, use the following sequence:

1. **Ingest mixed media** — upload text, images, audio, and video.
2. **Show multimodal retrieval** — demonstrate evidence coming from different modalities.
3. **Show visual evidence** — display retrieved images and video frames directly in the UI.
4. **Generate a grounded answer** — show how the retrieved evidence is used by the model.
5. **Explain the engineering challenge** — discuss the retrieval-ranking issues that were fixed and why multimodal ranking is difficult.

This demo flow makes the project's main value proposition visible quickly: **one RAG system that can retrieve and reason over multiple media types.**
