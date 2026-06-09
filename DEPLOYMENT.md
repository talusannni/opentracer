# CortexTrace Deployment Guide

This guide covers deploying CortexTrace in production environments.

## Deployment Types

### Local Development

For local development, testing, and evaluation, follow the instructions in `README.md`.

Recommended stack:

* SQLite
* Uvicorn
* Single server

### Production Deployment

For production deployments, the recommended stack is:

* PostgreSQL 14+
* Gunicorn + Uvicorn Workers
* Nginx Reverse Proxy
* Ubuntu 22.04 LTS or newer
* TLS/HTTPS using Let's Encrypt

Architecture:

Internet
↓
Nginx
↓
Gunicorn/Uvicorn
↓
CortexTrace
↓
PostgreSQL

Redis is optional and may be used for caching, rate limiting, or future platform features.

---

## Minimum Production Requirements

Suitable for small teams and internal deployments.

| Resource | Minimum        |
| -------- | -------------- |
| CPU      | 1 vCPU         |
| Memory   | 2 GB RAM       |
| Storage  | 20 GB SSD      |
| Database | PostgreSQL 14+ |

---

## Recommended Production Requirements

Suitable for moderate workloads.

| Resource | Recommended    |
| -------- | -------------- |
| CPU      | 2–4 vCPU       |
| Memory   | 4–8 GB RAM     |
| Storage  | 50+ GB SSD     |
| Database | PostgreSQL 14+ |
| Redis    | Optional       |

---

## Prerequisites

Before deployment ensure:

* PostgreSQL is installed and accessible
* A domain name is configured
* TLS certificates can be provisioned
* Firewall rules allow HTTP/HTTPS traffic
* CortexTrace has been verified locally using the README instructions

---

## Environment Configuration

Copy the example configuration:

```bash
cp .env.example .env
```

Update production settings:

```bash
ENVIRONMENT=production
DEBUG=false

DATABASE_URL=postgresql://username:password@localhost:5432/cortextrace

SECRET_KEY=<generate-a-secure-random-secret>

LOG_LEVEL=INFO
```

Generate a secure secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Security recommendations:

* Never commit `.env`
* Use unique database credentials
* Rotate secrets periodically
* Restrict database access to trusted hosts only