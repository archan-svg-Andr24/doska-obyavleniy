"""Интеграционные тесты REST API с репозиторием в памяти."""
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import Workbook

from server.main import app
from server.repository import get_repository
from server.security import create_token
from tests.fake_repository import FakeRepository

repo = FakeRepository()
app.dependency_overrides[get_repository] = lambda: repo
client = TestClient(app)


def headers(login: str = "admin") -> dict[str, str]:
    return {"Authorization": f"Bearer {create_token(repo.users[login])}"}


def xlsx_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Название", "Описание", "Цена", "Категория", "Продавец"])
    sheet.append(["Новый товар", "Достаточно длинное описание товара", 999, "Электроника", "Смирнов А.В."])
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login():
    assert client.post("/api/login", json={"login": "admin", "password": "wrong"}).status_code == 401
    response = client.post("/api/login", json={"login": "admin", "password": "correct"})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"
    assert response.json()["token"]


def test_listings_crud_and_moderation():
    payload = {
        "title": "Тестовое объявление",
        "description": "Описание не короче десяти символов",
        "price": 1234.56,
        "category_id": 1,
        "seller_id": 1,
    }
    response = client.post("/api/listings", json=payload, headers=headers("user_smirnov"))
    assert response.status_code == 201, response.text
    item = response.json()
    assert item["status"] == "pending"  # пользователь не публикует напрямую

    listing_id = item["listing_id"]
    assert client.get(
        f"/api/listings/{listing_id}", headers=headers("user_smirnov")
    ).json()["title"] == payload["title"]
    updated = client.put(
        f"/api/listings/{listing_id}", json={"price": 2000}, headers=headers("user_smirnov")
    )
    assert updated.status_code == 200
    moderated = client.post(
        f"/api/listings/{listing_id}/moderate",
        json={"status": "published", "comment": "Проверено"},
        headers=headers(),
    )
    assert moderated.status_code == 200
    assert moderated.json()["status"] == "published"
    logs = client.get("/api/moderation-log", headers=headers()).json()
    assert any(log["listing_id"] == listing_id for log in logs)


def test_roles_and_ownership():
    """Ролевая матрица: пользователь публикует, АРМ модерирует."""
    payload = {
        "title": "Объявление пользователя",
        "description": "Описание не короче десяти символов",
        "price": 100,
        "category_id": 1,
        # Попытка подставить чужой профиль должна игнорироваться.
        "seller_id": 999,
    }
    created = client.post("/api/listings", json=payload, headers=headers("user_smirnov"))
    assert created.status_code == 201
    assert created.json()["seller_id"] == 1

    # Модератор и администратор не создают объявления.
    assert client.post("/api/listings", json=payload, headers=headers()).status_code == 403
    assert client.post(
        "/api/listings", json=payload, headers=headers("moderator")
    ).status_code == 403

    # Пользователь не модерирует и не удаляет чужие объявления.
    listing_id = created.json()["listing_id"]
    assert client.post(
        f"/api/listings/{listing_id}/moderate",
        json={"status": "published"},
        headers=headers("user_smirnov"),
    ).status_code == 403
    assert client.delete(
        f"/api/listings/{listing_id}", headers=headers("user_smirnov")
    ).status_code == 403

    # Чужое объявление нельзя изменить.
    other = client.post(
        "/api/listings",
        json={**payload, "title": "Чужое объявление"},
        headers=headers("user_kozlova"),
    ).json()
    assert client.put(
        f"/api/listings/{other['listing_id']}", json={"price": 50},
        headers=headers("user_smirnov"),
    ).status_code == 409


def test_published_edit_resets_to_pending():
    item = client.post("/api/listings", json={
        "title": "Объявление на повторную модерацию",
        "description": "Описание достаточно длинное",
        "price": 700, "category_id": 1,
    }, headers=headers("user_smirnov")).json()
    listing_id = item["listing_id"]
    client.post(f"/api/listings/{listing_id}/moderate",
                json={"status": "published"}, headers=headers("moderator"))
    updated = client.put(f"/api/listings/{listing_id}", json={"title": "Новое название"},
                         headers=headers("user_smirnov"))
    assert updated.status_code == 200
    assert updated.json()["status"] == "pending"


def test_guest_sees_only_published_and_no_contacts():
    published = client.post("/api/listings", json={
        "title": "Опубликованное объявление", "description": "Описание достаточно длинное",
        "price": 300, "category_id": 1,
    }, headers=headers("user_smirnov")).json()
    client.post(f"/api/listings/{published['listing_id']}/moderate",
                json={"status": "published"}, headers=headers("moderator"))
    client.post("/api/listings", json={
        "title": "Скрытое объявление", "description": "Описание достаточно длинное",
        "price": 400, "category_id": 1,
    }, headers=headers("user_smirnov"))

    guest_items = client.get("/api/listings").json()
    assert guest_items
    assert all(item["status"] == "published" for item in guest_items)
    assert all(item["seller_phone"] is None for item in guest_items)

    hidden = next(item for item in repo.listings.values() if item["status"] == "pending")
    assert client.get(f"/api/listings/{hidden['listing_id']}").status_code == 404

    # Авторизованный пользователь получает контакты.
    item = client.get(f"/api/listings/{published['listing_id']}",
                      headers=headers("user_kozlova")).json()
    assert item["seller_phone"]


def test_seller_counts_endpoint():
    sellers = client.get("/api/sellers").json()
    smirnov = next(row for row in sellers if row["seller_id"] == 1)
    expected = sum(1 for row in repo.listings.values() if row["seller_id"] == 1)
    assert smirnov["listings_count"] == expected


def test_reports_endpoints():
    item = client.post("/api/listings", json={
        "title": "Отчётное объявление", "description": "Описание достаточно длинное",
        "price": 500, "category_id": 1,
    }, headers=headers("user_smirnov")).json()
    listing_id = item["listing_id"]

    docx = client.get(f"/api/reports/listing/{listing_id}/docx", headers=headers())
    assert docx.status_code == 200
    assert docx.content.startswith(b"PK")
    assert "attachment" in docx.headers["content-disposition"]

    xlsx = client.get("/api/reports/category/1/xlsx", headers=headers())
    assert xlsx.status_code == 200
    assert xlsx.content.startswith(b"PK")

    client.post(f"/api/listings/{listing_id}/promotion",
                json={"promotion_type": "highlight"}, headers=headers("user_smirnov"))
    pdf = client.get("/api/reports/receipt/1/pdf", headers=headers())
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")


def test_import_preview_and_commit():
    files = {"file": ("import.xlsx", xlsx_bytes(),
                      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    preview = client.post("/api/import/preview", files=files, headers=headers())
    assert preview.status_code == 200, preview.text
    assert preview.json()["total_rows"] == 1
    assert preview.json()["valid_rows"] == 1

    commit = client.post("/api/import/commit", files=files, headers=headers())
    assert commit.status_code == 200, commit.text
    assert commit.json()["inserted"] == 1
