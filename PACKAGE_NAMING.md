# Package Naming Convention

This project is part of a portfolio where multiple projects may be installed
in the same Python environment. To prevent module collisions, use
project-specific package names instead of generic `app/` and `frontend/`.

## Required package names for this project

| Generic name | Use instead |
|---|---|
| `app/` | `irp_app/` |
| `frontend/` | `irp_frontend/` |

## Examples

- Backend entry point: `uvicorn irp_app.main:app`
- Frontend entry point: `streamlit run irp_frontend/app.py`
- Imports: `from irp_app.config import settings`
- pyproject.toml package discovery: `include = ["irp_app*", "irp_frontend*"]`

## Why

When multiple projects use `app/` as their package name and are installed
via `pip install -e .`, Python cannot distinguish between them. One project's
`app.config` shadows another's, causing silent import errors at runtime.
