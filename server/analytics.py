"""Аналитические функции, не зависящие от источника данных.

Модуль вынесен отдельно, чтобы правило подсчёта объявлений продавца
можно было проверить модульными тестами без запуска PostgreSQL.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping


def count_seller_listings(
    listings: Iterable[Mapping[str, object]],
    seller_id: int | None,
    only_published: bool = False,
) -> int:
    """Количество объявлений продавца по правилу справочника «Продавцы».

    Правило: учитываются все объявления продавца независимо от статуса
    модерации, потому что столбец «Объявлений» показывает общий вклад
    продавца. Если ``only_published`` равен True, учитываются только
    опубликованные объявления — это используется в отчётных выборках.

    Граничные случаи:
    * ``seller_id is None`` — продавец не задан, результат 0;
    * пустой список объявлений — результат 0;
    * строки без поля ``seller_id`` или с ``None`` пропускаются;
    * идентификаторы сравниваются как целые числа, поэтому строковое
      значение ``"3"`` и число ``3`` обозначают одного продавца.
    """
    if seller_id is None:
        return 0
    try:
        target = int(seller_id)
    except (TypeError, ValueError):
        return 0

    total = 0
    for row in listings:
        if row is None:
            continue
        owner = row.get("seller_id")
        if owner is None:
            continue
        try:
            owner_id = int(owner)
        except (TypeError, ValueError):
            continue
        if owner_id != target:
            continue
        if only_published and row.get("status") != "published":
            continue
        total += 1
    return total


def seller_listing_counts(
    listings: Iterable[Mapping[str, object]],
    only_published: bool = False,
) -> dict[int, int]:
    """Словарь «идентификатор продавца → количество объявлений»."""
    counts: dict[int, int] = {}
    for row in listings:
        if row is None:
            continue
        owner = row.get("seller_id")
        if owner is None:
            continue
        try:
            owner_id = int(owner)
        except (TypeError, ValueError):
            continue
        if only_published and row.get("status") != "published":
            continue
        counts[owner_id] = counts.get(owner_id, 0) + 1
    return counts
