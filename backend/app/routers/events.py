from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import SalesEvent
from app.routers.auth import require_manager
from app.schemas import SalesEventCreate, SalesEventResponse

router = APIRouter(prefix="/events", tags=["Events"], dependencies=[Depends(require_manager)])


def save_event(event: SalesEvent, data: SalesEventCreate, database: Session):
    for key, value in data.model_dump().items():
        setattr(event, key, value)
    try:
        database.commit()
        database.refresh(event)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=404, detail="The selected product or warehouse was not found") from error
    return event


@router.post("", response_model=SalesEventResponse, status_code=status.HTTP_201_CREATED)
def create_event(event_data: SalesEventCreate, database: Session = Depends(get_database)):
    if event_data.end_date < event_data.start_date:
        raise HTTPException(status_code=422, detail="End date must be on or after start date")
    event = SalesEvent(**event_data.model_dump())
    database.add(event)
    try:
        database.commit()
        database.refresh(event)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=404, detail="The selected product or warehouse was not found") from error
    return event


@router.get("", response_model=list[SalesEventResponse])
def list_events(database: Session = Depends(get_database)):
    return database.scalars(select(SalesEvent).order_by(SalesEvent.start_date, SalesEvent.name)).all()


@router.put("/{event_id}", response_model=SalesEventResponse)
def update_event(event_id: int, event_data: SalesEventCreate, database: Session = Depends(get_database)):
    if event_data.end_date < event_data.start_date:
        raise HTTPException(status_code=422, detail="End date must be on or after start date")
    event = database.get(SalesEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return save_event(event, event_data, database)


@router.delete("/{event_id}")
def delete_event(event_id: int, database: Session = Depends(get_database)):
    event = database.get(SalesEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    database.delete(event)
    database.commit()
    return {"message": "Event deleted"}
