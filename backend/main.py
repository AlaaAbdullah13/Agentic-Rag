import logging
import os
import shutil

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()
logger = logging.getLogger(__name__)


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing {name}. Copy .env.example to .env and set your API key."
        )
    return value


class ChromaOnnxEmbeddings(Embeddings):
    """Chroma built-in ONNX model (all-MiniLM-L6-v2) — no torch, no API keys."""

    def __init__(self) -> None:
        self._ef = DefaultEmbeddingFunction()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [e.tolist() for e in self._ef(texts)]

    def embed_query(self, text: str) -> list[float]:
        return self._ef([text])[0].tolist()


app = FastAPI(title="CardioAssist Agentic RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Configuration ---
DB_DIR = "chroma_db"
EMBED_MARKER = os.path.join(DB_DIR, ".embedding_model")
EMBEDDING_MODEL = "chroma-onnx-all-MiniLM-L6-v2"
KNOWLEDGE_FILE = "medical_knowledge.txt"
RETRIEVAL_K = 2
# L2 distance on Chroma ONNX embeddings; lower = more similar.
MAX_DISTANCE = 1.0

UNAVAILABLE_MSG = (
    "The assistant is temporarily unavailable due to a network or service issue. "
    "Please check your connection and API keys, then try again in a moment."
)

MEDICAL_TEXT = (
    "Hypertension (High Blood Pressure) is diagnosed when blood pressure is consistently above 140/90 mmHg.\n"
    "To manage high blood pressure, patients are advised to reduce sodium intake, exercise regularly, and monitor heart rate.\n"
    "Emergency symptoms of a heart attack include severe chest pain, shortness of breath, and pain radiating down the left arm.\n"
    "A normal resting heart rate for healthy adults typically ranges from 60 to 100 beats per minute."
)


# Groq for routing + generation; Chroma ONNX for embeddings (Groq API key only).
embeddings = ChromaOnnxEmbeddings()
llm = ChatGroq(
    model_name="llama-3.1-8b-instant",
    groq_api_key=_require_env("GROQ_API_KEY"),
    temperature=0.0,
)


def _needs_reindex() -> bool:
    if not os.path.isdir(DB_DIR):
        return True
    if not os.path.isfile(EMBED_MARKER):
        return True
    with open(EMBED_MARKER, encoding="utf-8") as f:
        return f.read().strip() != EMBEDDING_MODEL


def _build_vector_store() -> Chroma:
    if os.path.isdir(DB_DIR):
        shutil.rmtree(DB_DIR)

    with open(KNOWLEDGE_FILE, "w", encoding="utf-8") as f:
        f.write(MEDICAL_TEXT)

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)
    chunks = text_splitter.create_documents([MEDICAL_TEXT])
    store = Chroma.from_documents(chunks, embeddings, persist_directory=DB_DIR)

    os.makedirs(DB_DIR, exist_ok=True)
    with open(EMBED_MARKER, "w", encoding="utf-8") as f:
        f.write(EMBEDDING_MODEL)

    return store


def _load_vector_store() -> Chroma:
    if _needs_reindex():
        return _build_vector_store()
    return Chroma(persist_directory=DB_DIR, embedding_function=embeddings)


db = _load_vector_store()


def _invoke_llm(messages: list) -> str | None:
    try:
        return llm.invoke(messages).content
    except Exception:
        logger.exception("LLM request failed")
        return None


def _retrieve_relevant_chunks(query: str) -> list[str]:
    """Return chunk texts only when the best vector match is sufficiently close."""
    results = db.similarity_search_with_score(query, k=RETRIEVAL_K)
    if not results:
        return []

    best_distance = results[0][1]
    if best_distance > MAX_DISTANCE:
        return []

    return [
        doc.page_content
        for doc, distance in results
        if distance <= MAX_DISTANCE
    ]


@app.post("/consult")
async def agentic_consult(message: str = Form(...)):
    user_message = message.strip()
    if not user_message:
        return {"reply": "Please enter a question about cardiology or heart health."}

    routing_prompt = [
        SystemMessage(
            content=(
                "You are a Router Agent for a Cardiology & Blood Pressure Assistant. "
                "Analyze the user's input. Is it strictly related to heart health, cardiology, "
                "blood pressure, or chest pains? "
                "Reply with exactly one word: YES or NO. Do not add punctuation or other text."
            )
        ),
        HumanMessage(content=user_message),
    ]

    routing_raw = _invoke_llm(routing_prompt)
    if routing_raw is None:
        return {"reply": UNAVAILABLE_MSG}

    routing_decision = routing_raw.strip().upper()

    # --- Scenario 1: Out of scope ---
    if routing_decision == "NO":
        return {
            "reply": (
                "Hello! I am a specialized Cardiology & Blood Pressure AI Assistant. "
                "Your inquiry is outside my medical domain. I can only help you with "
                "heart-related health questions."
            )
        }

    # --- Scenarios 2 & 3: In scope — vector retrieval ---
    relevant_chunks = _retrieve_relevant_chunks(user_message)

    if not relevant_chunks:
        return {"reply": "I do not know."}

    # --- Scenario 2: In scope and found ---
    context = "\n".join(relevant_chunks)
    generation_prompt = [
        SystemMessage(
            content=(
                "You are a professional Cardiology Medical Assistant. "
                "Answer the patient's question using ONLY the context provided below. "
                "Stay strictly factual.\n"
                "MANDATORY: You must always conclude your response with: "
                "'This is not a medical diagnosis. Consult a doctor.'\n\n"
                f"Context:\n{context}"
            )
        ),
        HumanMessage(content=user_message),
    ]

    answer = _invoke_llm(generation_prompt)
    if answer is None:
        return {"reply": UNAVAILABLE_MSG}

    return {"reply": answer}
