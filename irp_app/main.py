from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from irp_app.config import settings
from irp_app.db import engine
from irp_app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Seed database with sample data if empty
    from irp_app.db import SessionLocal
    from irp_app.services.seed import seed_database

    with SessionLocal() as db:
        if seed_database(db):
            print("Database seeded with sample data.")
    yield


app = FastAPI(
    title="Incident Response Playbook API",
    description="Cybersecurity Incident Legal Response Playbook Tool",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
from irp_app.api.health import router as health_router  # noqa: E402
from irp_app.api.jurisdictions import router as jurisdictions_router  # noqa: E402
from irp_app.api.data_types import router as data_types_router  # noqa: E402
from irp_app.api.incidents import router as incidents_router  # noqa: E402
from irp_app.api.plans import router as plans_router  # noqa: E402
from irp_app.api.contracts import router as contracts_router  # noqa: E402
from irp_app.api.documents import router as documents_router  # noqa: E402
from irp_app.api.admin import router as admin_router  # noqa: E402

app.include_router(health_router)
app.include_router(jurisdictions_router)
app.include_router(data_types_router)
app.include_router(incidents_router)
app.include_router(plans_router)
app.include_router(contracts_router)
app.include_router(documents_router)
app.include_router(admin_router)
