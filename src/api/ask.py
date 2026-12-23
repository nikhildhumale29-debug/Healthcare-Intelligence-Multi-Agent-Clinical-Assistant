"""Ask a question about a patient's records."""

from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.agents.graph import run_assistant
from src.database.connection import get_db
from src.security.access import require_patient_access

router = APIRouter(prefix="/patients", tags=["assistant"])

NOTICE = "AI-generated from the listed records. Check them. Not medical advice."


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Source(BaseModel):
    number: int
    source_type: str
    source_id: int
    content: str


class AskOut(BaseModel):
    agent: str
    answer: str
    sources: list[Source]
    notice: str = NOTICE


@router.post(
    "/{patient_id}/ask",
    response_model=AskOut,
    dependencies=[Depends(require_patient_access)],
)
def ask(patient_id: int, body: AskIn, db: Annotated[Session, Depends(get_db)]):
    try:
        result = run_assistant(db, patient_id, body.question)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="AI model unavailable")

    sources = [
        Source(
            number=number,
            source_type=chunk.source_type,
            source_id=chunk.source_id,
            content=chunk.content,
        )
        for number, chunk in enumerate(result["sources"], 1)
    ]
    return AskOut(agent=result["agent"], answer=result["answer"], sources=sources)
