"""Платное продвижение и история платежей."""
from fastapi import APIRouter, Depends

from ..repository import Repository, get_repository
from ..schemas import PaymentOut, PromotionRequest
from ..security import ANY_USER, USER, User

router = APIRouter(prefix="/api", tags=["promotion"])


@router.post("/listings/{listing_id}/promotion", response_model=PaymentOut, status_code=201)
def buy_promotion(
    listing_id: int,
    data: PromotionRequest,
    user: User = Depends(USER),
    repo: Repository = Depends(get_repository),
):
    payment_id = repo.buy_promotion(listing_id, data.promotion_type, user)
    for payment in repo.list_payments(listing_id):
        if payment["payment_id"] == payment_id:
            return payment
    return repo.get_receipt(payment_id)


@router.get("/payments", response_model=list[PaymentOut])
def payments(
    listing_id: int | None = None,
    user: User = Depends(ANY_USER),
    repo: Repository = Depends(get_repository),
):
    # Пользователь видит только свои платежи, сотрудники — все.
    seller_id = user.seller_id if user.role == "user" else None
    return repo.list_payments(listing_id, seller_id)
