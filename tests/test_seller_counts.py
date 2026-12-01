"""Модульные тесты функции подсчёта объявлений продавца."""
from server.analytics import count_seller_listings, seller_listing_counts


def row(listing_id: int, seller_id, status: str = "published") -> dict:
    return {"listing_id": listing_id, "seller_id": seller_id, "status": status}


def test_empty_list_returns_zero():
    assert count_seller_listings([], 1) == 0


def test_none_seller_returns_zero():
    assert count_seller_listings([row(1, 1)], None) == 0


def test_single_listing_of_seller():
    assert count_seller_listings([row(1, 1)], 1) == 1


def test_counts_all_statuses_of_seller():
    rows = [
        row(1, 1, "published"),
        row(2, 1, "pending"),
        row(3, 1, "hidden"),
        row(4, 1, "rejected"),
    ]
    assert count_seller_listings(rows, 1) == 4


def test_ignores_listings_of_other_sellers():
    rows = [row(1, 1), row(2, 2), row(3, 3), row(4, 1)]
    assert count_seller_listings(rows, 1) == 2


def test_only_published_filter():
    rows = [row(1, 1, "published"), row(2, 1, "pending"), row(3, 1, "rejected")]
    assert count_seller_listings(rows, 1, only_published=True) == 1


def test_string_and_missing_identifiers():
    rows = [row(1, "1"), row(2, None), {"listing_id": 3}, row(4, 1)]
    assert count_seller_listings(rows, 1) == 2
    assert count_seller_listings(rows, "1") == 2
    assert count_seller_listings(rows, "не число") == 0


def test_group_counts_by_seller():
    rows = [row(1, 1), row(2, 1), row(3, 2), row(4, 3, "pending")]
    assert seller_listing_counts(rows) == {1: 2, 2: 1, 3: 1}
    assert seller_listing_counts(rows, only_published=True) == {1: 2, 2: 1}
