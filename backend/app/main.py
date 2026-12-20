from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, db_backend_name, engine, get_db
from app.models import Source
from app.routers import cards, clusters, dashboard, reports, volunteer
from app.schemas import HealthOut, SourceOut, SourceScoreUpdate
from app.seed import load_seed_data
from app.services.disaster_dna import active_embedding_backend


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        load_seed_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Explainable, evidence-based disaster information verification platform "
        "(DIS01). Every data source is marked Live or Demo data. Never outputs bare fake/real labels."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reports.router)
app.include_router(clusters.router)
app.include_router(dashboard.router)
app.include_router(volunteer.router)
app.include_router(cards.router)


@app.get("/health", response_model=HealthOut, tags=["meta"])
def health():
    return HealthOut(
        status="ok",
        app=settings.app_name,
        version="1.0.0",
        database_backend=db_backend_name(),
        embedding_backend=active_embedding_backend(),
    )


@app.get("/sources", response_model=list[SourceOut], tags=["meta"])
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).order_by(Source.reliability_score.desc()).all()


@app.patch("/sources/{source_id}", response_model=SourceOut, tags=["meta"])
def update_source_score(source_id: int, payload: SourceScoreUpdate, db: Session = Depends(get_db)):
    src = db.query(Source).filter(Source.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")
    src.reliability_score = payload.reliability_score
    db.commit()
    db.refresh(src)
    return src
