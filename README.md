# CareerMatch AI 🎯
### AI-Powered Resume & Job Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-000000?style=flat&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Google Gemini](https://img.shields.io/badge/AI-Gemini%202.5%20Flash-4285F4?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)
[![Render](https://img.shields.io/badge/Deploy-Render%20Free%20Tier-46E3B7?style=flat&logo=render&logoColor=white)](https://render.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**CareerMatch AI** is a production-grade, commercial career intelligence SaaS platform designed to help engineering and tech candidates evaluate their job readiness, audit ATS resume compatibility, optimize bullet points with verifiable metrics, discover semantic skill gaps, compare multiple job opportunities simultaneously, and follow personalized learning roadmaps with free educational resources.

---

## 🌟 Key Architectural Differentiators

Unlike naive LLM wrappers that ask an AI model to invent an arbitrary match score, CareerMatch AI implements an **enterprise hybrid architecture**:

1. **Deterministic Mathematical Scoring**: The AI extracts verified factual entities (skills, years of experience, education, domain projects). A transparent mathematical scoring engine evaluates candidates against a configurable rubric ($45\%$ Skills + $25\%$ Seniority + $15\%$ Education + $15\%$ Domain Projects), guaranteeing consistent, bounded ($0-100\%$) results.
2. **Semantic Skill Matching**: Rather than binary keyword matching, our semantic ontology recognizes related technologies (e.g., Flask $\leftrightarrow$ FastAPI, React $\leftrightarrow$ Next.js, PostgreSQL $\leftrightarrow$ MySQL) and awards partial transferable credit ($65\%$) without falsely equating distinct tools.
3. **Evidence Attribution**: Every matched skill provides sentence-level citations extracted directly from the candidate's resume.
4. **Zero-Cost Deployment ($0/month)**: Engineered from the ground up to operate within 100% free-tier limits (Render Web Service, Google Gemini Free Tier, SQLite / Neon PostgreSQL Free Tier).

---

## 🚀 Core Features

### 1. 🎯 AI Job Description Matcher
- Upload resumes (PDF, DOCX, TXT) or paste text.
- Extracts mandatory vs. preferred requirements.
- Distinguishes **Exact Matches** ($100\%$), **Related Technologies** ($65\%$), **Transferable Concepts** ($40\%$), and **Missing Gaps** ($0\%$).
- Generates strategic eligibility summaries and competitive advantages.

### 2. 🛡️ ATS Compatibility & Quality Analyzer
- Sniffs file magic bytes to block malicious or corrupted files.
- Checks presence of standard sections: Summary, Experience, Education, Skills, Projects.
- Measures action verbs density and quantifiable achievement metrics ($X\%$, $\$Y$, numbers).
- Validates contact details (Email, Phone, LinkedIn/GitHub links).

### 3. ✨ Resume Bullet & Content Optimizer
- Transforms weak, passive statements (e.g., *"worked on backend APIs"*) into high-impact, accomplishment-driven bullets (e.g., *"Engineered and deployed high-throughput REST APIs..."*).
- Suggests strong action verbs.
- **Strict Anti-Fabrication Guarantee**: Never hallucinates false metrics, unearned degrees, or fictitious company names.

### 4. 📊 Multi-Job Comparison Matrix
- Evaluate a single resume against up to 6 different job postings at once.
- Ranks target opportunities by qualification percentage to focus candidate applications where probability of landing an interview is highest.

### 5. 🗺️ Personalized Technical Skill Roadmap
- Automatically generates tailored learning roadmaps for identified missing skills.
- Categorizes priorities: **High**, **Medium**, and **Low**.
- Connects directly to **100% free resources** (Official Documentation, FreeCodeCamp courses, MDN, interactive simulators).
- Suggests concrete, weekend portfolio project ideas.
- Interactive progress checklist persisted per user.

### 6. 🔒 Multi-Tenant Authentication & History
- Secure registration and login using cryptographic password hashing (Scrypt) and signed tokens.
- Strict multi-tenant data isolation: User A cannot inspect User B's resumes or match history.
- Analysis history with deletion controls and report re-inspection.

### 7. 🎨 Premium Modern SaaS UI/UX
- Inspired by Linear, Vercel, and Notion.
- Dark and Light mode toggle with persistent local preferences.
- Responsive mobile & desktop layouts with smooth micro-animations.

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                   CareerMatch AI Frontend (SPA)                  │
│   (HTML5, Modern CSS Variables, Vanilla JS, Dark/Light Mode)    │
└─────────────────────────────────┬────────────────────────────────┘
                                  │ JSON REST API
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│                     Flask Web Service (app.py)                   │
├─────────────────┬───────────────────────────────┬────────────────┤
│ Auth & Security │        Business Logic         │ File Parser    │
│ • Password Hash │ • Deterministic Scorer        │ • Magic Bytes  │
│ • Signed Tokens │ • Semantic Skill Classifier   │ • PDF/DOCX/TXT │
│ • Isolation     │ • ATS Audit & Bullet Optimizer│ • Sanitization │
└────────┬────────┴───────────────┬───────────────┴────────┬───────┘
         │                        │                        │
         ▼                        ▼                        ▼
┌─────────────────┐      ┌─────────────────┐      ┌────────────────┐
│ Storage Layer   │      │ AI Intelligence │      │ File Streams   │
│ • SQLite (Local)│      │ • Gemini 2.5    │      │ • Memory Buff  │
│ • Neon Postgres │      │   Flash API     │      │ • Zero Disk    │
│   (Production)  │      │ • JSON Mode     │      │   Dependency   │
└─────────────────┘      └─────────────────┘      └────────────────┘
```

---

## 📊 Database Schema

```mermaid
erDiagram
    USERS ||--o{ RESUMES : owns
    USERS ||--o{ JOB_DESCRIPTIONS : creates
    USERS ||--o{ MATCH_ANALYSES : performs
    USERS ||--o{ SKILL_GAPS : tracks
    RESUMES ||--o{ RESUME_VERSIONS : tracks
    RESUMES ||--o{ MATCH_ANALYSES : evaluates
    JOB_DESCRIPTIONS ||--o{ MATCH_ANALYSES : targets
    MATCH_ANALYSES ||--o{ SKILL_GAPS : generates

    USERS {
        string id PK
        string email UK
        string password_hash
        string full_name
        string target_role
        timestamp created_at
    }

    RESUMES {
        string id PK
        string user_id FK
        string filename
        string file_type
        text raw_text
        int quality_score
        int ats_score
        json parsed_data
        timestamp created_at
    }

    MATCH_ANALYSES {
        string id PK
        string user_id FK
        string resume_id FK
        string job_id FK
        int overall_score
        json breakdown_scores
        json matched_skills
        json missing_skills
        json related_skills
        text eligibility_summary
        text detailed_explanation
        timestamp created_at
    }

    SKILL_GAPS {
        string id PK
        string analysis_id FK
        string user_id FK
        string skill_name
        string priority
        text why_it_matters
        json free_resources
        json practical_project_ideas
        int completed
    }
```

---

## 🛠️ Technology Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Backend** | Python 3.11+, Flask, Gunicorn | REST API, Werkzeug security, ItsDangerous tokens |
| **AI Engine** | Google Gemini 2.5 Flash | `gemini-2.5-flash` with native JSON mode & heuristic fallbacks |
| **Parsing** | `pypdf`, `python-docx` | Robust multi-format document parser with magic-byte sniffers |
| **Database** | SQLite3 / Neon PostgreSQL | Parameterized relational models, cascade deletes, indexing |
| **Frontend** | Vanilla JavaScript, HTML5, CSS3 | Single Page Application, CSS variables, Phosphor Icons |
| **Testing** | Python `unittest` | 21 automated unit tests covering parser, scoring, semantic matching, auth |
| **Deployment** | Render Free Web Service | Zero-cost hosting configuration via `render.yaml` |

---

## 🔌 API Endpoints Reference

### Authentication
- `POST /api/auth/register`: Create user account (`email`, `password`, `full_name`, `target_role`).
- `POST /api/auth/login`: Authenticate and receive signed Bearer token.
- `GET /api/auth/me`: Fetch current user profile and live platform statistics.

### Resume & Match Intelligence
- `POST /api/upload`: Multipart upload validating and extracting PDF, DOCX, or TXT.
- `POST /api/match`: Perform deep semantic match analysis and compute deterministic score.
- `POST /api/resume/analyze`: Run ATS compliance, section health, and metrics audit.
- `POST /api/jobs/compare`: Multi-job comparison ranking up to 6 positions.

### Optimization & Learning
- `POST /api/optimizer/bullet`: Transform weak bullet points into high-impact accomplishments.
- `POST /api/optimizer/summary`: Generate JD-tailored professional summary.
- `GET /api/roadmap`: Retrieve personalized skill learning roadmap.
- `POST /api/roadmap/<id>/toggle`: Toggle skill completion status.

### History & Library
- `GET /api/history`: List saved match analysis reports.
- `GET /api/history/<id>`: Retrieve full report breakdown and evidence quotes.
- `DELETE /api/history/<id>`: Delete past report.

---

## 💻 Local Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/your-username/careermatch-ai.git
cd careermatch-ai
```

### 2. Create and activate a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate       # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Edit `.env` and set your free Gemini API key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
SECRET_KEY=generate_a_random_secret_string
JWT_SECRET=generate_another_random_secret_string
```

> **How to get a free Google Gemini API key**:
> 1. Visit [Google AI Studio](https://aistudio.google.com/).
> 2. Sign in with your Google account.
> 3. Click **"Get API key"** and create a key with zero charges.

### 5. Run the test suite
```bash
python3 -m unittest discover tests
```

### 6. Start the development server
```bash
python app.py
```
Open [http://localhost:5000](http://localhost:5000) in your browser.

---

## 🐳 Docker Deployment Guide

CareerMatch AI is fully containerized with a production-ready, non-root `Dockerfile` and `docker-compose.yml` supporting persistent volume mounts for SQLite data.

### Option A: Using Docker Compose (Recommended)

1. **Configure your environment**:
   Make sure you have your `.env` file populated with your `GOOGLE_API_KEY`:
   ```bash
   cp .env.example .env
   ```

2. **Build and launch the container**:
   ```bash
   docker compose up --build -d
   ```

3. **Check container status and logs**:
   ```bash
   docker compose ps
   docker compose logs -f
   ```

4. **Access the application**:
   Open [http://localhost:5000](http://localhost:5000) in your browser.

5. **Stop the container**:
   ```bash
   docker compose down
   ```
   *(Data in `careermatch_data` volume is persisted across restarts).*

---

### Option B: Using Standalone Docker CLI

1. **Build the Docker image**:
   ```bash
   docker build -t careermatch-ai:latest .
   ```

2. **Run the container**:
   ```bash
   docker run -d \
     --name careermatch-ai \
     -p 5000:5000 \
     --env-file .env \
     -v careermatch_data:/app/data \
     --restart unless-stopped \
     careermatch-ai:latest
   ```

3. **Run automated test suite inside container**:
   ```bash
   docker run --rm careermatch-ai:latest python -m unittest discover tests
   ```

4. **Stop and remove container**:
   ```bash
   docker stop careermatch-ai && docker rm careermatch-ai
   ```

---

## ☁️ Zero-Cost Deployment Guide (Render)

1. Push your repository to GitHub.
2. Sign in to [Render](https://render.com/) (free account).
3. Click **"New +"** $\rightarrow$ **"Web Service"** and connect your GitHub repository.
4. Render will automatically detect `render.yaml` or you can manually configure:
   - **Environment**: `Python`
   - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: `Free`
5. In **Environment Variables**, add:
   - `GOOGLE_API_KEY`: *(Your Google AI Studio API key)*
   - `SECRET_KEY`: *(Auto-generated or random string)*
   - `JWT_SECRET`: *(Auto-generated or random string)*
6. Click **"Deploy Web Service"**.

### Production PostgreSQL (Optional Free Tier)
To persist data across Render container sleep cycles, connect a free [Neon PostgreSQL](https://neon.tech/) database by simply setting the `DATABASE_URL` environment variable.

---

## 🔒 Security & Privacy Guarantees

- **Prompt Injection Defense**: Resume and job description inputs are wrapped in strict untrusted data boundaries, instructing the LLM to treat them purely as text entities rather than execution commands.
- **Magic Byte Verification**: Verifies actual binary signatures (`%PDF-` for PDF, `PK\x03\x04` for DOCX) rather than naive filename extensions.
- **Data Isolation**: Strict multi-tenant authorization guards (`user_id` foreign keys and scoped queries) ensure no user can read or delete another candidate's resumes or reports.
- **In-Memory Buffering**: Document parsing runs in-memory without persisting raw resume binaries to local disk.

---

## 📄 License
This project is licensed under the MIT License - feel free to use it for personal or commercial projects.
