"""Справочники «Категории» и «Продавцы»."""
from fastapi import APIRouter, Depends

from ..repository import Repository, get_repository
from ..schemas import CategoryIn, CategoryOut, SellerIn, SellerOut
from ..security import ADMIN, SELLER

router = APIRouter(prefix="/api", tags=["dictionaries"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(repo: Repository = Depends(get_repository)):
    return repo.list_categories()


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, user=Depends(ADMIN), repo: Repository = Depends(get_repository)):
    return repo.create_category(data.model_dump())


@router.put("/categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int, data: CategoryIn, user=Depends(ADMIN), repo: Repository = Depends(get_repository)
):
    return repo.update_category(category_id, data.model_dump())


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, user=Depends(ADMIN), repo: Repository = Depends(get_repository)):
    repo.delete_category(category_id)


@router.get("/sellers", response_model=list[SellerOut])
def sellers(repo: Repository = Depends(get_repository)):
    return repo.list_sellers()


@router.post("/sellers", response_model=SellerOut, status_code=201)
def create_seller(data: SellerIn, user=Depends(SELLER), repo: Repository = Depends(get_repository)):
    return repo.create_seller(data.model_dump())


@router.put("/sellers/{seller_id}", response_model=SellerOut)
def update_seller(
    seller_id: int, data: SellerIn, user=Depends(SELLER), repo: Repository = Depends(get_repository)
):
    return repo.update_seller(seller_id, data.model_dump())


@router.delete("/sellers/{seller_id}", status_code=204)
def delete_seller(seller_id: int, user=Depends(ADMIN), repo: Repository = Depends(get_repository)):
    repo.delete_seller(seller_id)
