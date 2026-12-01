"""Pydantic-модели запросов и ответов REST API."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .security import User

Status = Literal["pending", "published", "hidden", "rejected"]
Promotion = Literal["highlight", "top", "premium"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    login: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=100)


class UserOut(BaseModel):
    user_id: int
    login: str
    role: str
    seller_id: int | None


class LoginResponse(BaseModel):
    token: str
    user: UserOut


class CategoryIn(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None


class CategoryOut(CategoryIn):
    category_id: int


class SellerIn(StrictModel):
    full_name: str = Field(min_length=3, max_length=150)
    phone: str = Field(min_length=10, max_length=20)
    email: str | None = None


class SellerOut(SellerIn):
    seller_id: int
    is_active: bool
    listings_count: int = 0


class ListingIn(StrictModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    price: Decimal = Field(gt=0)
    category_id: int = Field(gt=0)
    # Поле оставлено для совместимости запросов: сервер всегда подставляет
    # профиль продавца из учётной записи, а не из тела запроса.
    seller_id: int | None = Field(default=None, gt=0)
    status: Status | None = None


class ListingUpdate(StrictModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10)
    price: Decimal | None = Field(default=None, gt=0)
    category_id: int | None = Field(default=None, gt=0)
    # Эти поля принимаются, но игнорируются: владелец и статус
    # определяются сервером по учётной записи и результату модерации.
    seller_id: int | None = Field(default=None, gt=0)
    status: Status | None = None


class ListingOut(BaseModel):
    listing_id: int
    title: str
    description: str
    price: Decimal
    status: str
    views_count: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    published_at: datetime | None = None
    category_id: int
    category_name: str
    seller_id: int
    seller_name: str
    seller_phone: str | None = None
    seller_email: str | None = None
    is_promoted: bool = False
    promotion_level: int = 0
    promotion_type: str | None = None
    promotion_name: str | None = None
    promoted_until: datetime | None = None


class ModerateRequest(StrictModel):
    status: Literal["published", "hidden", "rejected", "pending"]
    comment: str | None = Field(default=None, max_length=500)


class PromotionRequest(StrictModel):
    promotion_type: Promotion


class PaymentOut(BaseModel):
    payment_id: int
    listing_id: int
    receipt_number: str
    amount: Decimal
    paid_at: datetime
    purpose: str
    payment_status: str


class ModerationLogOut(BaseModel):
    log_id: int
    listing_id: int
    moderator_id: int | None
    moderator_login: str | None = None
    old_status: str | None
    new_status: str
    comment: str | None
    changed_at: datetime


class ImportRow(StrictModel):
    row: int
    title: str
    description: str
    price: Decimal
    category: str
    seller: str


class ImportError(StrictModel):
    row: int
    field: str
    message: str


class ImportPreviewOut(BaseModel):
    rows: list[dict]
    errors: list[ImportError]
    total_rows: int
    valid_rows: int


class ImportResultOut(BaseModel):
    total_rows: int
    inserted: int
    skipped: int
    errors: list[ImportError]


def user_out(user: User) -> UserOut:
    return UserOut(**user.as_dict())
