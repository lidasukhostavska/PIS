from __future__ import annotations

from src.models.schemas import Category, CategoryCreateRequest


class CategoryRepository:
    def list_categories(self) -> list[Category]:
        raise NotImplementedError("Category data access is not implemented yet.")

    def create_category(self, request: CategoryCreateRequest) -> Category:
        raise NotImplementedError("Category data access is not implemented yet.")

    def delete_category(self, category_id: str) -> None:
        raise NotImplementedError("Category data access is not implemented yet.")
