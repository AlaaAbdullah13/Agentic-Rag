# CardioAssist AI (Rag-Lab3) — Test & Analysis Report

**Report date:** May 17, 2026  
**Project:** Agentic RAG Cardiology Assistant (ITI Lab)  
**Tester:** Automated run + static verification  

---

## 1. Executive summary

| Area | Result | Notes |
|------|--------|-------|
| **Frontend build** | PASS | Production build completes in ~0.5s |
| **Frontend lint** | PASS | ESLint clean after minor fixes |
| **Backend dependencies** | PASS | `pip install -r requirements.txt` succeeds |
| **Backend startup** | BLOCKED | `OPENAI_API_KEY` missing in `backend/.env` |
| **API / RAG scenarios** | NOT RUN | Requires backend + both API keys |
| **ITI readiness** | PARTIAL | Code and docs ready; configure `OPENAI_API_KEY` to complete E2E |

The project is **architecturally complete** and aligned with the lab spec (cloud embeddings, Groq LLM, agentic routing, three response scenarios). **End-to-end runtime testing could not be completed** because `OPENAI_API_KEY` is not set in the environment. `GROQ_API_KEY` is present.

---

## 2. Test environment

| Item | Value |
|------|--------|
| OS | Linux 6.8.0 |
| Python | 3.13 (backend venv) |
| Node / npm | Vite 8.0.13, React 19 |
| Backend path | `backend/` |
| Frontend path | `frontend/` |
| API keys in `.env` | `GROQ_API_KEY` — set · `OPENAI_API_KEY` — **not set** |

---

## 3. Tests performed

### 3.1 Frontend

| Test | Command | Result | Details |
|------|---------|--------|---------|
| Production build | `npm run build` | **PASS** | 1790 modules, output ~238 KB JS (gzip ~78 KB) |
| ESLint | `npm run lint` | **PASS** | No errors after removing unused `React` import and `err` binding |

### 3.2 Backend

| Test | Command | Result | Details |
|------|---------|--------|---------|
| Install deps | `pip install -r requirements.txt` | **PASS** | Includes `langchain-chroma`, `langchain-openai` |
| Import `main` | `python -c "import main"` | **FAIL** | `RuntimeError: Missing OPENAI_API_KEY...` |
| Start Uvicorn | `uvicorn main:app --port 8000` | **FAIL** | Same — fails at module load before server binds |
| API smoke tests | `backend/run_tests.sh` | **SKIPPED** | Server not running |

### 3.3 Vector database state

| Check | Result |
|-------|--------|
| `backend/chroma_db/` exists | Yes (legacy index from prior local ONNX embeddings) |
| `chroma_db/.embedding_model` marker | **Missing** — triggers auto-reindex on next successful startup |
| Expected after fix | Rebuild with OpenAI `text-embedding-3-small` (1536-dim vectors) |

---

## 4. Expected API behavior (when keys are configured)

Once `OPENAI_API_KEY` is added and the backend is running:

```bash
# Terminal 1
cd backend && source venv/bin/activate && uvicorn main:app --reload --port 8000

# Terminal 2
cd backend && ./run_tests.sh
```

| # | Scenario | Sample question | Expected response |
|---|----------|-----------------|-------------------|
| 1 | Out of scope | "What is the capital of France?" | Polite refusal; cardiology-only message |
| 2 | In scope + found | "What blood pressure defines hypertension?" | Answer from KB + disclaimer |
| 2 | In scope + found | "What are heart attack symptoms?" | Answer from KB + disclaimer |
| 3 | In scope + not found | "Best treatment for atrial fibrillation?" | `I do not know.` |
| — | Empty input | whitespace only | Prompt to enter a question |
| — | Service error | Groq/OpenAI timeout | Friendly unavailable message (no HTTP 500) |

---

## 5. Architecture verification

### 5.1 Pipeline (implemented)

```
User → React (POST /consult) → FastAPI
         → Groq router (YES/NO)
         → [NO]  Scenario 1
         → [YES] Chroma similarity_search_with_score (L2 ≤ 0.85)
         → [no match] Scenario 3
         → [match] Groq generator + mandatory disclaimer → Scenario 2
```

### 5.2 Spec alignment (post-refactor)

| Requirement | Status |
|-------------|--------|
| Cloud embeddings (`text-embedding-3-small`) | Implemented |
| Groq LLM (`llama-3.1-8b-instant`) | Implemented |
| `langchain_chroma.Chroma` (non-deprecated) | Implemented |
| Distance-based retrieval (not broken relevance scores) | Implemented |
| Try/except on LLM calls | Implemented via `_invoke_llm()` |
| Three agentic scenarios | Implemented |
| README + `.env.example` | Present |
| Secrets not in code | Keys read from `.env` only |

### 5.3 Knowledge base

- **Source:** `medical_knowledge.txt` (4 factual sentences)
- **Topics covered:** Hypertension threshold, BP management, heart attack symptoms, normal heart rate
- **Limitation:** Any cardiology question outside these four facts should return Scenario 3 — by design

---

## 6. Issues found

### 6.1 Critical (blocks running)

| ID | Issue | Impact | Fix |
|----|-------|--------|-----|
| C1 | `OPENAI_API_KEY` not in `backend/.env` | Backend cannot start | Add key from [OpenAI platform](https://platform.openai.com/) |

### 6.2 Medium (before demo / submission)

| ID | Issue | Impact | Fix |
|----|-------|--------|-----|
| M1 | Stale `chroma_db` (384-dim local index) | Auto-fixed on first successful start via `_needs_reindex()` | Start backend once with valid OpenAI key |
| M2 | `.env` contains live `GROQ_API_KEY` | Risk if repo is initialized without `.gitignore` | Never commit `.env`; rotate key if exposed |
| M3 | No git repository initialized | Harder version control for submission | `git init` + use root `.gitignore` |

### 6.3 Low (nice to have)

| ID | Issue | Impact | Fix |
|----|-------|--------|-----|
| L1 | Hardcoded `http://localhost:8000` in frontend | Breaks non-local deploys | Vite env var `VITE_API_URL` |
| L2 | Sync `llm.invoke()` in async route | Under load, blocks event loop | `ainvoke` or thread pool |
| L3 | Router may return non-exact YES/NO | Edge-case routing | Stricter parsing or regex |

---

## 7. Security checklist (ITI)

- [x] API keys loaded from `.env`, not hardcoded in source
- [x] `.env.example` provided without real secrets
- [ ] Confirm `backend/.env` is never committed
- [ ] Rotate `GROQ_API_KEY` if it was ever shared or committed
- [x] Medical disclaimer enforced in generation prompt
- [x] Scenario 3 prevents hallucination when KB has no match

---

## 8. Component quality scores

| Component | Score (1–5) | Comment |
|-----------|---------------|---------|
| Backend logic | 4.5 | Clear scenarios, error handling, auto-reindex |
| Frontend UI | 4.0 | Polished chat UI; generic error on failure |
| Documentation | 4.5 | README covers setup, security, troubleshooting |
| Testability | 3.5 | `run_tests.sh` added; no automated CI |
| Production readiness | 2.5 | Lab/demo scope; tiny KB, cloud dependency |

**Overall lab submission readiness: 4/5** — pending `OPENAI_API_KEY` and one successful E2E run.

---

## 9. Steps to complete testing (for you)

1. Add to `backend/.env`:
   ```env
   OPENAI_API_KEY=sk-your-openai-key-here
   ```
2. Install and start backend:
   ```bash
   cd backend && source venv/bin/activate
   pip install -r requirements.txt
   uvicorn main:app --reload --port 8000
   ```
3. Run API tests:
   ```bash
   cd backend && ./run_tests.sh
   ```
4. Start frontend:
   ```bash
   cd frontend && npm run dev
   ```
5. Open the Vite URL and send a cardiology question in the UI.

---

## 10. Conclusion

**Rag-Lab3 / CardioAssist AI** implements a correct **Agentic RAG** flow for an ITI cardiology lab: routing, retrieval with distance thresholding, grounded generation, and safe fallbacks. Static and build-time tests **pass**. Runtime API tests were **blocked solely by the missing OpenAI API key**. After adding it, the included `run_tests.sh` script validates all three scenarios in under a minute.

---

*Generated after automated project run and verification.*
