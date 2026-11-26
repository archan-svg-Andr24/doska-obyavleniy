"""Журнал модерации."""
from fastapi import APIRouter, Depends, Query

from ..repository import Repository, get_repository
from ..schemas import ModerationLogOut
from ..security import MODERATOR

router = APIRouter(prefix="/api/moderation-log", tags=["moderation"], dependencies=[Depends(MODERATOR)])


@router.get("", response_model=list[ModerationLogOut])
def log(listing_id: int | None = Query(default=None), repo: Repository = Depends(get_repository)):
    return repo.moderation_log(listing_id)
