from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
from models import Insight
from schemas import InsightOut

router = APIRouter()


@router.get("/insights", response_model=list[InsightOut])
def list_insights(
    type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Insight)
    if type:
        q = q.filter(Insight.insight_type == type)
    return [InsightOut.model_validate(i) for i in q.order_by(Insight.created_at.desc()).all()]


@router.get("/insights/{insight_id}", response_model=InsightOut)
def get_insight(insight_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    insight = db.get(Insight, insight_id)
    if not insight:
        raise HTTPException(status_code=404, detail="Insight not found")
    return InsightOut.model_validate(insight)


@router.post("/insights/regenerate")
def regenerate_insights(background_tasks: BackgroundTasks):
    def _regen():
        import sys, os
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from processing.insight_generator import run
        run()

    background_tasks.add_task(_regen)
    return {"status": "Insight regeneration started in background"}
