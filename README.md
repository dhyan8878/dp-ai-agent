![DP AI Agent Banner](screenshots/dp-ai-agent-banner.png)

# DP AI Agent – Agentic RAG Application

An educational Agentic Retrieval-Augmented Generation (RAG) application built using Python, LangGraph, FastAPI, Google Gemini, Qdrant, PostgreSQL and React.

This project explores agentic workflows for document-based question answering, including conversational context, retrieval evaluation, query rewriting and evidence-grounded answer generation.

## Project Overview

The application uses the **DGFT Niryat Bandhu Scheme Practical Guide (2023–24)** as its primary knowledge source.

Users can ask questions about export procedures and receive answers grounded in the source document, with supporting page references and retrieved text excerpts.

The application also supports conversational follow-up questions, user authentication and persistent conversation history.

## Application Screenshots

### Login

![Application Login](screenshots/login.png)

### Agentic RAG Chat

![Agentic RAG Chat with Source Evidence](screenshots/agentic-rag-chat.png)

## Features

- **Document-based RAG:** Retrieve relevant PDF document chunks using vector similarity search.
- **Agentic RAG:** Orchestrate retrieval and answer-generation workflows using LangGraph.
- **Contextual question rewriting:** Understand follow-up questions using previous conversation messages.
- **Retrieval evaluation:** Evaluate retrieved passages before generating answers.
- **Query rewriting:** Retry retrieval when relevant evidence is insufficient.
- **Grounded answer generation:** Generate answers using retrieved document context.
- **Source evidence:** Display document names, page numbers and retrieved text excerpts.
- **User authentication:** Registration and JWT-based login.
- **Conversation management:** Create, reopen and delete conversations.
- **Persistent conversation history:** Store messages and assistant metadata in PostgreSQL.
- **React chat interface:** Markdown rendering and expandable source evidence.

## Technology Stack

| Component              | Technology            |
| ---------------------- | --------------------- |
| Language               | Python 3.12+          |
| Backend API            | FastAPI               |
| Agent orchestration    | LangGraph             |
| LLM                    | Google Gemini         |
| Embeddings             | Sentence Transformers |
| Embedding model        | all-MiniLM-L6-v2      |
| Vector database        | Qdrant                |
| Relational database    | PostgreSQL            |
| ORM                    | SQLAlchemy            |
| Frontend               | React + Vite          |
| UI framework           | Bootstrap             |
| Icons                  | Bootstrap Icons       |
| Python package manager | uv                    |
| Containerization       | Docker                |

## Architecture

### Agentic RAG workflow

The application uses a LangGraph workflow consisting of the following stages:

1. **Contextualize Question:** Convert follow-up questions into standalone questions using conversation history.
2. **Retrieve Documents:** Search Qdrant for relevant document chunks.
3. **Evaluate Retrieval:** Evaluate the relevance of retrieved passages.
4. **Conditional Routing:** Decide whether to generate an answer or retry retrieval.
5. **Rewrite Query:** Rewrite the search query when relevant evidence is insufficient.
6. **Generate Answer:** Generate an answer using relevant retrieved passages and preserve source references.

### Workflow diagram

```mermaid
flowchart TD
    A([User Question]) --> B[Contextualize Question]
    B --> C[Retrieve Documents]
    C --> D[Evaluate Retrieval]
    D --> E{Relevant Documents?}
    E -->|Yes| F[Generate Answer]
    E -->|No| G[Rewrite Query]
    G --> C
    F --> H[Return Answer and Sources]
    H --> I[(PostgreSQL)]
```

### Conversational flow

Conversation history is stored in PostgreSQL.

For an existing conversation:

1. Retrieve previous messages.
2. Pass conversation history into the LangGraph state.
3. Contextualize the latest user question.
4. Retrieve relevant document chunks using the contextualized question.
5. Generate an evidence-grounded response.
6. Save the new question, answer and source metadata.

## Project Structure

```text
dp-ai-agent/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── migrations/
│
├── qdrant-backup/
│
├── scripts/
│
├── src/
│   └── dp_ai_agent/
│       ├── agents/
│       ├── auth/
│       ├── database/
│       ├── documents/
│       ├── services/
│       ├── app.py
│       ├── check_ssl.py
│       ├── data_loader.py
│       ├── embedding.py
│       ├── indexing_docs.py
│       ├── logger.py
│       ├── main.py
│       ├── memory_store.py
│       ├── search.py
│       ├── test_agent.py
│       └── test_memory.py
│
├── tests/
├── .env
├── .gitignore
├── pyproject.toml
└── README.md
```

## Prerequisites

- Python 3.12+
- Node.js and npm
- Docker Desktop
- PostgreSQL
- Qdrant
- Google Gemini API key

## Configuration

Create a `.env` file in the repository root.

Configure the required environment variables according to your application:

```env
GEMINI_API_KEY=your_gemini_api_key

DATABASE_URL=your_postgresql_connection_string

QDRANT_URL=http://localhost:6333

FRONTEND_URLS=http://localhost:5173,http://127.0.0.1:5173
```

Additional environment variables may be required depending on your database and authentication configuration.

**Security:** Never commit `.env` files, passwords, JWT secrets or API keys to GitHub.

## Running the Application

### 1. Start Qdrant

Start your Qdrant Docker container.

Default local URL:

```text
http://localhost:6333
```

Ensure the existing collection and indexed documents are available.

### 2. Set up the Python environment

Open a terminal in the repository root:

```powershell
uv sync
```

This installs the dependencies defined in `pyproject.toml`.

### 3. Start the FastAPI backend

From the repository root:

```powershell
uv run uvicorn dp_ai_agent.app:app --reload
```

This assumes `app.py` exposes the FastAPI instance as `app` and the package is available through your project's configured Python path.

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 4. Start the React frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the application:

```text
http://localhost:5173
```

## API Endpoints

| Method | Endpoint                       | Description                    |
| ------ | ------------------------------ | ------------------------------ |
| POST   | `/auth/register`               | Register a user                |
| POST   | `/auth/login`                  | Authenticate and obtain JWT    |
| GET    | `/auth/me`                     | Retrieve current user          |
| POST   | `/chat`                        | Submit a question              |
| GET    | `/conversations`               | List conversations             |
| GET    | `/conversations/{id}/messages` | Retrieve conversation messages |
| DELETE | `/conversations/{id}`          | Delete a conversation          |

Authenticated endpoints require a Bearer token.

## Source Evidence

Each answer can display supporting evidence retrieved from the source PDF.

Evidence includes:

- Source document name
- PDF page number
- Retrieved text excerpt

This helps users inspect the source information behind generated answers.

## Learning Objectives

This project explores:

- Retrieval-Augmented Generation
- Embeddings and vector databases
- Semantic similarity search
- LangGraph state management
- Agentic workflows
- Conditional graph execution
- Retrieval evaluation
- Query contextualization and rewriting
- Conversational history and memory
- Persistent chat storage
- Evidence-grounded answer generation

## Future Experiments

Potential areas for further exploration:

- Mem0 for long-term conversational memory
- Neo4j knowledge graphs
- Graph-based retrieval
- Hybrid search
- Advanced retrieval strategies
- RAG evaluation and benchmarking

## Disclaimer

This is an educational project developed to explore Agentic RAG concepts and related technologies. It is not an official DGFT application and should not be treated as a substitute for current government guidance.

## License

A license can be added when the repository is ready for public distribution.
