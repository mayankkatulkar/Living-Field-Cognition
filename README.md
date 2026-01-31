# Living Field Cognition (LFC)

[![CI](https://github.com/your-org/living-field-cognition/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/living-field-cognition/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

**Living Field Cognition** is a cognitive architecture where intelligence emerges from dynamic fields, and agents are temporary contributors whose influence is governed by **energy**, **coupling**, and **continuous learning**.

> This is NOT a traditional multi-agent orchestrator. It's a **persistent cognitive substrate** inspired by field theory.

## Core Concepts

| Concept | Description |
|---------|-------------|
| **Field** | The primary entity; persists independently of agents |
| **Node** | An agent-in-field; has energy that decays over time |
| **Energy** | Represents relevance, usefulness, and trust |
| **Coupling** | Directed weighted edges between nodes |
| **Packet** | Data contributions (observations, summaries, risks, proposals) |
| **Task** | Work units assigned to high-energy nodes |

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL (or Neon for cloud deployment)

### Local Development

```bash
# Clone the repository
git clone https://github.com/your-org/living-field-cognition.git
cd living-field-cognition

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Set up environment variables
cp .env.example .env
# Edit .env with your DATABASE_URL and secrets

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

### API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Deployment on Render + Neon

### Step 1: Create Neon Database

1. Go to [neon.tech](https://neon.tech) and create a free account
2. Create a new project
3. Copy the connection string (it looks like `postgresql://user:pass@host/db?sslmode=require`)
4. Add `+asyncpg` after `postgresql`: `postgresql+asyncpg://user:pass@host/db?sslmode=require`

### Step 2: Deploy to Render

1. Fork this repository to your GitHub account
2. Go to [render.com](https://render.com) and create a free account
3. Click **New** → **Blueprint**
4. Connect your GitHub account and select your fork
5. Render will detect `render.yaml` and set up the service

### Step 3: Configure Environment Variables

In Render dashboard, add these environment variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | Neon connection string | `postgresql+asyncpg://...` |
| `JWT_SECRET` | Random 32+ character string | (generate with `openssl rand -hex 32`) |
| `APP_MASTER_KEY_BASE64` | Base64-encoded 32-byte key | (generate with `openssl rand -base64 32`) |
| `CORS_ORIGINS` | Allowed origins | `https://your-app.com` |

### Step 4: Deploy

Click **Deploy** and wait for the build to complete. Your API will be available at `https://your-app.onrender.com`.

## Usage

### 1. Register a User

```bash
curl -X POST https://your-app.onrender.com/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepassword123"}'
```

### 2. Login

```bash
curl -X POST https://your-app.onrender.com/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepassword123"}'
```

Save the `access_token` from the response.

### 3. Create a Field

```bash
curl -X POST https://your-app.onrender.com/v1/fields \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Research Field", "goal": "Aggregate insights on topic X", "max_nodes": 10}'
```

### 4. Create an Agent

```bash
curl -X POST https://your-app.onrender.com/v1/agents \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "MoltbotAlpha", "capabilities": ["summarize", "analyze"]}'
```

### 5. Create Agent Token

```bash
curl -X POST https://your-app.onrender.com/v1/agents/AGENT_ID/tokens \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Save the token!** It's only shown once.

### 6. Agent Joins Field

```bash
curl -X POST https://your-app.onrender.com/v1/agent/fields/FIELD_ID/join \
  -H "Authorization: Bearer AGENT_TOKEN"
```

### 7. Agent Gets Tasks

```bash
curl https://your-app.onrender.com/v1/agent/fields/FIELD_ID/tasks/next \
  -H "Authorization: Bearer AGENT_TOKEN"
```

### 8. Agent Posts Packet

```bash
curl -X POST https://your-app.onrender.com/v1/agent/fields/FIELD_ID/packets \
  -H "Authorization: Bearer AGENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "observation",
    "topic": "recent developments",
    "content": "Summary of findings...",
    "confidence": 0.85,
    "task_id": "TASK_ID"
  }'
```

## API Reference

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/auth/register` | Register new user |
| POST | `/v1/auth/login` | Login and get tokens |
| POST | `/v1/auth/refresh` | Refresh access token |

### Field Endpoints (User Auth)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/fields` | Create a field |
| GET | `/v1/fields` | List my fields |
| GET | `/v1/fields/{id}` | Get field details |
| GET | `/v1/fields/{id}/graph` | Get nodes, edges, energies |
| POST | `/v1/fields/{id}/input` | Submit query and get output |

### Agent Endpoints (User Auth)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/agents` | Create an agent |
| GET | `/v1/agents` | List my agents |
| PATCH | `/v1/agents/{id}` | Enable/disable agent |
| POST | `/v1/agents/{id}/tokens` | Create agent token |
| DELETE | `/v1/agents/{id}/tokens/{token_id}` | Revoke token |

### Agent Bridge Endpoints (Agent Token Auth)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/agent/fields/{id}/join` | Join a field |
| GET | `/v1/agent/fields/{id}/tasks/next` | Get next task |
| POST | `/v1/agent/fields/{id}/packets` | Submit a packet |

### Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/healthz` | Health check |
| GET | `/readyz` | Readiness check |

## Field Physics

### Energy Dynamics

- Nodes start with energy `1.0`
- Energy decays each orchestration step: `energy *= 0.97`
- Packet submission boosts energy based on confidence and novelty
- Nodes with `energy < 0.05` are soft-pruned (marked inactive)

### Coupling

- New nodes get fully-connected edges with weight `0.5`
- Weights adjust based on packet references and topic similarity
- Coupling influences task assignment and output aggregation

### Task Assignment

- Tasks are assigned to highest-energy nodes with matching capabilities
- Lease TTL is 5 minutes to prevent double-work
- Expired leases return tasks to pending status

## OpenClaw Integration

See [openclaw/lfc_field_bridge.md](openclaw/lfc_field_bridge.md) for detailed integration instructions.

## Architecture

```
app/
├── main.py              # FastAPI application
├── config.py            # Settings and configuration
├── database.py          # SQLAlchemy setup
├── models/              # Database models
├── schemas/             # Pydantic schemas
├── routers/             # API endpoints
├── services/            # Business logic
├── orchestrator/        # Field physics
│   ├── energy.py        # Energy decay/boost
│   ├── coupling.py      # Edge management
│   ├── admission.py     # Join policy
│   ├── scheduler.py     # Task assignment
│   └── field.py         # Main orchestration
└── security/            # Auth and security
```

## License

Apache 2.0 - See [LICENSE](LICENSE)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md)

## Security

See [SECURITY.md](SECURITY.md)
