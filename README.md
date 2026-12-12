# Task & Project Management REST API

[![CI/CD](https://github.com/aditi-nayak-ai/Task-Project-Management-REST-API/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/aditi-nayak-ai/Task-Project-Management-REST-API/actions/workflows/ci-cd.yml)

A production-style backend for managing projects and tasks, built with FastAPI and PostgreSQL, with JWT authentication, project-scoped role-based access control, audit logging and a Streamlit dashboard.

| Service | URL |
|---|---|
| Streamlit Dashboard | https://task-project-management-rest-api.onrender.com |
| Swagger API Docs | https://task-project-management-rest-api-1.onrender.com/docs |
| Base API URL | https://task-project-management-rest-api-1.onrender.com |

> Both services run on Render's free tier. The first request after idle time may take 30–60 seconds. New accounts can be registered through `POST /auth/register` and receive the `user` role.

## Highlights

- **Project-scoped RBAC:** a manager can create or edit tasks only on projects they are assigned to.
- **Safe concurrent edits:** a `version` field prevents silent overwrites.
- **Revocable sessions:** refresh tokens are stored only as SHA-256 hashes.
- **Auditability:** task, project and role changes are logged and queryable by admins.
- **Automated delivery:** GitHub Actions lints, tests, builds the image and triggers deployment.

## Architecture

```mermaid
flowchart LR
    U[User] --> D[Streamlit Dashboard]
    D --> A[FastAPI]
    C[API Client] --> A
    A --> S[JWT Auth + RBAC]
    S --> R[Projects / Tasks / Users]
    R --> DB[(PostgreSQL)]
    R --> L[Audit Log]
    L --> DB
```

## Dashboard

The Streamlit dashboard adapts to the signed-in role: admins manage users, projects and tasks, while the `user` role sees only its assigned tasks.

**Admin overview**

![Admin dashboard](screenshots/dashboard-admin.png)

**Task management with version-checked updates**

![Task management](screenshots/dashboard-tasks.png)

**User and role management (admin only)**

![Users and roles](screenshots/dashboard-users-roles.png)

**Restricted `user` view**

![User role view](screenshots/dashboard-user-view.png)

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI, Python 3.13, Gunicorn + Uvicorn workers |
| Data | PostgreSQL, SQLite (local and tests), SQLAlchemy 2.x, Alembic |
| Security | python-jose (JWT), passlib/bcrypt, slowapi |
| Frontend | Streamlit |
| DevOps | Docker, Docker Compose, GitHub Actions, Render |
| Quality | pytest, httpx, ruff |

## Roles

| Role | Permissions |
|---|---|
| `user` | Read own profile and assigned tasks |
| `manager` | Create, update and delete tasks on scoped projects |
| `admin` | Manage users, roles, projects, tasks, manager assignments and audit logs |

## API Overview

Interactive docs: [Swagger UI](https://task-project-management-rest-api-1.onrender.com/docs)

| Group | Method | Endpoint | Access |
|---|---|---|---|
| Auth | POST | `/auth/register` | Public |
| Auth | POST | `/auth/login` | Public |
| Auth | POST | `/auth/refresh` | Valid refresh token |
| Auth | POST | `/auth/logout` | Valid refresh token |
| Users | GET | `/users/me` | Any user |
| Users | GET | `/users/` | Admin |
| Users | PATCH | `/users/{user_id}/role` | Admin |
| Projects | POST | `/projects/` | Admin |
| Projects | GET | `/projects/`, `/projects/{project_id}` | Any user |
| Projects | PATCH, DELETE | `/projects/{project_id}` | Admin |
| Projects | GET, POST, DELETE | `/projects/{project_id}/managers[/{user_id}]` | Admin |
| Tasks | POST | `/tasks/` | Admin, scoped manager |
| Tasks | GET | `/tasks/`, `/tasks/{task_id}` | Any user (users see only assigned tasks) |
| Tasks | PATCH, DELETE | `/tasks/{task_id}` | Admin, scoped manager |
| Audit | GET | `/audit-logs/` | Admin |
| Health | GET | `/`, `/health/db` | Public |

PATCH requests on projects and tasks require the current `version`.

## Performance Benchmark

Client-side response times against the hosted Render API, measured on 11 December 2026 with a Python script.

**Summary:** 140/140 measured requests succeeded, with 0 failures. All 30 temporary tasks were cleaned up.

--Benchmark summary <img width="1920" height="1080" alt="concurrent-benchmark-results webp" src="https://github.com/user-attachments/assets/e6f51d4a-fb98-4297-aa1a-a0718abbc1a6" />


### Sequential requests

| Operation | Endpoint | Successful | Average | Median | P95 |
|---|---|---|---|---|---|
| Create | `POST /tasks/` | 30/30 | 307 ms | 283 ms | 470 ms |
| List | `GET /tasks/` | 30/30 | 274 ms | 266 ms | 309 ms |
| Retrieve | `GET /tasks/{task_id}` | 30/30 | 271 ms | 264 ms | 300 ms |
| Update | `PATCH /tasks/{task_id}` | 30/30 | 293 ms | 271 ms | 401 ms |

--Sequential benchmark: create, list, retrieve <img width="1920" height="1080" alt="sequential-benchmark-create-list-retrieve webp" src="https://github.com/user-attachments/assets/8fa62d92-63d1-418a-942c-d80d83776a21" />


--Sequential benchmark: list, retrieve, update <img width="1920" height="1080" alt="sequential-benchmark-list-retrieve-update webp" src="https://github.com/user-attachments/assets/2ca67694-407d-4713-be42-2cca59a75174" />


### Concurrent reads: `GET /tasks/?page=1&limit=10`

| Workers | Successful | Failed | Average | Median | P95 |
|---|---|---|---|---|---|
| 2 | 10/10 | 0 | 1.190 s | 1.199 s | 1.616 s |
| 5 | 10/10 | 0 | 1.678 s | 1.663 s | 1.777 s |

--Concurrent benchmark <img width="1920" height="1080" alt="concurrent-benchmark-results webp" src="https://github.com/user-attachments/assets/3cfd6ae4-ff4b-4e09-8728-dcd6ed9e5d9a" />


> These figures include network and hosting effects. This is a small concurrency check, not a load test: P95 on 10 requests is only indicative, and throughput, CPU, memory and query timings were not measured. Login and setup are excluded.

## Quick Start

```bash
git clone https://github.com/aditi-nayak-ai/Task-Project-Management-REST-API.git
cd Task-Project-Management-REST-API
cp .env.example .env   # set a SECRET_KEY of 32+ characters
docker compose up --build
```

API docs: http://localhost:8000/docs · Dashboard: http://localhost:8501

Run tests:

```bash
pytest --cov=app --cov-report=term-missing
```

## Deployment

Migrations run before the server starts, not during app startup. Set `RUN_MIGRATIONS_ON_STARTUP=false` and use:

```bash
alembic upgrade head && gunicorn app.main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --timeout 120
```

## Security

- Secrets are kept in environment variables; `.env` is git-ignored.
- Auth routes are rate limited.
- Pre-commit hooks (ruff, gitleaks, detect-private-key) help catch secrets before commit.

## Known Limitations

- Access tokens stay valid until expiry after logout.
- Registration does not verify email addresses.
- In-memory rate limit counters are not shared between workers.
- Some routers (projects, users, audit) have lower test coverage.
