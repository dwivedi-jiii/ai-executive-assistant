# AI Executive Co-Pilot & Assistant

A production-grade, self-hosted AI Co-Pilot and Executive Assistant designed to manage email workflow, prioritize communication, and automate calendar events and tasks using LLaMA 3.1 and Google Workspace APIs.

Served directly via a FastAPI backend, the system offers a minimal, premium glassmorphism dark-mode desktop dashboard and a live conversational RAG (Retrieval-Augmented Generation) chat co-pilot.

---

## 🚀 Key Highlights & Architecture

The application runs an end-to-end pipeline from email synchronization to structured database persistence, AI prioritization, Google API automation, and interactive querying:

```mermaid
graph TD
    A[Gmail API Poller] -->|MIME Parser| B[PostgreSQL Database]
    B -->|Newly Synced Emails| C[LLaMA 3.1 Email Analyzer]
    C -->|Extracts Category, Summary, Deadlines, Meetings| D[Hybrid Priority Engine]
    D -->|Deterministic Rules & Domain Boosts| E[Persist priority & category to DB]
    C -->|Meetings & Deadlines| F[Automation Service Orchestrator]
    F -->|Insert Event| G[Google Calendar API]
    F -->|Insert Task| H[Google Tasks API]
    I[Conversational Co-Pilot UI] -->|Query Prompt| J[RAG Agent Classifier]
    J -->|Select Database Tool| K[Secure PostgreSQL SQL Query]
    K -->|Retrieve Rows| L[LLaMA Context Synthesis]
    L -->|Draft Concise Response| I
```

### 1. Robust Gmail MIME Parsing
Retrieves emails from the Google Gmail API using incremental sync loops. It parses multi-part MIME sections recursively, handles base64url data decoding, and extracts plain text message bodies.

### 2. Hybrid Priority Engine
Applies a multi-layered evaluation algorithm:
*   **Security Keywords**: Subject lines containing security parameters (OTP, verification codes) are immediately locked to **High Priority (3)**.
*   **Domain Boosting**: Emails from academic portal domains (`iitkgp.ac.in`) are boosted to at least **Medium Priority (2)**.
*   **Category Overrides**: Low-value categories (Spam, Promotions) are forced to **Low Priority (1)**.
*   **LLaMA Semantic Evaluation**: Falls back to LLaMA's parsed priority level for regular work/personal communications.

### 3. Google Calendar & Tasks Integration
Processes extracted deadlines and meeting requests and routes them directly to Google Workspace APIs:
*   **Google Calendar**: Automatically schedules meeting events in your primary calendar under your local timezone (IST).
*   **Google Tasks**: Creates list items for academic deadlines and action items with exact due dates.
*   **Live Notification Badges**: The dashboard displays real-time glowing red dots on the Calendar and Tasks shortcut icons when new items have been scheduled by the co-pilot.

### 4. RAG Conversational Co-Pilot
Allows you to query your email database in natural language (e.g. *"did i receive any otp that is not from erp@adm.iitkgp.ac.in"* or *"what is my latest deadline?"*):
*   **Intent Classifier**: LLaMA determines if the question requires a keyword search, priority filter, or general QA.
*   **Tokenized Search**: Splits search phrases into keywords, filters out stop-words, and runs complex `AND` SQL queries across `subject`, `body`, and `sender` database fields.
*   **Synthesis**: Feeds matching rows to LLaMA to output clear bullet points without wordy email headers.

---

## 🛠️ Tech Stack
*   **Backend Framework**: FastAPI (Python 3.13)
*   **Database**: PostgreSQL 16 (via Docker Compose)
*   **ORM**: SQLAlchemy & Alembic Migrations
*   **LLM Orchestrator**: LLaMA 3.1 (via Groq Cloud API SDK API)
*   **Scheduler**: APScheduler background polling threads
*   **Frontend**: HTML5 / Vanilla CSS3 / Vanilla ES6 JavaScript (served directly by FastAPI)

---

## 📦 Local Installation & Setup

### 1. Prerequisites
Ensure you have **Python 3.11+**, **Docker Desktop**, and a **Google Cloud Console Developer Project** set up.

### 2. Clone and Setup Environment
Clone the project and initialize a Python virtual environment:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file at the project root:
```env
ENV=development
PROJECT_NAME="AI Executive Assistant"
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_assistant

# Groq API Configuration
GROQ_API_KEY=gsk_...

# Google Console OAuth Credentials
GOOGLE_CLIENT_ID=...apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback
```

### 3. Spin up PostgreSQL Database
Start the local PostgreSQL container:
```powershell
docker-compose up -d
```

Run database migrations to initialize tables:
```powershell
.venv\Scripts\python -m alembic upgrade head
```

### 4. Run the Application
Launch the FastAPI development server:
```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload
```

---

## 🧪 Running the Test Suite
The codebase includes a comprehensive test suite covering the LLM interfaces, priority overrides, Gmail sync pipeline, calendar/tasks orchestration, and RAG chat.

To execute the unit tests, run:
```powershell
.venv\Scripts\python -m pytest
```

Output:
```text
scratch\test_credentials.py .                                            [  7%]
scratch\test_otp_retrieval.py .                                          [ 15%]
tests\test_analyzer.py .                                                 [ 23%]
tests\test_assistant.py ..                                               [ 38%]
tests\test_automation.py .                                               [ 46%]
tests\test_llm.py .                                                      [ 53%]
tests\test_main.py ..                                                    [ 69%]
tests\test_priority.py ....                                              [100%]
======================= 13 passed in 1.84s ========================
```
