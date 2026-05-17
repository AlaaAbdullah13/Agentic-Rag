# Antigravity Instructions & Rules for Agentic RAG Project

## 1. Anti-Gravity Core Rules (Strict Guidelines)
- **Zero Local Footprint:** Do not download or host heavy LLM or Embedding models locally on the ThinkPad. Everything must run via Cloud APIs to save space and memory.
- **Secure Credentials:** NEVER hardcode any API keys (e.g., `gsk_...`). Read them strictly from the `.env` file using `os.getenv()`.
- **Clean Architecture:** Separate the Frontend (React with Modern Teal/Slate UI) completely from the Backend (FastAPI).
- **Environment Safety:** Ensure `backend/.env`, `backend/venv/`, and `frontend/node_modules/` are strictly listed in the root `.gitignore` to prevent leaking keys or bloating the GitHub repository.

---

## 2. Agentic RAG Task & Explanation
The goal of this lab is to build an **Agentic RAG (Retrieval-Augmented Generation) Pipeline** for a specialized medical domain: **"Cardiology & Blood Pressure Assistant"**. 

Unlike standard RAG which blindly searches documents, an **Agentic RAG** introduces a *Routing Layer* where the AI acts as a supervisor, decides the nature of the topic, and handles three distinct logical scenarios:

### The 3 Core Scenarios to Handle:
1. **Scenario 1 (Out of Scope):** The user asks about a non-medical topic or a topic outside cardiology (e.g., cooking, capitals). The Agent intercepts this, refuses politely, and introduces itself as a specialized heart assistant.
2. **Scenario 2 (In Scope & Found in RAG):** The user asks a cardiology question that exists in our vector knowledge database (e.g., managing high blood pressure). The Agent fetches the data, synthesizes an empathetic response, and adds a mandatory medical disclaimer.
3. **Scenario 3 (In Scope & NOT Found in RAG):** The user asks a valid cardiology question, but our vector database doesn't have the data (e.g., specific rare drug side effects). The Agent must strictly reply with **"I do not know."** without hallucinating or making up answers.

---

## 3. Comprehensive Implementation Code

### A. Backend: `backend/main.py`
This code handles the environment loading, indexing a dynamic medical text document, and using `llama-3.1-8b-instant` via Groq for ultra-fast intelligence routing.

```python
import os
from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Initialize Sourced Cloud Models
# Using OpenAI for lightweight embeddings and Groq for blazing fast inference
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
llm = ChatGroq(
    model_name="llama-3.1-8b-instant", 
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.0  # Strict temperature for deterministic routing
)

# 2. Database & Knowledge Document Setup
DB_DIR = "chroma_db"
if not os.path.exists(DB_DIR):
    # Dynamic Medical Document Generation
    medical_text = (
        "Hypertension (High Blood Pressure) is diagnosed when blood pressure is consistently above 140/90 mmHg.\n"
        "To manage high blood pressure, patients are advised to reduce sodium intake, exercise regularly, and monitor heart rate.\n"
        "Emergency symptoms of a heart attack include severe chest pain, shortness of breath, and pain radiating down the left arm.\n"
        "A normal resting heart rate for healthy adults typically ranges from 60 to 100 beats per minute."
    )
    with open("medical_knowledge.txt", "w") as f:
        f.write(medical_text)
        
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)
    chunks = text_splitter.create_documents([medical_text])
    db = Chroma.from_documents(chunks, embeddings, persist_directory=DB_DIR)
else:
    db = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

# 3. Agentic RAG API Endpoint
@app.post("/consult")
async def agentic_consult(message: str = Form(...)):
    # STEP 1: Route Inspection
    routing_prompt = [
        SystemMessage(content=(
            "You are a Router Agent for a Cardiology & Blood Pressure Assistant. "
            "Analyze the user's input. Is it strictly related to heart health, cardiology, blood pressure, or chest pains? "
            "Reply with exactly one word: 'YES' or 'NO'. Do not add punctuation or other text."
        )),
        HumanMessage(content=message)
    ]
    
    routing_decision = llm.invoke(routing_prompt).content.strip().upper()
    
    # --- SCENARIO 1: Out of Scope ---
    if "NO" in routing_decision:
        return {
            "reply": (
                "Hello! I am a specialized Cardiology & Blood Pressure AI Assistant. "
                "Your inquiry is outside my medical domain. I can only help you with heart-related health questions."
            )
        }
        
    # STEP 2: In Scope - Querying Vector Store with Score Thresholds
    docs_with_scores = db.similarity_search_with_relevance_scores(message, k=2)
    relevant_chunks = [doc.page_content for doc, score in docs_with_scores if score > 0.35]
    
    # --- SCENARIO 3: In Scope but Not Found ---
    if not relevant_chunks:
        return {"reply": "I do not know."}
        
    # --- SCENARIO 2: In Scope & Found ---
    context = "\n".join(relevant_chunks)
    generation_prompt = [
        SystemMessage(content=(
            "You are a professional Cardiology Medical Assistant. "
            "Answer the patient's question using ONLY the context provided below. Stay strictly factual.\n"
            "MANDATORY: You must always conclude your response with: 'This is not a medical diagnosis. Consult a doctor.'\n\n"
            f"Context:\n{context}"
        )),
        HumanMessage(content=message)
    ]
    
    response = llm.invoke(generation_prompt)
    return {"reply": response.content}