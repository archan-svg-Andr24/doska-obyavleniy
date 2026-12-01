"""Формирование DOCX, XLSX и PDF на сервере."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from reports.docx_card import render_listing_card
from reports.pdf_receipt import render_receipt
from reports.xlsx_price import render_price_list
from ..repository import Repository, get_repository
from ..security import ANY_USER, User

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(ANY_USER)])


def _download(content: bytes, media_type: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/listing/{listing_id}/docx")
def listing_docx(listing_id: int, repo: Repository = Depends(get_repository)):
    data = repo.listing_card(listing_id)
    return _download(render_listing_card(data), DOCX_TYPE, f"listing_{listing_id}.docx")


@router.get("/category/{category_id}/xlsx")
def category_xlsx(category_id: int, repo: Repository = Depends(get_repository)):
    name, rows = repo.price_list(category_id)
    return _download(render_price_list(name, rows), XLSX_TYPE, f"pricelist_{category_id}.xlsx")


@router.get("/receipt/{payment_id}/pdf")
def receipt_pdf(
    payment_id: int,
    user: User = Depends(ANY_USER),
    repo: Repository = Depends(get_repository),
):
    data = repo.get_receipt(payment_id)
    if user.role == "user" and data.get("seller_id") != user.seller_id:
        raise HTTPException(404, "Платёж не найден")
    return _download(render_receipt(data), "application/pdf", f"receipt_{payment_id}.pdf")
