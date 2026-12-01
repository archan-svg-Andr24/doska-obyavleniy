# ER-модель базы данных «Доска объявлений»

## Сущности

| Сущность | Роль | Связи |
|---|---|---|
| category | Справочник категорий | 1 : N с listing |
| seller | Справочник продавцов | 1 : N с listing, 1 : N с app_user |
| listing | Объявления — ядро предметной области | N : 1 к category и seller; 1 : N к moderation_log и payment |
| app_user | Пользователи и роли | N : 1 к seller (для роли seller); 1 : N к moderation_log |
| moderation_log | История изменения статусов | N : 1 к listing и app_user |
| payment | Платежи и квитанции | N : 1 к listing |

Продвижение объявления хранится полями `promotion_type` и `promoted_until` таблицы
`listing`: для учебной схемы отдельные таблицы тарифов и продвижений избыточны,
а история покупок сохраняется в платежах.

## Схема (Mermaid)

```mermaid
erDiagram
    category ||--o{ listing : "содержит"
    seller   ||--o{ listing : "размещает"
    seller   ||--o{ app_user : "имеет учётную запись"
    listing  ||--o{ moderation_log : "имеет историю"
    app_user ||--o{ moderation_log : "модерирует"
    listing  ||--o{ payment : "оплачивается"

    category {
        int     category_id PK
        varchar name        UK
        text    description
    }
    seller {
        int     seller_id PK
        varchar full_name
        varchar phone
        varchar email
        bool    is_active
    }
    listing {
        int     listing_id PK
        varchar title
        text    description
        numeric price
        int     category_id FK
        int     seller_id   FK
        enum    status
        int     views_count
        enum    promotion_type
        timestamptz promoted_until
    }
    app_user {
        int     user_id PK
        varchar login   UK
        varchar password_hash
        enum    role
        int     seller_id FK
    }
    moderation_log {
        bigint  log_id PK
        int     listing_id   FK
        int     moderator_id FK
        enum    old_status
        enum    new_status
        varchar comment
        timestamptz changed_at
    }
    payment {
        int     payment_id PK
        int     listing_id   FK
        numeric amount
        timestamptz paid_at
        varchar receipt_number UK
        varchar purpose
        enum    status
    }
```

## Нормализация

- **1НФ** — все значения атомарны, повторяющихся групп нет, у каждой таблицы есть
  первичный ключ.
- **2НФ** — неключевые атрибуты зависят от полного первичного ключа (все ключи
  суррогатные, частичных зависимостей нет).
- **3НФ** — названия категорий и данные продавцов хранятся в своих справочниках,
  в listing остаются только внешние ключи.

Обоснованные отступления:

- `listing.views_count` — счётчик, обновляемый атомарно функцией;
- `listing.promotion_type`, `listing.promoted_until` — снимок действующего
  продвижения, чтобы список не выполнял соединение с историей платежей;
- вычисляемые поля (название категории, имя продавца, признак продвижения)
  не хранятся, а рассчитываются в `v_listing_full`.

## Индексы

- `idx_listing_status_date` — фильтр по статусу и сортировка по дате;
- `idx_listing_price` — диапазон цен;
- `idx_listing_title_trgm` — поиск подстроки через `ILIKE` (GIN, pg_trgm);
- `idx_listing_promoted` — частичный индекс продвигаемых объявлений;
- `idx_listing_category`, `idx_listing_seller` — соединение со справочниками;
- `idx_moderation_log_listing` — история модерации по объявлению;
- `idx_payment_listing` — платежи по объявлению;
- `idx_seller_name`, `idx_seller_phone` — поиск продавца.

## Бизнес-правила в БД

| Правило | Реализация |
|---|---|
| Нельзя удалить категорию или продавца с объявлениями | `ON DELETE RESTRICT` |
| Нельзя добавить объявление с ценой ≤ 0 | `CHECK (price > 0)` |
| Статус — только из перечисления | тип `listing_status` |
| Смена статуса фиксируется в журнале | триггер `trg_listing_status_audit` |
| Дата первой публикации заполняется автоматически | триггер `trg_listing_status_audit` |
| Тип и срок продвижения заполняются только вместе | `CHECK (listing_promotion_pair)` |
| Продвижение и платёж создаются вместе | функция `fn_buy_promotion` |
| Пароли хранятся в виде bcrypt-хеша | `pgcrypto`, `crypt()`/`gen_salt()` |
| Номер квитанции уникален и генерируется автоматически | `UNIQUE`, `DEFAULT` с `receipt_seq` |
