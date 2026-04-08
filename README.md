---
title: MailSort Enterprise Email Triage
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
tags:
  - openenv
  - reinforcement-learning
  - email-triage
license: bsd-3-clause
---

<div align="center">
  <img src="https://img.shields.io/badge/OpenEnv-Compatible-indigo?style=for-the-badge&logo=openai" alt="OpenEnv Compatible" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/License-BSD_3--Clause-green?style=for-the-badge" alt="License" />
  
  <h1 align="center">MailSort — Enterprise Email Triage</h1>
  <p align="center"><strong>A production-ready OpenEnv environment for training and evaluating AI agents on real-world enterprise email triage.</strong></p>
</div>

---

## Why Email Triage?

Enterprise teams receive hundreds of emails per day. Misclassifying an urgent escalation as routine costs money and damages relationships. Failing to detect phishing exposes the company to breaches. A well-trained triage agent provides measurable operational value immediately.

This environment fills a critical gap in the ecosystem. While existing OpenEnv benchmarks focus on code, games, or web navigation, **MailSort provides the first structured environment for document understanding + decision-making under priority pressure.**

---

## Quick Start

### Local Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server (includes the interactive web UI!)
uvicorn server.app:app --host 0.0.0.0 --port 8000 --reload
```

<details>
<summary><strong>Using Docker</strong></summary>

```bash
docker build -t mailsort-env .
docker run -p 8000:8000 mailsort-env
```
</details>

---

## Environments & Tasks

MailSort features three tasks of increasing difficulty that mirror real-world workflows:

### Task 1: `email_classify` (Easy)
- **Objective**: Classify a single enterprise email into one of six categories and assign a priority level.
- **Steps**: 1
- **Baseline (Qwen2.5-72B)**: ~0.80

### Task 2: `email_rank` (Medium)
- **Objective**: Given 5 mixed enterprise emails in random order, rank them from most to least urgent AND classify each one.
- **Steps**: 1
- **Baseline (Qwen2.5-72B)**: ~0.60

### Task 3: `email_triage` (Hard)
- **Objective**: Full multi-step triage of three complex emails, including phishing detection, department routing, and response drafting.
- **Steps**: 3
- **Baseline (Qwen2.5-72B)**: ~0.52

---

## Spaces & Specifications

### Observation Space

The agent receives a `MailSortObservation` JSON object after each interaction. 

<details>
<summary><strong>View Schema Definition</strong></summary>

| Field | Type | Description |
|-------|------|-------------|
| `task_name` | `string` | Active task ID |
| `task_description` | `string` | Full task description shown at episode start |
| `step_description` | `string` | Instructions for the **current** step |
| `emails` | `list[Email]` | Email objects the agent must process |
| `step` | `int` | Current step number (0 = not started, 1+ = in progress) |
| `max_steps` | `int` | Total steps in this episode |
| `feedback` | `string\|null` | Grader feedback from the previous step |
| `last_action_error` | `string\|null` | Validation error if last action was malformed |
| `done` | `bool` | Whether the episode has ended |
| `reward` | `float` | Reward for the last step |

**Email Object Fields:**
- `id`: Unique email ID (e.g. `e1_01`)
- `subject`: Email subject line
- `sender_email` & `sender`: Originator details
- `body`: Email text content
- `metadata`: Extra signals like recipient count.
</details>

### Action Space

The agent returns a `MailSortAction` JSON object based on what the step demands. All fields are optional depending on the active stage.

<details>
<summary><strong>View Expected Response Objects</strong></summary>

- **Classification Entry:**
  ```json
  {"email_id": "e1_01", "category": "urgent", "priority": "critical", "is_phishing": false}
  ```
  *(Categories: `spam`, `urgent`, `routine`, `billing`, `hr`, `security`)*  
  *(Priorities: `critical`, `high`, `medium`, `low`)*

- **Ranking Output:** List of ordered email IDs:
  ```json
  ["e1_04", "e1_01", ...]
  ```

- **Routing Entry:**
  ```json
  {"email_id": "e3_02", "dept": "support"}
  ```
  *(Departments: `engineering`, `support`, `hr`, `finance`, `security`, `management`, `sales`)*
</details>

---

## Reward Function & Baseline Evaluation

The reward function maps the accuracy of the agent using a **continuous evaluation signal**, rewarding generalized reasoning and penalizing formatting mistakes.

- **Category Classification:** Partial credit via adjacency table.
- **Ranking Quality:** Evaluated via Kendall Tau correlation.
- **Phishing Detection:** Binary exact-match accuracy.
- **Response Quality:** Evaluated automatically using keyword and length-based heuristics.

### Baseline Execution

```bash
export HF_TOKEN="your-huggingface-token"
export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"

python inference.py
```

---

## API Reference

Run inference using standard REST API endpoints:

### `POST /reset`
Start a new episode and retrieve initial observations.

```bash
curl -X POST http://localhost:8000/reset \
  -H "Content-Type: application/json" \
  -d '{"task": "email_classify"}'
```

<details>
<summary><strong>View Other Endpoints</strong></summary>

- `POST /step`: Submit your synthesized JSON action via action payload dict.
- `GET /state`: Return the full JSON serialization of the current internal simulation tree.
- `GET /tasks`: Enumerate registered tasks with difficulty definitions.
- `GET /health`: Container liveness probe.
</details>

---

## Architecture Layout

```text
mailsort-env/
├── client.py              # Environment proxy interface
├── Dockerfile             # Container definition
├── inference.py           # Evaluation pipeline for baselines
├── models.py              # Schema types & validaiton (Pydantic)
├── openenv.yaml           # Manifest properties
└── server/
    ├── app.py             # FastAPI App Engine & UI Component Mounts
    ├── email_data.py      # Rich synthetic enterprise email corpus
    ├── environment.py     # State management mechanics
    ├── rewards.py         # Advanced multi-metric grading formulas
    └── tasks.py           # Objective definitions and handlers
```

---
<div align="center">
  <p><i>Engineered for rigorous evaluation in Document AI and Autonomous Function Calling algorithms.</i></p>
</div>
