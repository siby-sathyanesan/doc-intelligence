from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query


class PaginationParams:
    """1-indexed `page` / `per_page` query parameters for list endpoints."""

    def __init__(
        self,
        page: Annotated[int, Query(ge=1)] = 1,
        per_page: Annotated[int, Query(ge=1, le=100)] = 10,
    ) -> None:
        self.page = page
        self.per_page = per_page


Pagination = Annotated[PaginationParams, Depends(PaginationParams)]


@dataclass
class PaginatedResult[T]:
    """Page of items plus the total count used to build `meta.pagination`."""

    items: list[T]
    total: int
    page: int
    per_page: int


def paginated_payload[T](result: PaginatedResult[T]) -> dict[str, object]:
    """Sentinel dict the response middleware turns into `meta.pagination`."""
    return {
        "items": result.items,
        "_total": result.total,
        "_page": result.page,
        "_per_page": result.per_page,
    }
