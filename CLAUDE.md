# CLAUDE.md — Incident Response Playbook

## Project Summary
Cybersecurity Incident Legal Response Playbook Tool (Project #23). Input incident parameters (data types, jurisdictions, individuals affected, contracts) and generate a step-by-step legal response plan with notification obligations, deadlines, regulatory requirements, and communication templates.

## Quick Reference
- **Package prefix:** `irp_` (see PACKAGE_NAMING.md)
- **Backend entry:** `uvicorn irp_app.main:app`
- **Frontend entry:** `streamlit run irp_frontend/app.py`
- **Standards:** See PORTFOLIO_STANDARDS.md for deployment, README, and architecture patterns

## Architecture
- **API-first:** FastAPI backend handles all logic; Streamlit is a thin HTTP client
- **Database:** SQLAlchemy 2.0 (mapped_column, DeclarativeBase) with SQLite; designed for PostgreSQL migration
- **Validation:** Pydantic v2 for all request/response models
- **Rule engine:** Cross-references incident parameters against jurisdiction notification requirements

## Package Structure
```
irp_app/              # FastAPI backend
  main.py             # App entry point
  models/             # SQLAlchemy models
  schemas/            # Pydantic schemas
  api/                # Route handlers
  rules/              # Rule engine logic
  services/           # Business logic
  db.py               # Database session management
irp_frontend/         # Streamlit frontend
  app.py              # Frontend entry point
  pages/              # Multi-page Streamlit app
data/
  sample/             # Synthetic sample data (committed)
  real/               # Real data (gitignored)
tests/                # pytest tests
```

## Coding Conventions
- Type hints on all function signatures
- Pydantic v2 for request/response validation
- SQLAlchemy 2.0 style (mapped_column, DeclarativeBase)
- FastAPI dependency injection for DB sessions
- Keep modules small and focused
- Minimum complexity for the current task — don't over-engineer

## Security Requirements
- All sample data must be synthetic — never real company data, incident details, or client information
- Sanitize all user inputs; use parameterized queries via SQLAlchemy (never raw SQL string interpolation)
- No secrets in code or committed files; use environment variables for any sensitive config
- CORS configuration must be explicit (not wildcard in production)
- Input validation on all API endpoints via Pydantic

## Dependencies
- **Core** (`[project.dependencies]`): fastapi, uvicorn, sqlalchemy, pydantic, streamlit, requests, python-docx/docxtpl
- **Dev** (`[project.optional-dependencies]`): pytest, pytest-asyncio, httpx, ruff
- Rule of thumb: if Docker would crash without it, it's a core dependency

## Deployment
Three-tier access: hosted URL (Railway) > `./start.sh` > `docker compose up`
Required files: start.sh, start.bat, Dockerfile, docker-compose.yml, railway.json, Dockerfile.railway, railway_start.sh

## Testing
- `pytest` for all tests
- Test the rule engine thoroughly — incorrect notification advice is a liability risk
- Include tests with sample incident scenarios to validate generated plans

## License
MIT — Copyright (c) 2026 Noam Raz and Pleasant Secret Labs
