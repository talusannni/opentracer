from sqlalchemy.orm import Session

from app.models.span_event import SpanEvent
from app.schemas.event import EventCreate


class EventService:

    @staticmethod
    def create_event(
        db: Session,
        event: EventCreate
    ):

        db_event = SpanEvent(
            span_id=event.span_id,
            event_type=event.event_type,
            timestamp=event.timestamp,
            payload=event.payload
        )

        db.add(db_event)

        db.commit()

        db.refresh(db_event)

        return db_event