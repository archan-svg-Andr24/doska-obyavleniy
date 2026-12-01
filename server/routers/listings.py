"""Публичный каталог, CRUD объявлений и модерация."""
from fastapi import APIRouter, Depends, HTTPException, Query

from ..repository import Repository, get_repository
from ..schemas import (
    ListingIn,
    ListingOut,
    ListingUpdate,
    ModerateRequest,
    Status,
)
from ..security import ADMIN, MODERATOR, OPTIONAL_USER, USER, User

router = APIRouter(prefix="/api/listings", tags=["listings"])


def _hide_contacts(item: dict) -> dict:
    """Гость видит карточку, но не контакты продавца."""
    item = dict(item)
    item["seller_phone"] = None
    item["seller_email"] = None
    return item


@router.get("", response_model=list[ListingOut])
def search(
    category_id: int | None = None,
    price_from: float | None = None,
    price_to: float | None = None,
    query: str | None = None,
    status: Status | None = None,
    seller_id: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User | None = Depends(OPTIONAL_USER),
    repo: Repository = Depends(get_repository),
):
    """Каталог объявлений с разграничением видимости по роли.

    Гость видит только опубликованные объявления и не получает контакты.
    Пользователь в своём кабинете (``seller_id`` равен его профилю) видит
    все свои статусы, а в общем каталоге — только опубликованные чужие.
    Модератор и администратор видят все объявления во всех статусах.
    """
    if user is None:
        status = "published"
        seller_id = None
    elif user.role == "user":
        if seller_id != user.seller_id:
            status = "published"
        # В своём кабинете status не задан — возвращаются все статусы.
    items = repo.search_listings(
        {
            "category_id": category_id,
            "price_from": price_from,
            "price_to": price_to,
            "query": query,
            "status": status,
            "seller_id": seller_id,
            "limit": limit,
            "offset": offset,
        }
    )
    if user is None:
        items = [_hide_contacts(item) for item in items]
    return items


@router.get("/{listing_id}", response_model=ListingOut)
def get(
    listing_id: int,
    user: User | None = Depends(OPTIONAL_USER),
    repo: Repository = Depends(get_repository),
):
    item = repo.get_listing(listing_id)
    if user is None:
        if item["status"] != "published":
            raise HTTPException(404, "Объявление не найдено")
        return _hide_contacts(item)
    if user.role == "user" and item["seller_id"] != user.seller_id and item["status"] != "published":
        raise HTTPException(404, "Объявление не найдено")
    return item


@router.post("", response_model=ListingOut, status_code=201)
def create(data: ListingIn, user: User = Depends(USER), repo: Repository = Depends(get_repository)):
    return repo.create_listing(data.model_dump(), user)


@router.put("/{listing_id}", response_model=ListingOut)
def update(
    listing_id: int,
    data: ListingUpdate,
    user: User = Depends(USER),
    repo: Repository = Depends(get_repository),
):
    return repo.update_listing(listing_id, data.model_dump(exclude_none=True), user)


@router.delete("/{listing_id}", status_code=204)
def delete(listing_id: int, user: User = Depends(ADMIN), repo: Repository = Depends(get_repository)):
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
