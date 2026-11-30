from __future__ import annotations

from src.models.schemas import Product, ProductCreateRequest, ProductUpdateRequest
from src.repositories.product_repo import ProductRepository


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self.repository = repository

    def list_products(self) -> list[Product]:
        raise NotImplementedError("Product business logic is not implemented yet.")

    def get_product(self, product_id: str) -> Product:
        raise NotImplementedError("Product business logic is not implemented yet.")

    def create_product(self, request: ProductCreateRequest) -> Product:
        raise NotImplementedError("Product business logic is not implemented yet.")

    def update_product(
        self, product_id: str, request: ProductUpdateRequest
    ) -> Product:
        raise NotImplementedError("Product business logic is not implemented yet.")

    def delete_product(self, product_id: str) -> None:
        raise NotImplementedError("Product business logic is not implemented yet.")
