from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.post("", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{payload.hcp_name}%")).first()
    if not hcp:
        hcp = models.HCP(name=payload.hcp_name)
        db.add(hcp)
        db.flush()

    interaction = models.Interaction(
        hcp_id=hcp.id,
        interaction_type=payload.interaction_type,
        interaction_date=payload.interaction_date,
        topics_discussed=payload.topics_discussed,
        outcomes=payload.outcomes,
        follow_up_actions=payload.follow_up_actions,
        sentiment=payload.sentiment,
        source_channel=payload.source_channel,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.patch("/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: str, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    for field, value in payload.dict(exclude_unset=True, exclude={"changed_by"}).items():
        old_value = getattr(interaction, field)
        setattr(interaction, field, value)
        db.add(models.AuditLog(
            interaction_id=interaction.id,
            field_changed=field,
            old_value=str(old_value),
            new_value=str(value),
            changed_by=payload.changed_by,
        ))

    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("")
def list_interactions(db: Session = Depends(get_db)):
    rows = db.query(models.Interaction).filter(models.Interaction.is_deleted == False).all()  # noqa: E712
    return [
        {
            "id": r.id,
            "hcp": r.hcp.name if r.hcp else None,
            "interaction_type": r.interaction_type,
            "interaction_date": r.interaction_date,
            "sentiment": r.sentiment,
        }
        for r in rows
    ]
