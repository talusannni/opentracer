# CortexTrace

**Open-source tracing and debugging platform for AI agents, LLM applications, and workflow automation.**

CortexTrace helps developers understand what happens inside AI systems by capturing execution traces for LLM calls, tool invocations, retrieval operations, side effects, and failures.

Debug faster, inspect execution paths, replay workflows safely, and identify performance bottlenecks.

---

## Why CortexTrace?

Traditional application monitoring tools were not designed for AI workloads.

When an AI workflow produces an unexpected result, developers often need answers to questions such as:

* Which prompt was executed?
* Which tools were called?
* What data was retrieved?
* Where did the failure occur?
* How much latency and cost were introduced?
* What changed between two executions?

CortexTrace provides structured observability specifically for AI applications.

---

## Features

### Tracing

* LLM call tracing
* Tool call tracing
* Retrieval tracing
* Side-effect tracing
* Error tracing
* Parent-child span relationships

### Replay

* Replay previous executions
* Modify inputs and parameters
* Dry-run mode for safe experimentation
* Compare original and replayed executions

### Security

* User registration
* JWT authentication
* API key authentication
* Rate limiting
* Security headers

### Storage

* SQLite support for development
* PostgreSQL support for production
* Alembic database migrations

### Developer Experience

* FastAPI backend
* Python SDK
* OpenAPI documentation
* Health checks
* Integration tests

---

# Quick Start

## 1. Clone Repository

```bash
git clone https://github.com/talusannni/opentracer.git
cd opentracer/backend
```

## 2. Configure Environment

```bash
cp .env.example .env
```

The default configuration uses SQLite and works without additional setup.

## 3. Run Database Migrations

```bash
alembic upgrade head
```

## 4. Start CortexTrace

```bash
uvicorn app.main:app --reload
```

## 5. Open API Documentation

```text
http://localhost:8000/docs
```

---

# Create Your First User

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
-H "Content-Type: application/json" \
-d '{
  "username":"demo",
  "email":"demo@example.com",
  "password":"Demo@123"
}'
```

---

# Login

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
-H "Content-Type: application/x-www-form-urlencoded" \
-d "username=demo&password=Demo@123"
```

Save the returned JWT token.

---

# Create an API Key

```bash
curl -X POST "http://localhost:8000/api/v1/auth/api-keys" \
-H "Authorization: Bearer YOUR_JWT_TOKEN"
```

Save the returned API key.

---

# Send Your First Trace

```python
from cortextrace_sdk import Tracer

tracer = Tracer(
    api_url="http://localhost:8000/api/v1"
)

with tracer.llm_call("example_llm") as span:
    span.set_input(
        model="gpt-4",
        prompt="Explain quantum computing"
    )

    span.set_output(
        response="Quantum computing is..."
    )

tracer.close()
```

---

# View Trace Data

Swagger Documentation:

```text
http://localhost:8000/docs
```

Health Check:

```text
http://localhost:8000/health
```

Trace Endpoint:

```text
GET /api/v1/trace/{trace_id}
```

---

# Architecture

```text
Your AI Application
        │
        ▼
 CortexTrace SDK
        │
        ▼
 CortexTrace API
        │
        ▼
SQLite / PostgreSQL
```

Production deployments may optionally use:

```text
Internet
    │
    ▼
 Nginx
    │
    ▼
Gunicorn/Uvicorn
    │
    ▼
 CortexTrace
    │
    ▼
PostgreSQL
```

---

# Development

Run tests:

```bash
pytest
```

Run migrations:

```bash
alembic upgrade head
```

---

# Deployment

For production deployment instructions, see:

```text
DEPLOYMENT.md
```

---

# Documentation

* API Documentation: `/docs`
* Deployment Guide: `DEPLOYMENT.md`
* Contributing Guide: `CONTRIBUTING.md`
* Security Policy: `SECURITY.md`

---

# Contributing

Contributions are welcome.

Please read:

```text
CONTRIBUTING.md
```

before submitting pull requests.

---

# License

Licensed under the MIT License.

See:

```text
LICENSE
```

for details.