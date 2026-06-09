from app.api.v1.events import router as events_router

api_router.include_router(
    events_router,
    prefix="/events",
    tags=["events"]
)