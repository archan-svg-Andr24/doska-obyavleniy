"""Слой доступа к данным: весь SQL приложения собран в одном модуле.

Репозиторий отделяет REST-маршруты от PostgreSQL и позволяет подменить
реализацию в тестах (см. tests/fake_repository.py).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Iterable

import psycopg
from psycopg import sql
from psycopg.errors import ForeignKeyViolation, UniqueViolation
from psycopg.rows import dict_row

from .config import Settings
from .security import User


class RepositoryError(Exception):
    """Ошибка уровня данных с понятным для клиента текстом."""

    status_code = 400


class NotFoundError(RepositoryError):
    status_code = 404


class ConflictError(RepositoryError):
    status_code = 409


class Repository:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _connect(self):
        return psycopg.connect(self.settings.dsn, row_factory=dict_row)

    # ------------------------------------------------------------------ auth
    def login(self, login: str, password: str) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, login, role, seller_id FROM ads.fn_check_login(%s, %s)",
                (login, password),
            ).fetchone()
        if row is None:
            return None
        return User(**row)

    # ------------------------------------------------------------ categories
    def list_categories(self) -> list[dict]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM ads.category ORDER BY category_id").fetchall()

    def create_category(self, data: dict) -> dict:
        with self._connect() as conn:
            try:
                row = conn.execute(
                    "INSERT INTO ads.category (name, description) VALUES (%s, %s) RETURNING *",
                    (data["name"], data.get("description")),
                ).fetchone()
            except UniqueViolation as exc:
                raise ConflictError("Категория с таким названием уже существует") from exc
        return row

    def update_category(self, category_id: int, data: dict) -> dict:
        with self._connect() as conn:
            try:
                row = conn.execute(
                    "UPDATE ads.category SET name=%s, description=%s WHERE category_id=%s RETURNING *",
                    (data["name"], data.get("description"), category_id),
                ).fetchone()
            except UniqueViolation as exc:
                raise ConflictError("Категория с таким названием уже существует") from exc
        if row is None:
            raise NotFoundError("Категория не найдена")
        return row

    def delete_category(self, category_id: int) -> None:
        with self._connect() as conn:
            try:
                cursor = conn.execute("DELETE FROM ads.category WHERE category_id=%s", (category_id,))
            except ForeignKeyViolation as exc:
                raise ConflictError("Нельзя удалить категорию: на неё есть объявления") from exc
        if cursor.rowcount == 0:
            raise NotFoundError("Категория не найдена")

    # --------------------------------------------------------------- sellers
    def list_sellers(self) -> list[dict]:
        """Справочник продавцов с количеством всех их объявлений.

        Правило подсчёта: учитываются объявления во всех статусах
        (pending, published, hidden, rejected), поскольку столбец
        «Объявлений» показывает общий вклад продавца в площадку.
        """
        with self._connect() as conn:
            return conn.execute(
                """SELECT s.seller_id, s.full_name, s.phone, s.email, s.is_active,
                          count(l.listing_id)::integer AS listings_count
                   FROM ads.seller s
                   LEFT JOIN ads.listing l ON l.seller_id = s.seller_id
                   GROUP BY s.seller_id, s.full_name, s.phone, s.email, s.is_active
                   ORDER BY s.seller_id"""
            ).fetchall()

    def create_seller(self, data: dict) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO ads.seller (full_name, phone, email) VALUES (%s, %s, %s) RETURNING *",
                (data["full_name"], data["phone"], data.get("email")),
            ).fetchone()
        return row

    def update_seller(self, seller_id: int, data: dict) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "UPDATE ads.seller SET full_name=%s, phone=%s, email=%s WHERE seller_id=%s RETURNING *",
                (data["full_name"], data["phone"], data.get("email"), seller_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("Продавец не найден")
        return row

    def delete_seller(self, seller_id: int) -> None:
        with self._connect() as conn:
            try:
                cursor = conn.execute("DELETE FROM ads.seller WHERE seller_id=%s", (seller_id,))
            except ForeignKeyViolation as exc:
                raise ConflictError("Нельзя удалить продавца: на него есть объявления") from exc
        if cursor.rowcount == 0:
            raise NotFoundError("Продавец не найден")

    # -------------------------------------------------------------- listings
    def search_listings(self, filters: dict[str, Any]) -> list[dict]:
        with self._connect() as conn:
            return conn.execute(
                """SELECT * FROM ads.fn_search_listings(
                       %s::integer, %s::numeric, %s::numeric, %s::text,
                       %s::ads.listing_status, %s::integer, %s::integer, %s::integer)""",
                (
                    filters.get("category_id"),
                    filters.get("price_from"),
                    filters.get("price_to"),
                    filters.get("query"),
                    filters.get("status"),
                    filters.get("limit", 50),
                    filters.get("offset", 0),
                    filters.get("seller_id"),
                ),
            ).fetchall()

    def get_listing(self, listing_id: int) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM ads.v_listing_full WHERE listing_id=%s", (listing_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError("Объявление не найдено")
        return row

    def create_listing(self, data: dict, user: User) -> dict:
        """Создаёт объявление от имени текущего пользователя.

        Профиль продавца всегда берётся из учётной записи, поэтому подставить
        чужой seller_id через тело запроса нельзя. Новое объявление любого
        пользователя получает статус «на модерации».
        """
        if user.seller_id is None:
            raise ConflictError("Учётная запись не привязана к профилю продавца")
        with self._connect() as conn:
            listing_id = conn.execute(
                """INSERT INTO ads.listing
                       (title, description, price, category_id, seller_id, status)
                   VALUES (%s, %s, %s, %s, %s, 'pending') RETURNING listing_id""",
                (
                    data["title"],
                    data["description"],
                    data["price"],
                    data["category_id"],
                    user.seller_id,
                ),
            ).fetchone()["listing_id"]
        return self.get_listing(listing_id)

    def update_listing(self, listing_id: int, data: dict, user: User) -> dict:
        """Изменяет только своё объявление и возвращает его на модерацию.

        Если опубликованное объявление отредактировано, статус автоматически
        сбрасывается на pending: изменённый текст должен проверить модератор.
        Поля seller_id и status из запроса игнорируются.
        """
        if user.seller_id is None:
            raise ConflictError("Учётная запись не привязана к профилю продавца")
        allowed = ("title", "description", "price", "category_id")
        fields = [field for field in allowed if field in data]
        with self._connect() as conn:
            with conn.transaction():
                owner = conn.execute(
                    "SELECT seller_id, status::text AS status FROM ads.listing WHERE listing_id=%s FOR UPDATE",
                    (listing_id,),
                ).fetchone()
                if owner is None:
                    raise NotFoundError("Объявление не найдено")
                if owner["seller_id"] != user.seller_id:
                    raise ConflictError("Можно изменять только свои объявления")
                if fields:
                    if owner["status"] == "published":
                        fields.append("status")
                        data = {**data, "status": "pending"}
                        conn.execute(
                            "SELECT set_config('app.current_user_id', %s, true)", (str(user.user_id),)
                        )
                        conn.execute(
                            "SELECT set_config('app.moderation_comment', %s, true)",
                            ("Повторная модерация после изменения объявления",),
                        )
                    sets = [sql.SQL("{} = %s").format(sql.Identifier(field)) for field in fields]
                    values = [data[field] for field in fields]
                    query = sql.SQL("UPDATE ads.listing SET {} WHERE listing_id=%s").format(
                        sql.SQL(", ").join(sets)
                    )
                    conn.execute(query, (*values, listing_id))
        return self.get_listing(listing_id)

    def delete_listing(self, listing_id: int) -> None:
        with self._connect() as conn:
            try:
                cursor = conn.execute("DELETE FROM ads.listing WHERE listing_id=%s", (listing_id,))
            except ForeignKeyViolation as exc:
                raise ConflictError("Нельзя удалить объявление: есть связанные платежи") from exc
        if cursor.rowcount == 0:
            raise NotFoundError("Объявление не найдено")

    def moderate(self, listing_id: int, status: str, comment: str | None, user: User) -> dict:
        with self._connect() as conn:
            with conn.transaction():
                conn.execute("SELECT set_config('app.current_user_id', %s, true)", (str(user.user_id),))
                conn.execute("SELECT set_config('app.moderation_comment', %s, true)", (comment or "",))
                cursor = conn.execute(
                    "UPDATE ads.listing SET status=%s WHERE listing_id=%s", (status, listing_id)
                )
                if cursor.rowcount == 0:
                    raise NotFoundError("Объявление не найдено")
        return self.get_listing(listing_id)

    def increment_views(self, listing_id: int) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT ads.fn_increment_views(%s) AS views", (listing_id,)).fetchone()
        if row is None:
            raise NotFoundError("Объявление не найдено")
        return int(row["views"])

    # ---------------------------------------------------------- moderation
    def moderation_log(self, listing_id: int | None) -> list[dict]:
        where = "" if listing_id is None else "WHERE m.listing_id=%s"
        params: tuple = () if listing_id is None else (listing_id,)
        with self._connect() as conn:
            return conn.execute(
                "SELECT m.*, u.login AS moderator_login "
                "FROM ads.moderation_log m "
                "LEFT JOIN ads.app_user u ON u.user_id = m.moderator_id "
                f"{where} ORDER BY m.changed_at DESC, m.log_id DESC LIMIT 100",
                params,
            ).fetchall()

    # ------------------------------------------------------------ promotion
    def buy_promotion(self, listing_id: int, promotion_type: str, user: User) -> int:
        with self._connect() as conn:
            with conn.transaction():
                if user.seller_id is None:
                    raise ConflictError("Продвигать объявления может только зарегистрированный пользователь")
                owner = conn.execute(
                    "SELECT seller_id FROM ads.listing WHERE listing_id=%s", (listing_id,)
                ).fetchone()
                if owner is None:
                    raise NotFoundError("Объявление не найдено")
                if owner["seller_id"] != user.seller_id:
                    raise ConflictError("Можно продвигать только свои объявления")
                try:
                    payment_id = conn.execute(
                        "SELECT ads.fn_buy_promotion(%s, %s::ads.promotion_type) AS payment_id",
                        (listing_id, promotion_type),
                    ).fetchone()["payment_id"]
                except RepositoryError:
                    raise
                except Exception as exc:
                    if "не найдено" in str(exc):
                        raise NotFoundError(str(exc)) from exc
                    raise RepositoryError("Не удалось купить продвижение") from exc
        return int(payment_id)

    def list_payments(self, listing_id: int | None, seller_id: int | None = None) -> list[dict]:
        conditions: list[str] = []
        params: list[object] = []
        if listing_id is not None:
            conditions.append("listing_id=%s")
            params.append(listing_id)
        if seller_id is not None:
            conditions.append("seller_id=%s")
            params.append(seller_id)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        with self._connect() as conn:
            return conn.execute(
                f"SELECT * FROM ads.v_payment_receipt {where} ORDER BY paid_at DESC", tuple(params)
            ).fetchall()

    def get_receipt(self, payment_id: int) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM ads.v_payment_receipt WHERE payment_id=%s", (payment_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError("Платёж не найден")
        return row

    # -------------------------------------------------------------- reports
    def listing_card(self, listing_id: int) -> dict:
        return self.get_listing(listing_id)

    def price_list(self, category_id: int) -> tuple[str, list[dict]]:
        with self._connect() as conn:
            category = conn.execute(
                "SELECT name FROM ads.category WHERE category_id=%s", (category_id,)
            ).fetchone()
            if category is None:
                raise NotFoundError("Категория не найдена")
            rows = conn.execute(
                """SELECT l.listing_id, l.title, l.description, l.price,
                          s.full_name AS seller_name, l.status::text AS status
                   FROM ads.listing l JOIN ads.seller s ON s.seller_id=l.seller_id
                   WHERE l.category_id=%s AND l.status='published'
                   ORDER BY l.title""",
                (category_id,),
            ).fetchall()
        return category["name"], rows

    def category_names(self) -> set[str]:
        return {row["name"] for row in self.list_categories()}

    def seller_names(self) -> set[str]:
        return {row["full_name"] for row in self.list_sellers()}

    # --------------------------------------------------------------- import
    def import_rows(self, rows: Iterable[dict], user: User) -> dict:
        """Вставляет строки по одной, сохраняя ошибки без отката всей загрузки."""
        rows = list(rows)
        errors: list[dict] = []
        inserted = 0
        with self._connect() as conn, conn.transaction():
            for row in rows:
                try:
                    with conn.transaction():  # SAVEPOINT на строку
                        category_id = self._resolve_category(conn, str(row["category"]))
                        seller_id = self._resolve_seller(conn, str(row["seller"]))
                        conn.execute(
                            """INSERT INTO ads.listing
                                   (title, description, price, category_id, seller_id, status)
                               VALUES (%s, %s, %s, %s, %s, 'pending')""",
                            (
                                row["title"],
                                row["description"],
                                Decimal(str(row["price"])),
                                category_id,
                                seller_id,
                            ),
                        )
                    inserted += 1
                except Exception as exc:
                    errors.append(
                        {"row": int(row["row"]), "field": "database", "message": str(exc)[:300]}
                    )
        return {
            "total_rows": len(rows),
            "inserted": inserted,
            "skipped": len(rows) - inserted,
            "errors": errors,
        }

    @staticmethod
    def _resolve_category(conn, name: str) -> int:
        row = conn.execute("SELECT category_id FROM ads.category WHERE name=%s", (name,)).fetchone()
        if row is None:
            raise ValueError(f"Категория «{name}» отсутствует в справочнике")
        return int(row["category_id"])

    @staticmethod
    def _resolve_seller(conn, name: str) -> int:
        row = conn.execute("SELECT seller_id FROM ads.seller WHERE full_name=%s", (name,)).fetchone()
        if row is None:
            raise ValueError(f"Продавец «{name}» отсутствует в справочнике")
        return int(row["seller_id"])


_repository: Repository | None = None


def get_repository() -> Repository:
    """Зависимость FastAPI; в тестах переопределяется на фейковый репозиторий."""
    global _repository
    if _repository is None:
        from .config import get_settings

        _repository = Repository(get_settings())
    return _repository
