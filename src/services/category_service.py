from __future__ import annotations

from src.models.schemas import Category, CategoryCreateRequest
from src.repositories.category_repo import CategoryRepository


class CategoryService:
    def __init__(self, repository: CategoryRepository) -> None:
        self.repository = repository

    def list_categories(self) -> list[Category]:
        raise NotImplementedError("Category business logic is not implemented yet.")

    def create_category(self, request: CategoryCreateRequest) -> Category:
        raise NotImplementedError("Category business logic is not implemented yet.")

    def delete_category(self, category_id: str) -> None:
        raise NotImplementedError("Category business logic is not implemented yet.")
