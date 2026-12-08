<div align="center">

<img src="frontend/public/logo.jpg" alt="DevDojo logo" width="160" />

# DevDojo

**AI-generated coding challenges for groups, graded on every push.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-8.18-005571?logo=elasticsearch&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)

</div>

DevDojo lets a group of developers compete on the same project-style problem. Someone picks a topic and a difficulty; an AI pipeline writes the problem statement, a build plan and the acceptance test cases; every member gets a private GitHub repository; and each push is graded against the test cases, with the score landing on the group leaderboard.

![Challenge page: problem statement, deadline countdown, your repository and scored submissions](docs/screenshots/challenge.png)

## Screenshots

| Group and its challenges | Generated test cases |
| --- | --- |
| ![Group page listing its challenges](docs/screenshots/group.png) | ![Structured test cases for a challenge](docs/screenshots/testcases.png) |
| **Leaderboard** | **Scored submissions with feedback** |
| ![Group leaderboard](docs/screenshots/leaderboard.png) | ![Submissions with per-test-case feedback](docs/screenshots/submissions.png) |

## How it works

```mermaid
flowchart LR
    A[Member picks<br/>topic + difficulty] --> B[Challenge pipeline<br/>LangGraph]
    B --> C[(Elasticsearch)]
    B --> D[Private GitHub repo<br/>per member]
    D --> E[Notification<br/>in-app + SNS e-mail]
    E --> F[Member pushes code]
    F -->|GitHub webhook| G[Evaluation pipeline<br/>LangGraph]
    G --> H[Score + feedback]
    H --> I[Leaderboard XP]
```

1. **Create a challenge.** A group member enters a topic and picks Easy, Medium or Hard.
2. **Generate.** The challenge pipeline writes the problem statement, then a build plan and the test cases in parallel.
3. **Set up.** Each member gets a private repo `dojo-<challenge>-<user>`, a collaborator invite and a push webhook, plus a notification with the clone URL. They have 8 hours.
4. **Submit.** A push triggers the webhook. The backend clones that exact commit and the evaluation pipeline judges it against every test case.
5. **Score.** The submission gets a 0-100 score and written feedback. The leaderboard awards XP for the improvement over the member's previous best, so re-pushing the same solution earns nothing. Up to 3 pushes per challenge are evaluated.

## The AI pipelines

Both pipelines are [LangGraph](https://langchain-ai.github.io/langgraph/) state graphs in [`backend/services/agents/`](backend/services/agents/).

**Challenge generation** ([`challenge_graph.py`](backend/services/agents/challenge_graph.py))

```mermaid
flowchart LR
    S((start)) --> A[write_statement]
    A --> B[write_breakdown]
    A --> C[write_testcases]
    B --> E((end))
    C --> E
```

**Submission evaluation** ([`evaluation_graph.py`](backend/services/agents/evaluation_graph.py))

```mermaid
flowchart LR
    S((start)) --> A[review_testcases] --> B[write_verdict] --> E((end))
```

`review_testcases` has the model give a pass / partial / fail verdict per test case, with a reason pointing at the code. `write_verdict` computes the score from those verdicts in code, so the number always matches the per-case results. The code is read, not executed.

The model is configurable through environment variables and works with any provider LangChain supports:

| Setting | Effect |
| --- | --- |
| `GROQ_API_KEY` (+ optional `GROQ_MODEL`) | Use Groq. Default model: `openai/gpt-oss-120b` |
| `LLM_MODEL=provider:model` | Use any other provider, e.g. `google_genai:gemini-2.5-flash` or `openai:gpt-4o` (install that provider's `langchain-*` package and set its API key) |

## Features

- AI-written problem statements, build plans and structured test cases
- Automatic grading with per-test-case verdicts and written feedback
- One private GitHub repository per member, per challenge
- Group and global leaderboards
- In-app notifications, plus optional e-mail through AWS SNS
- JWT authentication

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | FastAPI, Python 3.12 |
| AI | LangGraph + LangChain (Groq by default) |
| Storage | Elasticsearch 8 |
| Integrations | GitHub API and webhooks, AWS SNS (optional) |
| Frontend | React 19, Vite, Tailwind CSS 4, React Router |

## Getting started

**Prerequisites:** Python 3.12, Node.js 20+, Docker, Git, and an LLM API key (a [Groq](https://console.groq.com/) key works out of the box).

### 1. Elasticsearch

```bash
cd backend
docker compose up -d elasticsearch
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then fill it in
uvicorn main:app --reload
```

The API runs at <http://localhost:8000>, with interactive docs at <http://localhost:8000/docs>. Indices are created automatically on startup.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. To point the UI at a different backend, set `VITE_API_URL` in `frontend/.env`.

### 4. GitHub webhook (needed for submissions)

GitHub has to reach your backend to report pushes. For local development, expose port 8000 with a tunnel such as [ngrok](https://ngrok.com/) and set `WEBHOOK_URL` to the public URL. The token in `GITHUB_ACCESS_TOKEN` needs the `repo` and `admin:repo_hook` scopes; challenge repos are created under that account.

## Configuration

All backend settings live in `backend/.env` (see [`backend/.env.example`](backend/.env.example)).

| Variable | Required | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | yes | Signs the JWTs |
| `ES_HOST` | no | Elasticsearch URL (default `http://localhost:9200`) |
| `GROQ_API_KEY`, `GROQ_MODEL` | one LLM key | Groq model used by the pipelines |
| `LLM_MODEL` | no | Overrides the model with any `provider:model` |
| `GITHUB_ACCESS_TOKEN` | for repos | Account that owns the challenge repos |
| `WEBHOOK_URL`, `WEBHOOK_SECRET` | for submissions | Public backend URL and the webhook signing secret |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `SNS_TOPIC_ARN` | no | E-mail notifications through SNS. When unset or invalid they are skipped and in-app notifications still work |
| `CORS_ORIGINS` | no | Comma-separated allowed origins |

## API overview

| Area | Endpoints |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET` `PUT` `DELETE /auth/me` |
| Groups | `GET` `POST /groups/`, `GET` `DELETE /groups/{id}`, `POST /groups/{id}/join`, `GET /groups/{id}/members` |
| Challenges | `POST /challenges/`, `GET /challenges/{id}`, `GET /challenges/group/{group_id}/previous`, `GET /challenges/feedback/{user_id}` |
| Test cases | `GET /testcases/{challenge_id}` |
| Submissions | `GET /submissions/`, `GET /submissions/{id}` |
| Leaderboard | `GET /leaderboard/global`, `GET /leaderboard/group/{group_id}` |
| Notifications | `GET /notifications/`, `POST /notifications/read-all` |
| Webhook | `POST /webhook` (GitHub push events, HMAC-verified) |

## Project structure

```
backend/
├── api/                 # FastAPI routers
├── manager/             # Data access for users, groups, test cases, leaderboard
├── schemas/             # Pydantic request/response models
├── search/              # Shared Elasticsearch client
├── services/
│   ├── agents/          # LangGraph pipelines (challenge generation, evaluation)
│   ├── github_service.py
│   ├── notifications.py # In-app notifications
│   ├── sns_notify.py    # AWS SNS e-mails (optional)
│   └── security.py      # JWT auth
├── utils/               # Index setup, git clone, password hashing
├── tests/
├── docker-compose.yml   # Elasticsearch + Kibana
└── main.py
frontend/
└── src/
    ├── pages/           # Auth, Dashboard, Group, Challenge, Submissions, Profile
    ├── components/      # Layout, notification bell, UI kit
    ├── api.js           # Backend client
    └── auth.jsx         # Session context
```

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests run both pipelines against a scripted stand-in for the model, so they need no API key or network.
