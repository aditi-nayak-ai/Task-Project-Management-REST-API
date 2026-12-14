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

- **Project-scoped RBAC:** managers can create, update and delete tasks only within projects to which they are assigned.
- **Safe concurrent edits:** a `version` field prevents silent overwrites.
- **Revocable sessions:** refresh tokens are stored only as SHA-256 hashes.
- **Auditability:** task, project and role changes are logged and queryable by admins.
- **Automated delivery:** GitHub Actions lints, tests, builds the image and triggers deployment.

## Architecture

```mermaid
flowchart TD
    A[Client / Browser] --> B[Streamlit Dashboard]
    B --> C[FastAPI REST API]
    A2[API Client] --> C
    C --> D[JWT Authentication]
    C --> E[Project-scoped RBAC]
    C --> F[Business Logic]
    F --> G[(PostgreSQL)]
    F --> H[Audit Logging]
    H --> G
    I[Alembic Migrations] --> G
    J[GitHub Actions: lint, test, build] --> K[Render Deploy Hook]
    K --> L[Render Deployment]
```

## Dashboard

The Streamlit dashboard adapts to the signed-in role. Admins manage users, projects and tasks; managers manage tasks within their assigned projects; and users can view their assigned tasks.


**Admin Dashboard**

*Overview of users, projects, tasks, and overall activity.*

<img width="1920" height="1080" alt="Screenshot (498)" src="https://github.com/user-attachments/assets/e8c20623-b757-446a-9521-2daa2847dd93" />


**Task Management**

*Manage tasks, priorities, statuses, and assignments.*

<img width="1920" height="1080" alt="Screenshot (497)" src="https://github.com/user-attachments/assets/04f8c3a9-a83f-4289-8305-4ce5551f986b" />


**Users & Roles**

*Role-based access management for Admin, Manager, and User.*

<img width="1920" height="1080" alt="Screenshot (499)" src="https://github.com/user-attachments/assets/99f5f8f1-3ab2-4060-9f90-f83db2e89ebd" />


**Restricted Viewer Dashboard**

*Personalized dashboard displaying assigned tasks with restricted access.*

<img width="1920" height="1080" alt="Screenshot (501)" src="https://github.com/user-attachments/assets/07b80b63-dee2-4bdd-b3a9-aa492fa22203" />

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
| `manager` | Create, update and delete tasks within assigned projects |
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

Client-side response times measured against the hosted Render API on 11 December 2026 using a Python benchmark script.

**Summary:** 140/140 measured requests succeeded, with 0 failures. All 30 temporary tasks were cleaned up.

 **Concurrent benchmark results**  <img width="1920" height="1080" alt="concurrent-benchmark-summary-cleanup webp" src="https://github.com/user-attachments/assets/98d870a9-4a1f-4fc7-a48f-90c39b63c364" />
### Sequential Request Results

| Operation | Endpoint | Successful | Average | Median | P95 |
|---|---|---|---|---|---|
| Create | `POST /tasks/` | 30/30 | 307 ms | 283 ms | 470 ms |
| List | `GET /tasks/` | 30/30 | 274 ms | 266 ms | 309 ms |
| Retrieve | `GET /tasks/{task_id}` | 30/30 | 271 ms | 264 ms | 300 ms |
| Update | `PATCH /tasks/{task_id}` | 30/30 | 293 ms | 271 ms | 401 ms |

 **Sequential benchmark:** create, list and retrieve  <img width="1920" height="1080" alt="sequential-benchmark-create-list-retrieve webp" src="https://github.com/user-attachments/assets/2e4eadf3-8aae-47ce-92b0-c1c124abb23f" />
 **Sequential benchmark:** list, retrieve and update <img width="1920" height="1080" alt="sequential-benchmark-list-retrieve-update webp" src="https://github.com/user-attachments/assets/52375798-7db1-4a90-ae2b-e1898ff3545c" />


### Concurrent Read Results

Endpoint: `GET /tasks/?page=1&limit=10`

| Workers | Successful | Failed | Average | Median | P95 |
|---|---|---|---|---|---|
| 2 | 10/10 | 0 | 1.190 s | 1.199 s | 1.616 s |
| 5 | 10/10 | 0 | 1.678 s | 1.663 s | 1.777 s |

 **Concurrent benchmark results** <img width="1920" height="1080" alt="concurrent-benchmark-results webp" src="https://github.com/user-attachments/assets/9fea8007-b58b-4bb6-b061-a51c4e633f66" />


> These figures include network and hosting effects. This is a small concurrency check, not a load test: P95 on 10 requests is only indicative, and throughput, CPU, memory and query timings were not measured. Login and setup are excluded.

## Quick Start

```powershell
git clone https://github.com/aditi-nayak-ai/Task-Project-Management-REST-API.git
cd Task-Project-Management-REST-API

Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Edit `.env` and set `SECRET_KEY` to the generated value (32+ characters). On macOS or Linux, use `cp .env.example .env` instead of `Copy-Item`.

With Docker Desktop installed and running:

```powershell
docker compose up --build
```

The local services will be available at:

- **Dashboard:** http://localhost:8501
- **API:** http://localhost:8000
- **Swagger UI:** http://localhost:8000/docs

To stop the services:

```bash
docker compose down
```

## Live Application

- **Dashboard:** [Task Manager](https://task-project-management-rest-api.onrender.com)
- **API Base URL:** [REST API](https://task-project-management-rest-api-1.onrender.com)
- **Swagger API Documentation:** [Interactive API Docs](https://task-project-management-rest-api-1.onrender.com/docs)

## Testing

The project uses Pytest for automated testing and Ruff for code quality checks.

- Automated tests using Pytest
- Code linting using Ruff
- Test coverage reporting
- PostgreSQL migration validation
- Alembic schema consistency checks
- Automated CI workflow for verification

Run tests with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

Run linting:

```bash
ruff check .
```

## Deployment

Migrations run before the server starts, not during app startup. Set `RUN_MIGRATIONS_ON_STARTUP=false` and use:

```bash
alembic upgrade head && gunicorn app.main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --timeout 120
```

## Security

- Secrets are kept in environment variables; `.env` is git-ignored.
- Authentication routes are rate limited.
- Pre-commit hooks (Ruff, Gitleaks and detect-private-key) help catch secrets before commits.
- JWT authentication protects restricted API endpoints.
- Role-Based Access Control enforces permissions based on user roles.

## Known Limitations

- Access tokens stay valid until expiry after logout.
- Registration does not verify email addresses.
- In-memory rate limit counters are not shared between workers.
- Some routers (projects, users and audit) have lower test coverage.
