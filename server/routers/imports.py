"""Предпросмотр и загрузка объявлений из XLSX."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from importer.xlsx_reader import ImportFormatError, parse_and_validate
from ..repository import Repository, get_repository
from ..schemas import ImportPreviewOut, ImportResultOut
from ..security import MODERATOR, User

router = APIRouter(prefix="/api/import", tags=["import"])


async def _read(file: UploadFile) -> bytes:
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "Поддерживаются только файлы .xlsx")
    return await file.read()


@router.post("/preview", response_model=ImportPreviewOut)
async def preview(
    file: UploadFile = File(...),
    user: User = Depends(MODERATOR),
    repo: Repository = Depends(get_repository),
):
    data = await _read(file)
    try:
        valid, errors, view, total = parse_and_validate(
            data, repo.category_names(), repo.seller_names(), preview_rows=10
        )
    except ImportFormatError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"rows": view, "errors": errors, "total_rows": total, "valid_rows": len(valid)}


@router.post("/commit", response_model=ImportResultOut)
async def commit(
    file: UploadFile = File(...),
    user: User = Depends(MODERATOR),
    repo: Repository = Depends(get_repository),
):
    data = await _read(file)
    try:
        valid, errors, _, total = parse_and_validate(data, repo.category_names(), repo.seller_names())
    except ImportFormatError as exc:
        raise HTTPException(400, str(exc)) from exc
    result = repo.import_rows(valid, user)
    result["errors"] = errors + result["errors"]
    result["total_rows"] = total
    result["skipped"] = total - result["inserted"]
    return result
