"""Репозиторий в памяти для тестирования REST API без PostgreSQL."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from decimal import Decimal

from server.analytics import count_seller_listings
from server.repository import ConflictError, NotFoundError, RepositoryError
from server.security import User


class FakeRepository:
    def __init__(self):
        self.categories = [
            {"category_id": 1, "name": "Электроника", "description": "Гаджеты"},
            {"category_id": 2, "name": "Недвижимость", "description": "Жильё"},
        ]
        self.sellers = [
            {"seller_id": 1, "full_name": "Смирнов А.В.", "phone": "+79161234567",
             "email": "smirnov@example.com", "is_active": True},
            {"seller_id": 2, "full_name": "ООО «ДомСтрой»", "phone": "+74957778899",
             "email": "info@domstroy.example", "is_active": True},
            {"seller_id": 3, "full_name": "Козлова Е.П.", "phone": "+79165554433",
             "email": "kozlova@example.com", "is_active": True},
        ]
        self.listings: dict[int, dict] = {}
        self.logs: list[dict] = []
        self.payments: list[dict] = []
        self._next = 101
        self.users = {
            "admin": User(1, "admin", "admin"),
            "moderator": User(2, "moderator", "moderator"),
            "user_smirnov": User(3, "user_smirnov", "user", 1),
            "user_kozlova": User(5, "user_kozlova", "user", 3),
        }

    def login(self, login, password):
        if password == "correct":
            return self.users.get(login)
        return None

    # справочники
    def list_categories(self):
        return deepcopy(self.categories)

    def create_category(self, data):
        row = {"category_id": len(self.categories) + 1, **data}
        self.categories.append(row)
        return deepcopy(row)

    def update_category(self, category_id, data):
        for row in self.categories:
            if row["category_id"] == category_id:
                row.update(data)
                return deepcopy(row)
        raise NotFoundError("Категория не найдена")

    def delete_category(self, category_id):
        self.categories = [row for row in self.categories if row["category_id"] != category_id]

    def list_sellers(self):
        rows = deepcopy(self.sellers)
        for row in rows:
            row["listings_count"] = count_seller_listings(self.listings.values(), row["seller_id"])
        return rows

    def create_seller(self, data):
        row = {"seller_id": len(self.sellers) + 1, "is_active": True, **data}
        self.sellers.append(row)
        return deepcopy(row)

    def update_seller(self, seller_id, data):
        for row in self.sellers:
            if row["seller_id"] == seller_id:
                row.update(data)
                return deepcopy(row)
        raise NotFoundError("Продавец не найден")

    def delete_seller(self, seller_id):
        self.sellers = [row for row in self.sellers if row["seller_id"] != seller_id]

    # объявления
    def _full(self, row):
        category = next(c for c in self.categories if c["category_id"] == row["category_id"])
        seller = next(s for s in self.sellers if s["seller_id"] == row["seller_id"])
        promotion = row.get("promotion_type")
        level = {"premium": 3, "top": 2, "highlight": 1}.get(promotion, 0) if row.get("is_promoted") else 0
        return {
            **row,
            "category_name": category["name"],
            "seller_name": seller["full_name"],
            "seller_phone": seller["phone"],
            "seller_email": seller["email"],
            "is_promoted": level > 0,
            "promotion_level": level,
            "promotion_type": promotion,
            "promotion_name": row.get("promotion_name"),
            "promoted_until": row.get("promoted_until"),
        }

    def search_listings(self, filters):
        rows = list(self.listings.values())
        if filters.get("category_id"):
            rows = [r for r in rows if r["category_id"] == filters["category_id"]]
        if filters.get("query"):
            query = filters["query"].lower()
            rows = [r for r in rows if query in r["title"].lower()]
        if filters.get("status"):
            rows = [r for r in rows if r["status"] == filters["status"]]
        if filters.get("seller_id"):
            rows = [r for r in rows if r["seller_id"] == filters["seller_id"]]
        rows.sort(key=lambda r: (
            {"premium": 2, "top": 1}.get(r.get("promotion_type"), 0) if r.get("is_promoted") else 0,
            r["listing_id"],
        ), reverse=True)
        return [self._full(r) for r in rows]

    def get_listing(self, listing_id):
        row = self.listings.get(listing_id)
        if row is None:
            raise NotFoundError("Объявление не найдено")
        return self._full(row)

    def create_listing(self, data, user):
        if user.seller_id is None:
            raise ConflictError("Учётная запись не привязана к профилю продавца")
        listing_id = self._next
        self._next += 1
        row = {
            "listing_id": listing_id,
            "title": data["title"],
            "description": data["description"],
            "price": Decimal(str(data["price"])),
            "category_id": data["category_id"],
            "seller_id": user.seller_id,
            "status": "pending",
            "views_count": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "published_at": None,
        }
        self.listings[listing_id] = row
        return self._full(row)

    def update_listing(self, listing_id, data, user):
        row = self.listings.get(listing_id)
        if row is None:
            raise NotFoundError("Объявление не найдено")
        if user.seller_id is None or row["seller_id"] != user.seller_id:
            raise ConflictError("Можно изменять только свои объявления")
        allowed = {key: value for key, value in data.items()
                   if key in ("title", "description", "price", "category_id")}
        row.update(allowed)
        row["updated_at"] = datetime.now()
        if row["status"] == "published":
            row["status"] = "pending"
            self.logs.append({
                "log_id": len(self.logs) + 1, "listing_id": listing_id,
                "moderator_id": user.user_id, "old_status": "published", "new_status": "pending",
                "comment": "Повторная модерация после изменения объявления",
                "changed_at": datetime.now(),
            })
        return self._full(row)

    def delete_listing(self, listing_id):
        self.listings.pop(listing_id, None)

    def moderate(self, listing_id, status, comment, user):
        row = self.listings.get(listing_id)
        if row is None:
            raise NotFoundError("Объявление не найдено")
        old = row["status"]
        row["status"] = status
        self.logs.append({
            "log_id": len(self.logs) + 1, "listing_id": listing_id,
            "moderator_id": user.user_id, "old_status": old, "new_status": status,
            "comment": comment, "changed_at": datetime.now(),
        })
        return self._full(row)

    def increment_views(self, listing_id):
        row = self.listings.get(listing_id)
        if row is None:
            raise NotFoundError("Объявление не найдено")
        row["views_count"] += 1
        return row["views_count"]

    def moderation_log(self, listing_id):
        rows = self.logs
        if listing_id is not None:
            rows = [r for r in rows if r["listing_id"] == listing_id]
        return rows

    # продвижение
    def buy_promotion(self, listing_id, promotion_type, user):
        if listing_id not in self.listings:
            raise NotFoundError("Объявление не найдено")
        if user.seller_id is None or self.listings[listing_id]["seller_id"] != user.seller_id:
            raise ConflictError("Можно продвигать только свои объявления")
        self.listings[listing_id]["is_promoted"] = True
        self.listings[listing_id]["promotion_type"] = promotion_type
        payment_id = len(self.payments) + 1
        self.payments.append({
            "payment_id": payment_id, "listing_id": listing_id,
            "receipt_number": f"КВ-TEST-{payment_id:04d}",
            "amount": Decimal("149.00"), "paid_at": datetime.now(),
            "purpose": "Продвижение", "payment_status": "paid",
            "listing_title": self.listings[listing_id]["title"],
            "seller_id": self.listings[listing_id]["seller_id"],
            "seller_name": "Смирнов А.В.", "seller_phone": "+79161234567",
        })
        return payment_id

    def list_payments(self, listing_id=None, seller_id=None):
        rows = self.payments
        if listing_id is not None:
            rows = [r for r in rows if r["listing_id"] == listing_id]
        if seller_id is not None:
            rows = [r for r in rows if r.get("seller_id") == seller_id]
        return rows

    def get_receipt(self, payment_id):
        for row in self.payments:
            if row["payment_id"] == payment_id:
                return row
        raise NotFoundError("Платёж не найден")

    # отчёты
    def listing_card(self, listing_id):
        return self.get_listing(listing_id)

    def price_list(self, category_id):
        category = next((c for c in self.categories if c["category_id"] == category_id), None)
        if category is None:
            raise NotFoundError("Категория не найдена")
        rows = [
            {**self._full(row)}
            for row in self.listings.values() if row["category_id"] == category_id
        ]
        return category["name"], rows

    def category_names(self):
        return {row["name"] for row in self.categories}

    def seller_names(self):
        return {row["full_name"] for row in self.sellers}

    def import_rows(self, rows, user):
        for row in rows:
            listing_id = self._next
            self._next += 1
            self.listings[listing_id] = {
                "listing_id": listing_id, "title": row["title"],
                "description": row["description"], "price": Decimal(str(row["price"])),
                "category_id": 1, "seller_id": 1, "status": "pending", "views_count": 0,
                "created_at": datetime.now(), "updated_at": datetime.now(),
                "published_at": None, "is_promoted": False, "promotion_type": None,
            }
        return {"total_rows": len(rows), "inserted": len(rows), "skipped": 0, "errors": []}
