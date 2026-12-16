"""Логіка роботи з об'єктами: зберігання у списку Python, додавання, перегляд."""
import importlib.util
import os
from datetime import date, datetime


def _load(filename, name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_models = _load("models.py", "models")
FireObject = _models.FireObject
Inspector = _models.Inspector
Inspection = _models.Inspection

objects = []      # сховище об'єктів (список Python)
_next_id = 1      # лічильник ідентифікаторів

# Інспектори (приклади) та перевірки
inspectors = [
    Inspector(1, "Коваленко Іван Петрович", "майор"),
    Inspector(2, "Шевченко Олена Миколаївна", "капітан"),
]
inspections = []
_next_inspection_id = 1


def add_object(name, address, risk_level):
    """Створює об'єкт з унікальним ID і додає його до списку."""
    global _next_id
    obj = FireObject(_next_id, name, address, risk_level)
    _next_id += 1
    objects.append(obj)
    return obj


RISK_LEVELS = ("низький", "середній", "високий")


def validate_fields(name=None, address=None, risk=None, exclude=None):
    """Перевіряє поля об'єкта. Повертає текст помилки або None.
    None як значення означає «поле не перевіряти»."""
    if name is not None:
        if not name:
            return "Назва не може бути порожньою."
        if not 2 <= len(name) <= 100:
            return "Назва має містити від 2 до 100 символів."
    if address is not None:
        if not address:
            return "Адреса не може бути порожньою."
        if not 5 <= len(address) <= 150:
            return "Адреса має містити від 5 до 150 символів."
    if risk is not None:
        if not risk:
            return "Рівень ризику не може бути порожнім."
        if risk not in RISK_LEVELS:
            return "Рівень ризику має бути: " + ", ".join(RISK_LEVELS) + "."
    return None


def _is_duplicate(name, address, exclude=None):
    return any(o is not exclude and o.name.lower() == name.lower()
               and o.address.lower() == address.lower() for o in objects)


def add_object_from_console():
    name = " ".join(input("Назва об'єкта: ").split())
    address = " ".join(input("Адреса: ").split())
    risk_level = input("Рівень ризику (низький/середній/високий): ").strip().lower()
    error = validate_fields(name, address, risk_level)
    if error:
        print("Помилка:", error)
        return
    if _is_duplicate(name, address):
        print("Помилка: об'єкт з такою назвою та адресою вже зареєстровано.")
        return
    obj = add_object(name, address, risk_level)
    print(f"Об'єкт додано. Присвоєно ID: {obj.id}")


def show_objects():
    if not objects:
        print("Список об'єктів порожній.")
        return
    print("Список об'єктів:")
    for obj in objects:
        print(obj)


def find_object(obj_id):
    """Пошук об'єкта за ID. Повертає об'єкт або None."""
    for obj in objects:
        if obj.id == obj_id:
            return obj
    return None


def _ask_id():
    text = input("Введіть ID об'єкта: ").strip()
    if not text.isdigit():
        print("Помилка: ID має бути цілим числом.")
        return None
    obj = find_object(int(text))
    if obj is None:
        print(f"Об'єкт з ID {text} не знайдено.")
    return obj


def find_object_from_console():
    obj = _ask_id()
    if obj:
        print(obj)


def edit_object_from_console():
    """Редагування дозволених атрибутів (ID змінювати не можна)."""
    obj = _ask_id()
    if obj is None:
        return
    print("Поточні дані:", obj)
    print("Залиште поле порожнім, щоб не змінювати його.")
    name = " ".join(input(f"Нова назва [{obj.name}]: ").split())
    address = " ".join(input(f"Нова адреса [{obj.address}]: ").split())
    risk = input(f"Новий рівень ризику [{obj.risk_level}]: ").strip().lower()
    # Порожнє поле = не змінювати, тому перевіряємо лише введені значення
    error = validate_fields(name or None, address or None, risk or None)
    if error:
        print("Помилка:", error, "Зміни не збережено.")
        return
    if _is_duplicate(name or obj.name, address or obj.address, exclude=obj):
        print("Помилка: об'єкт з такою назвою та адресою вже існує. "
              "Зміни не збережено.")
        return
    if name:
        obj.name = name
    if address:
        obj.address = address
    if risk:
        obj.risk_level = risk
    print("Об'єкт оновлено:", obj)


def delete_object_from_console():
    obj = _ask_id()
    if obj is None:
        return
    # Бізнес-правило: об'єкт з високим ризиком не можна видаляти.
    if obj.risk_level == "високий":
        print("Видалення заборонено: об'єкт має високий рівень ризику. "
              "Спочатку змініть рівень ризику через редагування.")
        return
    # Цілісність даних: не можна видаляти об'єкт із запланованою перевіркою.
    if any(i.fire_object is obj and i.status == "запланована"
           for i in inspections):
        print("Видалення заборонено: для об'єкта є запланована перевірка.")
        return
    print("Буде видалено:", obj)
    answer = input("Підтвердити видалення? (так/ні): ").strip().lower()
    if answer == "так":
        objects.remove(obj)
        print("Об'єкт видалено.")
    else:
        print("Видалення скасовано.")


def schedule_inspection(obj_id, inspector_id, date_text):
    """Бізнес-процес: планування перевірки. Повертає (перевірка, помилка)."""
    global _next_inspection_id
    # Передумова 1: об'єкт існує
    obj = find_object(obj_id)
    if obj is None:
        return None, f"Об'єкт з ID {obj_id} не знайдено."
    # Передумова 2: інспектор існує
    inspector = next((i for i in inspectors if i.id == inspector_id), None)
    if inspector is None:
        return None, f"Інспектора з ID {inspector_id} не знайдено."
    # Бізнес-обмеження 1: коректна дата, не в минулому
    try:
        when = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        return None, "Некоректна дата. Формат: РРРР-ММ-ДД."
    if when < date.today():
        return None, "Дата перевірки не може бути в минулому."
    # Бізнес-обмеження 2: в об'єкта немає іншої запланованої перевірки
    for ins in inspections:
        if ins.fire_object is obj and ins.status == "запланована":
            return None, (f"Для об'єкта вже є запланована перевірка "
                          f"(ID {ins.id}, дата {ins.date}).")
    # Зміна даних: створюємо перевірку зі статусом «запланована»
    inspection = Inspection(_next_inspection_id, obj, inspector, when)
    _next_inspection_id += 1
    inspections.append(inspection)
    return inspection, None


def schedule_inspection_from_console():
    if not objects:
        print("Немає зареєстрованих об'єктів. Спочатку зареєструйте об'єкт.")
        return
    print("Об'єкти:")
    for o in objects:
        print(" ", o)
    print("Інспектори:")
    for i in inspectors:
        print(" ", i)
    obj_id = input("ID об'єкта: ").strip()
    insp_id = input("ID інспектора: ").strip()
    date_text = input("Дата перевірки (РРРР-ММ-ДД): ").strip()
    if not obj_id.isdigit() or not insp_id.isdigit():
        print("Помилка: ID мають бути цілими числами.")
        return
    inspection, error = schedule_inspection(int(obj_id), int(insp_id), date_text)
    if error:
        print("Перевірку не заплановано:", error)
    else:
        print("Перевірку заплановано успішно:")
        print(inspection)


# Стани перевірки та дозволені переходи між ними
ALLOWED_TRANSITIONS = {
    "запланована": {"проведена", "скасована"},
    "проведена": set(),    # кінцевий стан
    "скасована": set(),    # кінцевий стан
}


def change_status(inspection, new_status):
    """Єдине місце зміни статусу. Повертає текст помилки або None."""
    old = inspection.status
    if new_status not in ALLOWED_TRANSITIONS.get(old, set()):
        return f"Перехід «{old}» -> «{new_status}» заборонено."
    inspection.status = new_status
    return None


def _find_inspection(inspection_id):
    return next((i for i in inspections if i.id == inspection_id), None)


def complete_inspection(inspection_id, result_text):
    """Завершення перевірки: запланована -> проведена. Повертає (перевірка, помилка)."""
    inspection = _find_inspection(inspection_id)
    if inspection is None:
        return None, f"Перевірку з ID {inspection_id} не знайдено."
    error = change_status(inspection, "проведена")
    if error:
        return None, error
    inspection.result = result_text or "без коментаря"
    return inspection, None


def cancel_inspection(inspection_id):
    """Скасування перевірки: запланована -> скасована."""
    inspection = _find_inspection(inspection_id)
    if inspection is None:
        return None, f"Перевірку з ID {inspection_id} не знайдено."
    error = change_status(inspection, "скасована")
    if error:
        return None, error
    return inspection, None


def complete_inspection_from_console():
    if not inspections:
        print("Перевірок ще немає. Спочатку заплануйте перевірку (пункт 4).")
        return
    print("Перевірки:")
    for i in inspections:
        print(" ", i)
    text = input("ID перевірки для завершення: ").strip()
    if not text.isdigit():
        print("Помилка: ID має бути цілим числом.")
        return
    result_text = input("Результат перевірки (можна залишити порожнім): ").strip()
    inspection, error = complete_inspection(int(text), result_text)
    if error:
        print("Перевірку не завершено:", error)
    else:
        print("Перевірку завершено. Статус:", inspection.status)
        print("Результат:", inspection.result)


def cancel_inspection_from_console():
    if not inspections:
        print("Перевірок ще немає. Спочатку заплануйте перевірку (пункт 4).")
        return
    print("Перевірки:")
    for i in inspections:
        print(" ", i)
    text = input("ID перевірки для скасування: ").strip()
    if not text.isdigit():
        print("Помилка: ID має бути цілим числом.")
        return
    inspection, error = cancel_inspection(int(text))
    if error:
        print("Перевірку не скасовано:", error)
    else:
        print("Перевірку скасовано. Статус:", inspection.status)


# ===== День 13: пошук об'єктів =====

_strategies = _load("search_strategies.py", "search_strategies")


def search_objects(query, strategy=None):
    """Пошук об'єктів. За замовчуванням критерій — назва (патерн Strategy)."""
    strategy = strategy or _strategies.NameSearch()
    return _strategies.ObjectSearcher(strategy).search(objects, query)


def search_objects_from_console():
    print("Шукати за: 1 - назвою, 2 - адресою, 3 - рівнем ризику")
    choice = input("Оберіть критерій: ").strip()
    strategy = _strategies.STRATEGIES.get(choice)
    if strategy is None:
        print("Помилка: невідомий критерій пошуку.")
        return
    query = " ".join(input(strategy.prompt).split())
    if not query:
        print("Помилка: запит не може бути порожнім.")
        return
    found = search_objects(query, strategy)
    if not found:
        print(f"За запитом «{query}» нічого не знайдено.")
        return
    print(f"Знайдено: {len(found)}")
    for obj in found:
        print(obj)


DEMO_OBJECTS = [
    ("Склад Прикарпаття", "вул. Незалежності, 10", "високий"),
    ("Школа №5", "вул. Шкільна, 3", "середній"),
    ("Торговий центр Арсен", "вул. Гетьмана Мазепи, 142", "високий"),
    ("Склад будматеріалів", "вул. Промислова, 7", "середній"),
    ("Аптека Здоров'я", "вул. Чорновола, 25", "низький"),
]


def load_demo_data():
    """Додає демонстраційні об'єкти (дублікати пропускаються)."""
    added = 0
    for name, address, risk in DEMO_OBJECTS:
        if not _is_duplicate(name, address):
            add_object(name, address, risk)
            added += 1
    print(f"Демо-дані: додано об'єктів — {added}.")
