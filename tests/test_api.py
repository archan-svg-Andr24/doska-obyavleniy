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
    response = client.post("/api/listings", json=payload, headers=headers("seller_smirnov"))
    assert response.status_code == 201, response.text
    item = response.json()
    assert item["status"] == "pending"  # продавец не публикует напрямую

    listing_id = item["listing_id"]
    assert client.get(f"/api/listings/{listing_id}").json()["title"] == payload["title"]
    updated = client.put(f"/api/listings/{listing_id}", json={"price": 2000}, headers=headers("seller_smirnov"))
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


def test_reports_endpoints():
    item = client.post("/api/listings", json={
        "title": "Отчётное объявление", "description": "Описание достаточно длинное",
        "price": 500, "category_id": 1, "seller_id": 1,
    }, headers=headers()).json()
    listing_id = item["listing_id"]

    docx = client.get(f"/api/reports/listing/{listing_id}/docx", headers=headers())
    assert docx.status_code == 200
    assert docx.content.startswith(b"PK")
    assert "attachment" in docx.headers["content-disposition"]

    xlsx = client.get("/api/reports/category/1/xlsx", headers=headers())
    assert xlsx.status_code == 200
    assert xlsx.content.startswith(b"PK")

    client.post(f"/api/listings/{listing_id}/promotion",
                json={"promotion_type": "highlight"}, headers=headers())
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
