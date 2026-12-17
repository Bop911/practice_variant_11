"""Бізнес-логіка: об'єкти, перевірки, валідація, пошук.

Цей модуль не викликає input() і print(): уся взаємодія з користувачем
знаходиться в console.py. Функції повертають значення або текст помилки.
"""
from datetime import date, datetime

from models import FireObject, Inspector, Inspection, Violation
from search_strategies import NameSearch, ObjectSearcher

RISK_LEVELS = ("низький", "середній", "високий")

# Стани перевірки та дозволені переходи між ними
ALLOWED_TRANSITIONS = {
    "запланована": {"проведена", "скасована"},
    "проведена": set(),    # кінцевий стан
    "скасована": set(),    # кінцевий стан
}

DEMO_OBJECTS = [
    ("Склад Прикарпаття", "вул. Незалежності, 10", "високий"),
    ("Школа №5", "вул. Шкільна, 3", "середній"),
    ("Торговий центр Арсен", "вул. Гетьмана Мазепи, 142", "високий"),
    ("Склад будматеріалів", "вул. Промислова, 7", "середній"),
    ("Аптека Здоров'я", "вул. Чорновола, 25", "низький"),
]

# Сховище (список Python) та лічильники ідентифікаторів
objects = []
_next_id = 1

inspectors = [
    Inspector(1, "Коваленко Іван Петрович", "майор"),
    Inspector(2, "Шевченко Олена Миколаївна", "капітан"),
]
inspections = []
_next_inspection_id = 1
violations = []
_next_violation_id = 1


# ===== Об'єкти =====

def add_object(name, address, risk_level):
    """Створює об'єкт з унікальним ID і додає його до списку (без перевірок)."""
    global _next_id
    obj = FireObject(_next_id, name, address, risk_level)
    _next_id += 1
    objects.append(obj)
    return obj


def validate_fields(name=None, address=None, risk=None):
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


def is_duplicate(name, address, exclude=None):
    return any(o is not exclude and o.name.lower() == name.lower()
               and o.address.lower() == address.lower() for o in objects)


def register_object(name, address, risk_level):
    """Реєстрація з валідацією та перевіркою дубліката. Повертає (об'єкт, помилка)."""
    error = validate_fields(name, address, risk_level)
    if error:
        return None, error
    if is_duplicate(name, address):
        return None, "об'єкт з такою назвою та адресою вже зареєстровано."
    return add_object(name, address, risk_level), None


def find_object(obj_id):
    """Пошук об'єкта за ID. Повертає об'єкт або None."""
    return next((o for o in objects if o.id == obj_id), None)


def update_object(obj, name=None, address=None, risk=None):
    """Редагування: None = не змінювати. Повертає текст помилки або None.
    Змін не вноситься, якщо будь-яка перевірка не пройдена."""
    error = validate_fields(name, address, risk)
    if error:
        return error
    if is_duplicate(name or obj.name, address or obj.address, exclude=obj):
        return "об'єкт з такою назвою та адресою вже існує."
    if name:
        obj.name = name
    if address:
        obj.address = address
    if risk:
        obj.risk_level = risk
    return None


def check_deletable(obj):
    """Бізнес-правила видалення. Повертає текст відмови або None."""
    if obj.risk_level == "високий":
        return ("об'єкт має високий рівень ризику. "
                "Спочатку змініть рівень ризику через редагування.")
    if any(i.fire_object is obj and i.status == "запланована"
           for i in inspections):
        return "для об'єкта є запланована перевірка."
    if any(v.inspection.fire_object is obj and v.status != "усунено"
           for v in violations):
        return "для об'єкта є неусунені порушення."
    return None


def remove_object(obj):
    objects.remove(obj)


def load_demo_data():
    """Додає демонстраційні об'єкти (дублікати пропускаються). Повертає кількість доданих."""
    added = 0
    for name, address, risk in DEMO_OBJECTS:
        if not is_duplicate(name, address):
            add_object(name, address, risk)
            added += 1
    return added


# ===== Перевірки =====

def schedule_inspection(obj_id, inspector_id, date_text):
    """Бізнес-процес: планування перевірки. Повертає (перевірка, помилка)."""
    global _next_inspection_id
    obj = find_object(obj_id)
    if obj is None:
        return None, f"Об'єкт з ID {obj_id} не знайдено."
    inspector = next((i for i in inspectors if i.id == inspector_id), None)
    if inspector is None:
        return None, f"Інспектора з ID {inspector_id} не знайдено."
    try:
        when = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        return None, "Некоректна дата. Формат: РРРР-ММ-ДД."
    if when < date.today():
        return None, "Дата перевірки не може бути в минулому."
    for ins in inspections:
        if ins.fire_object is obj and ins.status == "запланована":
            return None, (f"Для об'єкта вже є запланована перевірка "
                          f"(ID {ins.id}, дата {ins.date}).")
    inspection = Inspection(_next_inspection_id, obj, inspector, when)
    _next_inspection_id += 1
    inspections.append(inspection)
    return inspection, None


def change_status(inspection, new_status):
    """Єдине місце зміни статусу. Повертає текст помилки або None."""
    old = inspection.status
    if new_status not in ALLOWED_TRANSITIONS.get(old, set()):
        return f"Перехід «{old}» -> «{new_status}» заборонено."
    inspection.status = new_status
    return None


def find_inspection(inspection_id):
    return next((i for i in inspections if i.id == inspection_id), None)


def complete_inspection(inspection_id, result_text):
    """Завершення перевірки: запланована -> проведена. Повертає (перевірка, помилка)."""
    inspection = find_inspection(inspection_id)
    if inspection is None:
        return None, f"Перевірку з ID {inspection_id} не знайдено."
    error = change_status(inspection, "проведена")
    if error:
        return None, error
    inspection.result = result_text or "без коментаря"
    return inspection, None


def cancel_inspection(inspection_id):
    """Скасування перевірки: запланована -> скасована. Повертає (перевірка, помилка)."""
    inspection = find_inspection(inspection_id)
    if inspection is None:
        return None, f"Перевірку з ID {inspection_id} не знайдено."
    error = change_status(inspection, "скасована")
    if error:
        return None, error
    return inspection, None


# ===== Порушення =====

def parse_date(text):
    """Розбирає дату РРРР-ММ-ДД. Повертає (date, помилка)."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date(), None
    except ValueError:
        return None, "Некоректна дата. Формат: РРРР-ММ-ДД."


def validate_violation_fields(description, regulation_ref):
    """Перевіряє текстові поля порушення. Повертає текст помилки або None."""
    if not description:
        return "Опис порушення не може бути порожнім."
    if not 5 <= len(description) <= 300:
        return "Опис порушення має містити від 5 до 300 символів."
    if len(regulation_ref) > 100:
        return "Посилання на норму має містити не більше 100 символів."
    return None


def register_violation(inspection_id, description, regulation_ref, deadline_text):
    """Фіксація порушення (FR-6, BR-4, BR-5). Повертає (порушення, помилка)."""
    global _next_violation_id
    inspection = find_inspection(inspection_id)
    if inspection is None:
        return None, f"Перевірку з ID {inspection_id} не знайдено."
    if inspection.status != "проведена":
        return None, (f"Порушення можна фіксувати лише в проведеній перевірці "
                      f"(поточний статус: «{inspection.status}»).")
    error = validate_violation_fields(description, regulation_ref)
    if error:
        return None, error
    deadline, error = parse_date(deadline_text)
    if error:
        return None, error
    if deadline < inspection.date:
        return None, (f"Строк усунення не може бути раніше за дату перевірки "
                      f"({inspection.date}).")
    violation = Violation(_next_violation_id, inspection, description,
                          regulation_ref, deadline)
    _next_violation_id += 1
    violations.append(violation)
    return violation, None


def overdue_violations(on_date=None):
    """Звіт (FR-8): неусунені порушення, строк яких минув станом на on_date.

    Повертає список пар (порушення, кількість днів прострочення).
    Статус таких порушень автоматично стає «прострочено».
    """
    today = on_date or date.today()
    result = []
    for v in violations:
        if v.status != "усунено" and v.deadline < today:
            v.status = "прострочено"
            result.append((v, (today - v.deadline).days))
    return result


# ===== Пошук (патерн Strategy, див. search_strategies.py) =====

def search_objects(query, strategy=None):
    """Пошук об'єктів. За замовчуванням критерій — назва."""
    return ObjectSearcher(strategy or NameSearch()).search(objects, query)
