# DP AI Agent

A document-based Retrieval-Augmented Generation (RAG) application built
with Python, LangChain, Qdrant, Hugging Face embeddings, Gemini, and
FastAPI.

The application retrieves relevant passages from an existing Qdrant
vector collection and uses Gemini to generate answers grounded in the
retrieved document content.

## Features

- Load PDF documents into LangChain `Document` objects.
- Split documents into smaller chunks.
- Generate embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
- Store and retrieve document vectors using Qdrant.
- Search the existing vector collection without calling the LLM.
- Generate context-grounded answers using Gemini through its
  OpenAI-compatible API.
- Expose RAG search and chat functionality through FastAPI.
- Return source information, including document path and page number.

## Technology Stack

Component Technology

---

Language Python 3.12
Package and environment management uv
API framework FastAPI
ASGI server Uvicorn
RAG framework LangChain
Embedding model `sentence-transformers/all-MiniLM-L6-v2`
Vector database Qdrant
LLM Gemini (`gemini-3.5-flash-lite`)
LLM client OpenAI Python SDK
PDF loading LangChain PDF loader
Containerization Docker Compose

## Project Structure

```text
dp-ai-agent/
├── data/
│   ├── pdf/
│   └── text_files/
├── src/
│   └── dp_ai_agent/
│       ├── __init__.py
│       ├── app.py
│       ├── data_loader.py
│       ├── embedding.py
│       ├── main.py
│       └── search.py
├── .env
├── .gitignore
├── .python-version
├── docker-compose.yml
├── pyproject.toml
├── README.md
└── uv.lock
```

> `indexing_docs.py` is not part of the current application workflow.
> The API connects to the already-indexed Qdrant collection.

## Prerequisites

Install or prepare the following:

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- A Gemini API key

## Setup

### 1. Clone the repository

```powershell
git clone <your-repository-url>
cd dp-ai-agent
```

### 2. Select Python 3.12

The project uses a `.python-version` file containing:

```text
3.12
```

The `pyproject.toml` should specify a compatible Python range, for
example:

```toml
requires-python = ">=3.12,<3.13"
```

Install Python 3.12 if it is not already available:

```powershell
uv python install 3.12
```

### 3. Install project dependencies

```powershell
uv sync
```

`uv sync` creates or updates the project's `.venv` environment and
installs dependencies from the project configuration and lockfile.

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Do not commit `.env` or expose your API key. Keep `.env` in
`.gitignore`.

## Start Qdrant

The current `docker-compose.yml` exposes Qdrant's HTTP API on port
`6333`.

Start Qdrant:

```powershell
docker compose up -d
```

Check the container:

```powershell
docker compose ps
```

Check Qdrant collections:

```powershell
Invoke-RestMethod http://localhost:6333/collections
```

The application is configured to use this existing collection:

```text
dp-ai-vector-docs
```

The collection must already contain vectors generated with the same
embedding model used by the application. The API does not index or
recreate the collection.

Qdrant dashboard:

http://localhost:6333/dashboard

## Run the FastAPI application

From the project root, run:

```powershell
uv run uvicorn dp_ai_agent.app:app --reload
```

The API will be available at:

- API base URL: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

### Health check

**GET** `/health`

Checks whether the API is running and the RAG service has initialized.

Example:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

### Chat

**POST** `/chat`

Retrieves relevant document chunks, sends the context and question to
Gemini, and returns an answer with source information.

Request:

```json
{
  "question": "What is an Importer Exporter Code?"
}
```

Example PowerShell request:

```powershell
$body = @{
    question = "What is an Importer Exporter Code?"
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri http://127.0.0.1:8000/chat `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

The response contains:

- `question`: the submitted question
- `answer`: the generated answer
- `sources`: retrieved passages with page and source metadata

### Search

**POST** `/search`

Searches Qdrant and returns relevant document chunks without calling
Gemini.

Request:

```json
{
  "question": "What is an Importer Exporter Code?"
}
```

This endpoint is useful for testing retrieval quality separately from
answer generation.

## Run the optional console application

If the console entry point is configured in `pyproject.toml`, run:

```powershell
uv run dp-ai-agent
```

The interactive RAG console, if retained in `RAGSearch`, can also be
invoked from a small module or script that initializes `RAGSearch` and
calls its `chat()` method.

## How the RAG Flow Works

1.  The client submits a question to the FastAPI endpoint.
2.  The `RAGSearch` class converts the question into an embedding
    through the configured Hugging Face embedding model.
3.  Qdrant searches the `dp-ai-vector-docs` collection for similar
    vectors.
4.  The application builds context from the retrieved passages,
    including page numbers and source paths.
5.  Gemini receives the question and retrieved context.
6.  The API returns the generated answer and the retrieved source
    information.

## Important Configuration

The current application configuration uses:

Setting Current value

---

Python 3.12
Qdrant URL `http://localhost:6333`
Qdrant collection `dp-ai-vector-docs`
Embedding model `sentence-transformers/all-MiniLM-L6-v2`
Embedding dimensions 384
Gemini model `gemini-3.5-flash-lite`
Default retrieval count 3

If you change the embedding model, make sure the query embedding model
matches the model used to index the collection. A different vector
dimension or embedding space requires a separately prepared collection
and re-indexing.

## Development Notes

- Run commands from the project root so `uv` uses the correct project
  environment.
- Use `uv add <package>` to add dependencies and update the project
  configuration and lockfile.
- Use `uv sync` after changing dependencies or when setting up the
  project on another machine.
- The embedding model is loaded when the RAG service initializes.
  Avoid initializing it separately for every request.
- The current API uses synchronous retrieval and LLM calls. Review
  concurrency, timeouts, authentication, and rate limiting before
  production deployment.
- Do not expose Qdrant or the API publicly without appropriate network
  and access controls.

## Troubleshooting

### Qdrant connection error

Confirm Docker is running:

```powershell
docker compose ps
```

Then check:

```powershell
Invoke-RestMethod http://localhost:6333/collections
```

### Collection not found

Confirm that `dp-ai-vector-docs` exists and that it contains the indexed
vectors. The API connects to an existing collection; it does not create
or populate it.

### Gemini API key missing

Confirm that `.env` exists in the project root and contains
`GEMINI_API_KEY`. Do not print or share the key when debugging.

### Python or package version mismatch

Check the interpreter used by the project:

```powershell
uv run python --version
uv run python -c "import sys; print(sys.executable)"
```

## License

Add the license terms applicable to this project before distributing it.
