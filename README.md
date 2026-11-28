# BreatheSafe AI

**Urban Air Quality Assistant** — Built for **PromptWars Virtual Challenge 06**

BreatheSafe AI is a full-stack GenAI web application that helps urban families navigate severe winter smog through real-time air quality monitoring, AI-powered guidance, personalized low-emission daily schedules, and indoor air safety recommendations.

---

## Key Features

1. **Live Air Quality Dashboard (`/`)**
   - Manual city search with quick-select city pills (`Delhi`, `Mumbai`, `Kolkata`, `Bengaluru`, `Lucknow`)
   - US AQI gauge, color-coded health category badge, and alert banner
   - Pollutant breakdown (`PM2.5`, `PM10`, `NO₂`, `O₃`, `CO`) plus temperature and humidity when reported
   - Historical AQI readings saved and displayed from SQLite
   - Explicit `DEMO DATA` labeling whenever `WAQI_API_TOKEN` is not configured (never fabricates live values)

2. **AI Air Quality Assistant (`/chatbot`)**
   - Conversational assistant powered by Google Gemini (`gemini-flash-latest`)
   - Automatically enriched with your latest city AQI and saved family profile
   - Persistent session conversation history in SQLite, quick-ask prompts, and clear-chat support
   - Graceful fallback responses when an API key is missing or unreachable

3. **Personalized Daily Routine Generator (`/routine`)**
   - Collects city, family composition (children, adults, elderly), and a non-clinical respiratory sensitivity flag
   - Optional individual family member management backed by SQLite (`family_members` table)
   - Generates a time-blocked 5:00 AM–10:00 PM schedule with safer outdoor windows, indoor alternatives, and low-emission lifestyle tips
   - Persists routine history in SQLite with copy-to-clipboard and print support

4. **Indoor Safety & Pollution Alerts (`/indoor-safety`)**
   - Threshold-based pollution alert banners (`Good` through `Hazardous`)
   - Household-filtered safety guidance for children, elderly, and respiratory-sensitive members
   - Practical indoor air protection checklist plus on-demand Gemini personalized indoor action plans

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Backend | Python 3.12+ / Flask (`Flask`, `Flask-CORS`) |
| AI Engine | Google Gemini API (`google-generativeai`, `gemini-flash-latest`) |
| Air Quality Data | WAQI (World Air Quality Index) REST API |
| Database | SQLite (`database/breathesafe.db`) |
| Config & Secrets | `python-dotenv` reading `.env` |

---

## Architecture

```text
BreathSafe_AI/
├── backend/
│   ├── app.py                   # Flask app factory, static page serving, blueprint registration
│   ├── config.py                # Environment variables, AQI thresholds, Gemini model config
│   ├── database.py              # SQLite connection helper, PRAGMA foreign keys, schema init
│   ├── requirements.txt         # Python dependencies
│   ├── test_phase2.py           # Isolated SQLite database model test suite
│   ├── models/
│   │   ├── user.py              # User/family profile CRUD
│   │   ├── family_member.py     # Individual member CRUD + summary aggregation
│   │   ├── aqi_history.py       # City AQI history persistence & lookup
│   │   ├── routine.py           # Saved daily routine CRUD
│   │   └── chat_history.py      # Chat history CRUD + Gemini message formatting
│   ├── routes/
│   │   ├── aqi_routes.py        # /api/aqi/*
│   │   ├── chat_routes.py       # /api/chat/*
│   │   ├── routine_routes.py    # /api/routine/*
│   │   ├── indoor_routes.py     # /api/indoor/*
│   │   └── user_routes.py       # /api/user/*
│   └── services/
│       ├── aqi_service.py       # WAQI API integration & explicit demo fallback
│       ├── chat_service.py      # Gemini chatbot integration & context enrichment
│       ├── routine_service.py   # Gemini schedule generation & fallback
│       └── indoor_service.py    # Threshold alerts, indoor tips & Gemini action plan
├── frontend/
│   ├── index.html               # Live AQI Dashboard
│   ├── chatbot.html             # AI Assistant UI
│   ├── routine.html             # Daily Routine Generator UI
│   ├── indoor-safety.html       # Indoor Safety & Alerts UI
│   ├── css/
│   │   ├── style.css            # Global theme, responsive navbar, cards, forms
│   │   ├── dashboard.css        # Dashboard hero, gauge, city chips
│   │   └── chatbot.css          # Chat shell, message bubbles, prompt chips
│   └── js/
│       ├── main.js              # API client, session ID, escaping, AQI helpers, mobile nav
│       ├── dashboard.js         # City search, AQI rendering, history table
│       ├── chatbot.js           # Chat history loading, message sending, quick prompts
│       ├── routine.js           # Profile management, routine generation, history viewer
│       └── alerts.js            # AQI presets, household filters, indoor & AI tips
├── database/
│   └── breathesafe.db           # Auto-created SQLite database
├── .env.example                 # Template for environment variables
├── .gitignore                   # Excludes .env, venv, __pycache__, *.db
└── README.md
```

---

## Installation & Setup

### 1. Prerequisites
- Python 3.10 or higher (tested on Python 3.14)
- Google Gemini API key: https://aistudio.google.com/app/apikey
- WAQI API token: https://aqicn.org/api/

### 2. Install Dependencies
```powershell
cd D:\BreathSafe_AI\backend
python -m pip install -r requirements.txt
```
*(If using a virtual environment, activate it first: `venv\Scripts\activate`.)*

### 3. Configure Environment Variables
Copy `.env.example` to `.env` in the project root (`D:\BreathSafe_AI\.env`) and fill in your credentials:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
WAQI_API_TOKEN=your_actual_waqi_token
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=replace-with-a-random-secret-key
DATABASE_PATH=../database/breathesafe.db
```
> **Security Note:** `.env` is listed in `.gitignore` and must never be committed to Git or exposed in frontend code.

---

## Running the Application

Start the Flask server (which automatically initializes SQLite tables and serves both the API and the frontend):

```powershell
cd D:\BreathSafe_AI\backend
python app.py
```

Open your browser at:
- **Home / Dashboard:** `http://localhost:5000/`
- **AI Assistant:** `http://localhost:5000/chatbot`
- **Daily Routine:** `http://localhost:5000/routine`
- **Indoor Safety:** `http://localhost:5000/indoor-safety`
- **Health Check:** `http://localhost:5000/api/health`

---

## API Endpoint Documentation

### Health
- `GET /api/health` — Returns backend status and API key configuration flags (`gemini_configured`, `waqi_configured`).

### AQI
- `GET /api/aqi/city?city=Delhi` — Fetches live AQI & pollutants from WAQI (or clearly labeled demo data if `WAQI_API_TOKEN` is missing) and stores live readings in SQLite.
- `GET /api/aqi/history?city=Delhi&limit=10` — Returns recent saved AQI readings for the city.

### AI Chatbot
- `POST /api/chat/message` — Body: `{ "message": "...", "session_id": "...", "aqi_context": {...} }`. Sends context-aware prompt to Gemini and persists turns in `chat_history`.
- `GET /api/chat/history?session_id=...&limit=20` — Retrieves conversation history in chronological order.
- `POST /api/chat/clear` — Body: `{ "session_id": "..." }`. Clears conversation history for the session.

### Daily Routine
- `POST /api/routine/generate` — Body: `{ "city": "Delhi", "children": 1, "adults": 2, "elderly": 1, "has_respiratory": true, "session_id": "..." }`. Saves family profile, retrieves city AQI, generates a time-blocked schedule with Gemini, and stores it in `daily_routines`.
- `GET /api/routine/latest?session_id=...` — Fetches the most recent saved routine.
- `GET /api/routine/history?session_id=...&limit=5` — Lists recent saved routines for the session.

### Indoor Safety & Alerts
- `GET /api/indoor/tips?aqi=175&children=1&elderly=1&has_respiratory=true&ai=false` — Returns threshold alert level, family-specific recommendations, indoor improvement tips, and optional Gemini custom indoor advice (`ai=true`).
- `GET /api/indoor/alert?aqi=175` — Returns alert severity and message for an AQI value.

### User & Family Profile
- `GET /api/user/session` — Returns or initializes a session ID.
- `GET /api/user/profile?session_id=...` — Returns the saved profile, family members, and family summary.
- `POST /api/user/profile` — Saves city, member counts, and respiratory sensitivity flag.
- `POST /api/user/members` — Adds an individual family member (`name`, `age_group`, `sensitivity`).
- `DELETE /api/user/members/<member_id>` — Deletes an individual family member.

---

## Testing Instructions

### Database Model Tests (Isolated Temp DB)
```powershell
cd D:\BreathSafe_AI\backend
python test_phase2.py
```
Uses a temporary SQLite database so your existing `database/breathesafe.db` data is never modified or deleted.

### Syntax & Endpoint Verification
Run a syntax check across all backend modules and test Flask routes via `test_client()` or live HTTP requests against `http://localhost:5000`.

---

## PromptWars Challenge 06 Demo Workflow

1. Start the server (`python app.py`) and visit `http://localhost:5000/`.
2. Search for **Delhi** (or click the **Delhi** quick chip) to inspect the AQI gauge, alert banner, pollutant breakdown, and saved history.
3. Navigate to **Daily Routine** (`/routine`), enter family members (e.g., `1` child, `2` adults, `1` elderly, check respiratory sensitivity), and click **Generate Daily Routine** to produce a time-blocked winter smog schedule.
4. Open **AI Chat** (`/chatbot`), notice the active AQI context pill, and ask a follow-up question such as *"What precautions should my elderly parent take this evening?"*.
5. Open **Indoor Safety** (`/indoor-safety`), toggle AQI presets or household filters, and click **AI Advice** for a tailored indoor protection plan.

---

*Built for PromptWars Virtual Challenge 06*
