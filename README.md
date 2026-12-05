<div align="center">

# 🧠 EduMind AI — Adaptive Cognitive Learning System

**Modeling *how* a student thinks, diagnosing *why* they struggle, predicting *when* they will forget, and prescribing the exact next learning intervention.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-edumind--ai--26.web.app-7C3AED?style=for-the-badge&logo=firebase&logoColor=white)](https://edumind-ai-26.web.app)
[![Next.js](https://img.shields.io/badge/Next.js-16-black?style=for-the-badge&logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.13-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Tests](https://img.shields.io/badge/Pytest-25%2F25%20Passing-22C55E?style=for-the-badge)](./edumind-ai-backend)

[🚀 Launch Live App](https://edumind-ai-26.web.app) • [🧭 Judge's 60-Second Tour](#-judges-60-second-tour) • [🏗️ Architecture](#️-system-architecture) • [📡 API Reference](#-api-overview) • [⚡ Quick Start](#-setup--running-locally)

Built by **Aditya Srivastav**

</div>

---

## 🎯 Judge's 60-Second Tour

Want to see EduMind AI in action right away? Open **[edumind-ai-26.web.app](https://edumind-ai-26.web.app)** and follow this quick path:

| Step | Where to Go | What to Observe |
| :--- | :--- | :--- |
| **1** | **Onboarding / Learner Twin** | Create a quick profile and view your persistent **Cognitive Twin** (mastery, calibration, evidence sufficiency). |
| **2** | **Active Recall** | Answer a question and rate your **1–4 Confidence**. Intentionally miss a question with *High Confidence* to trigger misconception detection. |
| **3** | **Insights Center** | Inspect **Misconception Detective** (`LIVE_AI` / `RULE_BASED` provenance) and the **Exponential-Decay Retention Forecast**. |
| **4** | **AI Tutor UX** | Ask a question—the tutor adapts complexity to your mastery, avoids failed explanations, and asks a verification follow-up. |
| **5** | **Study Planner** | See priority-ranked **Next Best Actions** (`P1`–`P5`) alongside your own persistent checklist tasks. |
 
🎥 **Project Walkthrough:** [Watch Demo](https://drive.google.com/file/d/1ytfCiSJ0RPyh_NSPqBJCzVBZwF7NSkT2/view?usp=sharing)
---

## 🚨 The Problem vs. 💡 The EduMind AI Solution

Conventional EdTech platforms treat learning as a flat percentage score. EduMind AI pairs **deterministic cognitive science algorithms** with **backend-only Gemini AI** to build a persistent **Student Cognitive Twin** backed by real database evidence (`LearningAttempt`, `ConceptMastery`, `RetentionReview`, `QuestionBank`).

| Conventional Platforms | EduMind AI |
| :--- | :--- |
| Flat `%` quiz scores (1 lucky guess = 100%) | **Recency- & difficulty-weighted mastery** with `MIN_EVIDENCE_THRESHOLD = 3` |
| Ignores student certainty | **1–4 Confidence Calibration** (`overconfident`, `underconfident`, `calibrated`) |
| Generic "Wrong Answer" feedback | **Misconception Detective** pinpointing recurring errors & prerequisite gaps |
| Static review schedules | **Exponential-Decay Retention** $R(t) = R_0 \cdot e^{-t/S}$ with adaptive intervals |
| One-size-fits-all chatbot | **Cognitive-Aware AI Tutor** adapting complexity, language & avoiding failed explanations |

---

## ✨ Core Cognitive Innovations

> Click any engine below to inspect its algorithm, thresholds, and provenance guarantees.

<details>
<summary><strong>1. Cognitive Learning Engine & Digital Twin</strong> — Recency- & difficulty-weighted mastery with evidence gating</summary>

- Computes concept mastery strictly from persisted `LearningAttempt` rows using exponential recency decay ($\alpha = 0.8$) and difficulty weighting (`easy: 0.85`, `medium: 1.0`, `hard: 1.25`).
- Enforces `MIN_EVIDENCE_THRESHOLD = 3` so a single correct answer never reports 100% mastery.
- Tracks **Confidence Calibration Error** ($|\bar{c} - \text{accuracy}|$) and classifies `strengths`, `weaknesses`, `developing`, and `insufficient_evidence_concepts`.

</details>

<details>
<summary><strong>2. Misconception Detective</strong> — Recurring error clustering & prerequisite gap diagnosis</summary>

- Groups incorrect attempts by `(student_id, concept)` and flags recurring errors (`evidence_count >= 2`).
- Detects high-risk patterns: `high_confidence_incorrect`, `low_confidence_correct`, and `repeated_incorrect_on_concept`.
- Sends actual recorded question, expected answer, student answer, and past mistakes to Gemini, strictly validated with Pydantic (`GeminiMisconceptionOutput`)—falling back cleanly to deterministic `RULE_BASED` diagnostics if AI is unavailable.

</details>

<details>
<summary><strong>3. Predictive Retention Engine</strong> — Explainable exponential-decay forgetting curves</summary>

- Estimates current concept retention using an explainable exponential-decay model:
  $$R(t) = R_0 \cdot \exp\left(-\frac{t}{S}\right)$$
- Dynamically estimates memory stability $S$ (in days) from recall streaks, prior failures, spacing intervals, and question difficulty.
- Schedules revisions: `10–30 minutes` on failed recall; `1 day` / `2 days` / `4 days` (scaling progressively on streaks) for low/medium/high confidence.
- *Explicitly surfaced as a deterministic estimate based on recall history, not a clinically validated prediction.*

</details>

<details>
<summary><strong>4. Next Best Action Engine</strong> — Priority-ranked intervention pipeline (P1–P5)</summary>

Combines mastery, misconceptions, calibration, and forgetting risk into a ranked action queue:
1. **P1**: `misconception_correction` & `prerequisite_learning`
2. **P2**: `conceptual_clarification` (high-confidence errors) & `immediate_revision` (high forgetting risk)
3. **P3**: `foundational_teaching` (low mastery)
4. **P4**: `confidence_reinforcement` (low-confidence correct answers)
5. **P5**: `advance_difficulty` (verified mastery ≥ 75%)

</details>

<details>
<summary><strong>5. Cognitive-Aware AI Tutor & Study Planner</strong> — Context-grounded & provenance-tagged</summary>

- **AI Tutor (`TutorAgent`)**: Receives the student's `overall_mastery`, `weaknesses`, `misconceptions`, `preferred_language`, and `previous_explanations`—adapting complexity, avoiding repeated failed explanations, and asking a follow-up `verification_question`.
- **Study Planner**: Generates evidence-backed study recommendations without overwriting user-created checklist tasks.
- **Transparent Provenance**: Every AI/cognitive response clearly reports `LIVE_AI`, `RULE_BASED`, or `DEMO_FALLBACK`.

</details>

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    UI["Frontend: Next.js 16 + React 19 + TypeScript + Zustand + Recharts"]
    API["Backend: FastAPI REST (/api/v1/*) + WebSocket (/ws/tutor)"]
    CE["CognitiveLearningEngine (Mastery & Calibration)"]
    MD["MisconceptionDetectiveEngine (Pattern & Gap Analysis)"]
    RE["PredictiveRetentionEngine (Exponential Decay & Spacing)"]
    NBA["InterventionEngine (Priority Next Best Action)"]
    AI["Backend-Only Gemini Layer (gemini-3.5-flash-lite + Fallback Chain)"]
    DB["SQLAlchemy ORM (SQLite edumind.db / PostgreSQL)"]

    UI --> API
    API --> CE
    API --> MD
    API --> RE
    API --> NBA
    MD --> AI
    NBA --> AI
    API --> AI
    CE --> DB
    MD --> DB
    RE --> DB
    NBA --> DB
```

---

## 🛠️ Technology Stack

- **Frontend**: Next.js 16 (`output: "export"`), React 19, TypeScript, Tailwind CSS v4, Zustand, Recharts, Framer Motion, Lucide Icons, `canvas-confetti`.
- **Backend**: FastAPI, Uvicorn, SQLAlchemy 2.x, Pydantic v2 (`pydantic-settings`), `google-genai`, `pytest`.
- **Database & Deployment**: SQLite (`edumind.db`) for local development / PostgreSQL via `DATABASE_URL`; Firebase Hosting (`firebase.json` serving `edumind-ai/out`); Docker (`edumind-ai-backend/Dockerfile`).

---

## 📡 API Overview

<details>
<summary><strong>View All 11 Core REST & WebSocket Endpoints</strong></summary>

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/v1/auth/register` | `POST` | Student onboarding & profile initialization |
| `/api/v1/cognitive/attempt` | `POST` | Record answer, 1–4 confidence, response time & update mastery/retention |
| `/api/v1/cognitive/profile/{student_id}` | `GET` | Full Cognitive Twin profile (mastery, calibration, sufficiency) |
| `/api/v1/cognitive/mastery/{student_id}` | `GET` | Per-concept mastery breakdown |
| `/api/v1/cognitive/misconceptions/{student_id}` | `GET` | Explainable misconception report (`LIVE_AI` / `RULE_BASED`) |
| `/api/v1/cognitive/retention/{student_id}` | `GET` | Exponential-decay retention forecast & revision priority |
| `/api/v1/cognitive/next-action/{student_id}` | `GET` | Priority-ranked Next Best Action recommendations |
| `/api/v1/quiz/generate` | `GET` | Persistent `QuestionBank` adaptive question selection |
| `/api/v1/quiz/submit` | `POST` | Legacy quiz score submission (preserved for compatibility) |
| `/api/v1/tutor/chat` & `/ws/tutor/{student_id}` | `POST` / `WS` | Cognitive-aware AI Tutor with verification follow-ups |
| `/api/v1/planner/recommendations/{student_id}` | `GET` | Evidence-backed study recommendations (preserves user tasks) |

</details>

---

## 🚀 Setup & Running Locally

### 1. Environment Variables
Copy `edumind-ai-backend/.env.example` to `edumind-ai-backend/.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=sqlite:///./edumind.db
SECRET_KEY=change_this_in_production
CHROMA_DB_PATH=./chroma_data
```
*(API keys are strictly backend-only and never bundled into the Next.js frontend.)*

### 2. Install Dependencies
```powershell
# Root & Frontend
npm install
npm install --prefix edumind-ai

# Backend
cd edumind-ai-backend
python -m venv venv
.\venv\Scripts\pip.exe install -r requirements.txt
```

### 3. Run Both Servers
From the repository root:
```powershell
npm run dev
```
- **Frontend**: `http://localhost:3000` (or `http://localhost:3001` if `3000` is in use)
- **Backend API & Swagger**: `http://127.0.0.1:8000/docs`

---

## 🧪 Verification & Live Hackathon Demo

<details>
<summary><strong>Run Automated Tests & the 9-Step Live Demo Scenario</strong></summary>

### Automated Tests & Checks
```powershell
# Backend (25/25 unit, integration, security, adaptive quiz, and E2E tests)
cd edumind-ai-backend
.\venv\Scripts\python.exe -m pytest -v

# Frontend lint, typecheck & production build
cd ..\edumind-ai
npm run lint
npx tsc --noEmit
npm run build
```

### 9-Step Live Demo Scenario
With the backend running:
```powershell
cd edumind-ai-backend
.\venv\Scripts\python.exe scripts\run_demo_scenario.py
```
Exercises: `onboarding` → `diagnostic quiz` → `repeated high-confidence errors` → `Cognitive Twin` → `Misconception Detective (LIVE_AI)` → `Cognitive-Aware AI Tutor` → `adaptive prerequisite question` → `updated mastery` → `retention forecast` → `Next Best Action`.

</details>

---

## ⚠️ Known Limitations
- **Auxiliary Modules**: `LearningGraph.tsx` displays a static concept topology, and `VoiceTutor.tsx` relies on browser Web Speech API (`SpeechRecognition` / `speechSynthesis`) with text AI Tutor as fallback.
- **Retention Estimates**: Retention values are deterministic exponential-decay estimates from recorded recall history, not clinically validated predictions.
- **Optional Password on Quick Onboarding**: Quick onboarding supports optional passwords for fast hackathon demos; returning students with password-protected accounts must supply their password to log in.

---

## 📷 Demo Pictures

<img width="517" height="298" alt="Screenshot 2026-12-05 232932" src="https://github.com/user-attachments/assets/6f3790d6-c538-4b92-a17f-3d44012690cd" />

<img width="529" height="275" alt="Screenshot 2026-12-05 233005" src="https://github.com/user-attachments/assets/b7be9158-3f81-445d-bb63-8b9a8050f2ec" />


<img width="551" height="296" alt="Screenshot 2026-12-05 233143" src="https://github.com/user-attachments/assets/a3c95260-7e32-42bc-8386-b4fba66c05a9" />

<img width="535" height="296" alt="Screenshot 2026-12-05 233211" src="https://github.com/user-attachments/assets/d0df72b7-bd54-4a74-93af-6506bae42e26" />

<img width="531" height="297" alt="Screenshot 2026-12-05 233228" src="https://github.com/user-attachments/assets/241b5397-3a70-45c5-879d-2d7c95cf7459" />

<img width="536" height="296" alt="Screenshot 2026-12-05 233258" src="https://github.com/user-attachments/assets/a6113afb-401d-4fa9-acd8-f3ef47ad4bdd" />

<img width="530" height="296" alt="Screenshot 2026-12-05 233325" src="https://github.com/user-attachments/assets/6e3f5d49-a85d-4139-bd05-ded93f56faf5" />

<img width="523" height="297" alt="Screenshot 2026-12-05 233347" src="https://github.com/user-attachments/assets/9fcabfa3-e033-42c3-bc43-8325eeaa8d24" />

<img width="523" height="296" alt="Screenshot 2026-12-05 233419" src="https://github.com/user-attachments/assets/78f8df17-ece6-418e-8c7f-155e343f49d2" />



---

<div align="center">
Made with ❤️ by <strong>Aditya Srivastav</strong> • <a href="https://edumind-ai-26.web.app">edumind-ai-26.web.app</a>
</div>
