from fastapi import APIRouter
from app.catalog import PRODUCTS

router = APIRouter(tags=["products"])

@router.get("/products")
def list_products():
    return {"items": PRODUCTS}
