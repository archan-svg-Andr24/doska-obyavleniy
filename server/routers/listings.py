"""CRUD объявлений, поиск и модерация."""
from fastapi import APIRouter, Depends, HTTPException, Query

from ..repository import Repository, get_repository
from ..schemas import (
    ListingIn,
    ListingOut,
    ListingUpdate,
    ModerateRequest,
    Status,
)
from ..security import MODERATOR, SELLER, User

router = APIRouter(prefix="/api/listings", tags=["listings"])


@router.get("", response_model=list[ListingOut])
def search(
    category_id: int | None = None,
    price_from: float | None = None,
    price_to: float | None = None,
    query: str | None = None,
    status: Status | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    repo: Repository = Depends(get_repository),
):
    return repo.search_listings(
        {
            "category_id": category_id,
            "price_from": price_from,
            "price_to": price_to,
            "query": query,
            "status": status,
            "limit": limit,
            "offset": offset,
        }
    )


@router.get("/{listing_id}", response_model=ListingOut)
def get(listing_id: int, repo: Repository = Depends(get_repository)):
    return repo.get_listing(listing_id)


@router.post("", response_model=ListingOut, status_code=201)
def create(data: ListingIn, user: User = Depends(SELLER), repo: Repository = Depends(get_repository)):
    return repo.create_listing(data.model_dump(), user)


@router.put("/{listing_id}", response_model=ListingOut)
def update(
    listing_id: int,
    data: ListingUpdate,
    user: User = Depends(SELLER),
    repo: Repository = Depends(get_repository),
):
    return repo.update_listing(listing_id, data.model_dump(exclude_none=True), user)


@router.delete("/{listing_id}", status_code=204)
def delete(listing_id: int, user: User = Depends(SELLER), repo: Repository = Depends(get_repository)):
    if user.role != "admin":
        raise HTTPException(403, "Удалять объявления может только администратор")
    repo.delete_listing(listing_id)


@router.post("/{listing_id}/moderate", response_model=ListingOut)
def moderate(
    listing_id: int,
    data: ModerateRequest,
    user: User = Depends(MODERATOR),
    repo: Repository = Depends(get_repository),
):
    return repo.moderate(listing_id, data.status, data.comment, user)


@router.post("/{listing_id}/view")
def view(listing_id: int, repo: Repository = Depends(get_repository)):
    return {"views": repo.increment_views(listing_id)}
