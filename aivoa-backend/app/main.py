from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import complaints, ingest, chat, dashboard

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AIVOA Customer Complaint Management System", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(complaints.router)
app.include_router(ingest.router)
app.include_router(chat.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    return {"status": "ok"}
