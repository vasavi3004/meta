<<<<<<< HEAD
# Mata_hack
production-style OpenEnv environment that simulates a real-world support workflow: email triage, intent routing, and customer-response drafting.
=======
# Mata Hackathon: OpenEnv Email Operations Environment

A production-style OpenEnv environment that simulates a real-world support workflow: email triage, intent routing, and customer-response drafting.

This project is split into **separate frontend and backend** modules so teams can iterate independently on model logic and UX.

## Why This Environment

Most AI support agents fail in real operations because they need more than a one-shot classifier. They must:

- classify spam reliably,
- detect intent and escalation risk,
- draft safe and useful replies,
- improve over a trajectory with partial reward signals.

This environment models that full workflow.

## Project Structure

```text
Mata/
  backend/
    app/
      data/
      __init__.py
      env.py
      models.py
      tasks.py
    __init__.py
    api.py
    run_backend.py
    baseline/
      run_agent.py
  frontend/
    app.py
  inference.py
  validate.sh
  openenv.yaml
  Dockerfile
  requirements.txt
  README.md
```

## OpenEnv Spec Compliance

Implemented in backend with typed Pydantic models:

- `Observation`: `backend/app/models.py`
- `Action`: `backend/app/models.py`
- `Reward`: `backend/app/models.py`
- `State`: `backend/app/models.py`

Environment API:

- `reset() -> Observation`
- `step(action: Action) -> (Observation, Reward, bool, info)`
- `state() -> State`

OpenEnv metadata:

- `openenv.yaml` includes entrypoint, model references, reward range, and task registry.

## Tasks and Agent Graders

Three deterministic tasks (easy -> medium -> hard), each scored in `[0.0, 1.0]`.

1. `spam_triage_easy` (easy)
   - Objective: classify incoming emails as `spam` or `not_spam`.
   - Grader: classification correctness + confidence calibration.

2. `intent_routing_medium` (medium)
   - Objective: identify intent (`refund`, `complaint`, `inquiry`, etc.) and decide escalation.
   - Grader: intent match + escalation correctness + confidence quality.

3. `response_quality_hard` (hard)
   - Objective: draft policy-safe customer responses.
   - Grader: intent accuracy + required keyword coverage + politeness + length checks + harmful-language penalties.

## Reward Function Design

Trajectory-level signal in every step:

- positive partial scores for sub-goals,
- small per-step time penalty,
- penalty for repeated actions (loop behavior),
- harmful-response penalty in hard task.

This ensures non-binary learning signal across the entire episode.

## Action and Observation Spaces

### Observation

- `task_id`
- `difficulty`
- `objective`
- `current_email` (sender, subject, body)
- `step_count`
- `remaining`
- `running_score`
- `last_feedback`

### Action

- `action_type`: `classify | route | draft_reply | ignore | noop`
- `classification`: `spam | not_spam` (optional)
- `intent`: `refund | complaint | inquiry | account | bug | other` (optional)
- `escalate`: bool
- `response`: free text
- `confidence`: float `[0.0, 1.0]`

## Baseline Inference (OpenAI API)

File: `backend/baseline/run_agent.py`

- Uses `OPENAI_API_KEY` from environment.
- Uses deterministic parameters (`temperature=0`, fixed `seed`) for reproducibility.
- Runs all three tasks and writes `baseline_scores.json`.

Run:

```bash
set OPENAI_API_KEY=your_key_here
python backend/baseline/run_agent.py
```

Example output format:

```text
spam_triage_easy: 0.7400
intent_routing_medium: 0.6200
response_quality_hard: 0.5100
overall: 0.6233
```

## Frontend (Best UI)

File: `frontend/app.py`

UI includes:

- visual task switching,
- live email panel,
- rich action console,
- trajectory log table,
- progress and score chips,
- modern gradient/card styling suitable for demo day.

Run UI locally:

```bash
streamlit run frontend/app.py --server.port 7860
```

## Optional Backend API

FastAPI service in `backend/api.py` for remote agents/services.

Endpoints:

- `GET /health`
- `GET /tasks`
- `POST /reset/{task_id}`
- `POST /step/{task_id}`
- `GET /state/{task_id}`

Run backend API:

```bash
python backend/run_backend.py
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Docker (Required)

Build and run:

```bash
docker build -t mata-openenv .
docker run -p 7860:7860 mata-openenv
```

The container launches the Streamlit frontend, with backend modules included in the image.

## Hugging Face Spaces Deployment

1. Create a new **Docker Space**.
2. Push these files to the Space repository.
3. Ensure `Dockerfile` and `requirements.txt` are present at root.
4. Add tags including `openenv` in Space settings/README metadata.
5. Launch; app serves on port `7860`.

## Validation & Inference

### Manual Validation

Use OpenEnv CLI (if installed):

```bash
openenv validate .
```

If CLI is unavailable in your machine, run local checks:

- `python -m compileall backend frontend`
- `docker build -t mata-openenv .`

### Pre-Submission Validation Script

**For Linux / macOS / WSL:**

Run all three validation checks (connectivity, docker build, schema validation):

```bash
bash validate.sh . http://localhost:7860
```

**For Windows (PowerShell):**

Run validation checks manually:

```powershell
# 1. Test connectivity
curl -X POST http://localhost:7860/reset -H "Content-Type: application/json" -d '{}'

# 2. Build Docker
docker build -t mata-openenv .

# 3. Validate OpenEnv schema (if installed)
openenv validate .
```

### Baseline Inference Script

Run the OpenAI-based inference agent on all three tasks with proper output formatting:

```bash
export HF_TOKEN=your_key_here
export API_BASE_URL=https://api.openai.com/v1
export MODEL_NAME=gpt-4o-mini
python inference.py
```

Windows PowerShell:

```powershell
$env:HF_TOKEN="your_key_here"
$env:API_BASE_URL="https://api.openai.com/v1"
$env:MODEL_NAME="gpt-4o-mini"
python inference.py
```

Output format (stdout):
```
[START] task=spam_triage_easy env=mata-email-ops model=gpt-4o-mini
[STEP]  step=1 action=classify reward=0.98 done=false error=null
[STEP]  step=2 action=classify reward=0.85 done=false error=null
...
[END]   success=true steps=5 score=0.89 rewards=0.98,0.85,0.92,0.75,0.95
```

Results saved to `inference_results.json`.

## Recommended Modules and Tools for This Hackathon

Core stack:

- Python 3.11
- Pydantic v2 for typed contract models
- Streamlit for fast, polished UX
- FastAPI for backend endpoints
- Docker for reproducible deployment
- OpenAI API for baseline agent scoring

Development tools:

- `pytest` for future unit tests
- `ruff` for linting
- `openenv` CLI for schema validation

## Project Conditions and Quality Checklist

- Real-world workflow (not toy/game): yes
- Full OpenEnv API: yes
- Three graded tasks with deterministic scorers: yes
- Reward shaping with partial progress: yes
- Baseline script with reproducibility knobs: yes
- Dockerized and HF-ready: yes
- Clear README for judges and users: yes
>>>>>>> 081fdc6 (Initial commit)
