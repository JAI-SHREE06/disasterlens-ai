from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Cluster
from app.services.echo_collapse import count_independent_sources
from app.services.share_cards import generate_share_card_png

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("/{cluster_id}")
def get_share_card(
    cluster_id: int,
    lang: str = Query(default="en", pattern="^(en|ta|hi)$"),
    db: Session = Depends(get_db),
):
    cluster = (
        db.query(Cluster)
        .options(selectinload(Cluster.reports))
        .filter(Cluster.id == cluster_id)
        .first()
    )
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")

    total, independent, _echo = count_independent_sources(cluster)
    png_bytes = generate_share_card_png(cluster, total, independent, lang=lang)
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="disasterlens_cluster_{cluster_id}_{lang}.png"'},
    )
