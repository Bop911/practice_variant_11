# Модель даних системи обліку перевірок пожежної безпеки

**Варіант:** 11
**Автор:** Семкулич Володимир Михайлович

Діаграми: `docs/class-diagram.png` (UML Class Diagram) і `docs/er-diagram.png` (ER-діаграма).

## 1. Класи предметної області

| Клас | Призначення |
| --- | --- |
| FireObject | Будівля або приміщення, що підлягає перевірці |
| Inspector | Працівник, який проводить перевірки |
| Inspection | Запланована або проведена перевірка об'єкта |
| Violation | Порушення, виявлене під час перевірки |

## 2. Атрибути

### FireObject

| Атрибут | Тип | Опис |
| --- | --- | --- |
| id | int | Унікальний ідентифікатор |
| name | str | Назва об'єкта |
| address | str | Адреса |
| owner | str | Власник або відповідальна особа |
| category_risk | str | Категорія ризику (високий / середній / низький) |
| registered_date | date | Дата реєстрації в системі |

### Inspector

| Атрибут | Тип | Опис |
| --- | --- | --- |
| id | int | Унікальний ідентифікатор |
| full_name | str | ПІБ |
| position | str | Посада |
| phone | str | Телефон |

### Inspection

| Атрибут | Тип | Опис |
| --- | --- | --- |
| id | int | Унікальний ідентифікатор |
| object_id | int | Ідентифікатор об'єкта (зовнішній ключ) |
| inspector_id | int | Ідентифікатор інспектора (зовнішній ключ) |
| planned_date | date | Запланована дата |
| actual_date | date, None | Фактична дата проведення |
| type | str | Тип: планова, позапланова, повторна |
| status | str | запланована / проведена / скасована |
| result | str, None | Результат перевірки |

### Violation

| Атрибут | Тип | Опис |
| --- | --- | --- |
| id | int | Унікальний ідентифікатор |
| inspection_id | int | Ідентифікатор перевірки (зовнішній ключ) |
| description | str | Опис порушення |
| regulation_ref | str | Посилання на норму |
| deadline | date | Строк усунення |
| status | str | виявлено / в роботі / усунено / прострочено |
| fixed_date | date, None | Дата усунення |

## 3. Методи

| Клас | Методи | Зв'язок з вимогами |
| --- | --- | --- |
| FireObject | register(), update(), delete(), can_be_deleted(), find(text) | FR-1, FR-2, BR-1, BR-6 |
| Inspector | register(), is_free(date) | FR-3, BR-3 |
| Inspection | schedule(), complete(result), cancel(), add_violation() | FR-4, FR-5, BR-2, BR-4 |
| Violation | register(), set_status(status), mark_fixed(date), is_overdue() | FR-6, FR-7, FR-8, BR-5 |

## 4. Зв'язки між класами

| Зв'язок | Кратність | Пояснення |
| --- | --- | --- |
| FireObject — Inspection | 1 : 0..* | Об'єкт може мати багато перевірок, перевірка стосується одного об'єкта |
| Inspector — Inspection | 1 : 0..* | Інспектор проводить багато перевірок, перевірку проводить один інспектор |
| Inspection — Violation | 1 : 0..* | За результатами перевірки може бути виявлено багато порушень, порушення належить одній перевірці |

## 5. Зберігання даних

Дані зберігатимуться в базі даних **SQLite** (один файл `fire_safety.db`). Кожному класу відповідає таблиця, зв'язки реалізуються зовнішніми ключами. На цьому етапі база **проєктується**, а не реалізується: SQL нижче є проєктом структури.

### Проєкт структури таблиць

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE objects (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    address          TEXT NOT NULL,
    owner            TEXT,
    category_risk    TEXT NOT NULL
                     CHECK (category_risk IN ('високий', 'середній', 'низький')),
    registered_date  TEXT NOT NULL,
    UNIQUE (name, address)
);

CREATE TABLE inspectors (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    position   TEXT,
    phone      TEXT
);

CREATE TABLE inspections (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    object_id     INTEGER NOT NULL,
    inspector_id  INTEGER NOT NULL,
    planned_date  TEXT NOT NULL,
    actual_date   TEXT,
    type          TEXT NOT NULL
                  CHECK (type IN ('планова', 'позапланова', 'повторна')),
    status        TEXT NOT NULL DEFAULT 'запланована'
                  CHECK (status IN ('запланована', 'проведена', 'скасована')),
    result        TEXT,
    FOREIGN KEY (object_id)    REFERENCES objects (id)    ON DELETE RESTRICT,
    FOREIGN KEY (inspector_id) REFERENCES inspectors (id) ON DELETE RESTRICT
);

CREATE TABLE violations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_id   INTEGER NOT NULL,
    description     TEXT NOT NULL,
    regulation_ref  TEXT,
    deadline        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'виявлено'
                    CHECK (status IN ('виявлено', 'в роботі', 'усунено', 'прострочено')),
    fixed_date      TEXT,
    FOREIGN KEY (inspection_id) REFERENCES inspections (id) ON DELETE RESTRICT
);

-- BR-3: один інспектор не має двох активних перевірок в один день
CREATE UNIQUE INDEX ux_inspector_day
    ON inspections (inspector_id, planned_date)
    WHERE status <> 'скасована';
```

### Ключі

| Таблиця | Первинний ключ | Зовнішні ключі |
| --- | --- | --- |
| objects | id | — |
| inspectors | id | — |
| inspections | id | object_id → objects.id; inspector_id → inspectors.id |
| violations | id | inspection_id → inspections.id |

Дати зберігаються як текст у форматі ISO (РРРР-ММ-ДД), бо в SQLite немає окремого типу дати.

## 6. Відповідність бізнес-правилам

| Правило | Як забезпечується |
| --- | --- |
| BR-1 Унікальна пара «назва + адреса» | `UNIQUE (name, address)` у таблиці objects |
| BR-2 Дата перевірки не в минулому | Перевірка в коді під час планування |
| BR-3 Інспектор не має двох перевірок за день | Унікальний індекс `ux_inspector_day` і перевірка `Inspector.is_free(date)` |
| BR-4 Порушення лише в проведеній перевірці | Перевірка статусу в `Inspection.add_violation()` |
| BR-5 Строк усунення не раніше дати перевірки | Перевірка в коді під час створення порушення |
| BR-6 Не можна видалити об'єкт з перевірками | `ON DELETE RESTRICT` і метод `FireObject.can_be_deleted()` |
