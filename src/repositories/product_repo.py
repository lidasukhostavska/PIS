from __future__ import annotations

from src.models.schemas import Product, ProductCreateRequest, ProductUpdateRequest


class ProductRepository:
    def list_products(self) -> list[Product]:
        raise NotImplementedError("Product data access is not implemented yet.")

    def get_product(self, product_id: str) -> Product:
        raise NotImplementedError("Product data access is not implemented yet.")

    def create_product(self, request: ProductCreateRequest) -> Product:
        raise NotImplementedError("Product data access is not implemented yet.")

    def update_product(
        self, product_id: str, request: ProductUpdateRequest
    ) -> Product:
        raise NotImplementedError("Product data access is not implemented yet.")

    def delete_product(self, product_id: str) -> None:
        raise NotImplementedError("Product data access is not implemented yet.")
