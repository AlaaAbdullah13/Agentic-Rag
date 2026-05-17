# CardioAssist AI — Agentic RAG Lab

A full-stack **Agentic RAG** (Retrieval-Augmented Generation) demo for a specialized **Cardiology & Blood Pressure** assistant. The backend routes each question, retrieves facts from a vector database, and answers only from retrieved context—or refuses when the topic is out of scope or unknown.

## Architecture

```
React UI (Vite)  →  POST /consult  →  FastAPI
                                        ├─ Groq LLM (routing + generation)
                                        ├─ OpenAI Embeddings (text-embedding-3-small)
                                        └─ ChromaDB (persisted vectors)
```

### Response scenarios

| Scenario | When | Reply |
|----------|------|--------|
| **1 — Out of scope** | Question is not about cardiology | Polite refusal |
| **2 — Found in knowledge base** | In-scope + close vector match | Answer from context + medical disclaimer |
| **3 — Not found** | In-scope but no close match | `I do not know.` |

## Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- API keys (never commit these):
  - [Groq API key](https://console.groq.com/) → `GROQ_API_KEY`
  - [OpenAI API key](https://platform.openai.com/) → `OPENAI_API_KEY`

## Project structure

```
Rag-Lab3/
├── backend/
│   ├── main.py              # FastAPI + Agentic RAG pipeline
│   ├── requirements.txt
│   ├── .env                 # Your secrets (create from .env.example)
│   ├── .env.example
│   ├── medical_knowledge.txt
│   └── chroma_db/          # Auto-generated vector index (do not commit)
├── frontend/
│   ├── src/App.jsx          # Chat UI
│   └── package.json
└── README.md
```

## Backend setup

1. **Create and activate a virtual environment**

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   ```bash
   cp .env.example .env
   ```

   Edit `backend/.env`:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

4. **Run the API**

   ```bash
   uvicorn main:app --reload --host 127.0.0.1 --port 8000
   ```

   On first start (or after an embedding model change), the app builds `chroma_db/` from `medical_knowledge.txt` using OpenAI `text-embedding-3-small`.

5. **Verify**

   ```bash
   curl -X POST http://127.0.0.1:8000/consult \
     -F "message=What blood pressure defines hypertension?"
   ```

## Frontend setup

1. **Install dependencies** (from project root)

   ```bash
   cd frontend
   npm install
   ```

2. **Start the dev server**

   ```bash
   npm run dev
   ```

3. Open the URL shown in the terminal (usually `http://localhost:5173`). The UI calls the backend at `http://localhost:8000/consult`.

**Important:** Start the backend before using the chat UI.

## Security notes (ITI submission)

- **Never** commit `backend/.env`, API keys, `backend/venv/`, `frontend/node_modules/`, or `backend/chroma_db/`.
- Copy only `.env.example` when sharing the repo; keep real keys local.
- If a key was ever exposed, rotate it in the provider console immediately.
- This app is an **educational demo**, not a medical device. Do not use it for real clinical decisions.

## Troubleshooting

| Issue | Likely cause | Fix |
|-------|----------------|-----|
| `Missing required environment variable` | `.env` not loaded or keys missing | Set `GROQ_API_KEY` and `OPENAI_API_KEY` in `backend/.env` |
| Friendly “temporarily unavailable” message | Groq/OpenAI network or quota error | Check internet, key validity, and billing |
| Always `I do not know.` for valid questions | Stale or wrong vector index | Delete `backend/chroma_db/` and restart the backend |
| Frontend connection error | Backend not running | Start `uvicorn` on port 8000 |
| Wrong answers after editing knowledge | Index not rebuilt | Delete `backend/chroma_db/` and restart |

## Rebuilding the vector database

Delete the index folder and restart the backend:

```bash
rm -rf backend/chroma_db
cd backend && source venv/bin/activate && uvicorn main:app --reload
```

The app detects embedding model changes via `chroma_db/.embedding_model` and rebuilds automatically when needed.

## Tech stack

| Layer | Technology |
|-------|------------|
| API | FastAPI, Uvicorn |
| LLM | Groq — `llama-3.1-8b-instant` |
| Embeddings | OpenAI — `text-embedding-3-small` |
| Vector store | ChromaDB via `langchain-chroma` |
| UI | React 19, Vite, Tailwind CSS 4, Axios |

## License / use

Built for ITI lab submission. Extend the knowledge base by editing `medical_knowledge.txt` and rebuilding `chroma_db/` as described above.
