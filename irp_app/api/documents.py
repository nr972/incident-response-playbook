from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from irp_app.db import get_db
from irp_app.schemas.document import DocumentRequest, TemplateInfo
from irp_app.services.doc_generator import generate_document, get_available_templates

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("/templates", response_model=list[TemplateInfo])
def list_templates():
    return get_available_templates()


@router.post("/generate")
def generate(req: DocumentRequest, db: Session = Depends(get_db)):
    try:
        buffer = generate_document(
            db,
            incident_id=req.incident_id,
            template_type=req.template_type,
            overrides=req.overrides,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    filename = f"{req.template_type}_incident_{req.incident_id}.docx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
