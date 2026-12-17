"""Консольний інтерфейс: вводить дані, викликає services, виводить результат.

Бізнес-правил тут немає — лише введення, виведення та підтвердження.
"""
import services
from search_strategies import STRATEGIES


def _read_text(prompt):
    """Читає рядок і стискає зайві пробіли."""
    return " ".join(input(prompt).split())


def _read_id(prompt):
    """Читає ціле число. Повертає int або None (з повідомленням про помилку)."""
    text = input(prompt).strip()
    if not text.isdigit():
        print("Помилка: ID має бути цілим числом.")
        return None
    return int(text)


def _ask_object():
    obj_id = _read_id("Введіть ID об'єкта: ")
    if obj_id is None:
        return None
    obj = services.find_object(obj_id)
    if obj is None:
        print(f"Об'єкт з ID {obj_id} не знайдено.")
    return obj


def _show_inspections_and_ask(action):
    """Спільна частина завершення/скасування: список перевірок і запит ID."""
    if not services.inspections:
        print("Перевірок ще немає. Спочатку заплануйте перевірку (пункт 4).")
        return None
    print("Перевірки:")
    for i in services.inspections:
        print(" ", i)
    return _read_id(f"ID перевірки для {action}: ")


# ===== Об'єкти =====

def add_object():
    name = _read_text("Назва об'єкта: ")
    address = _read_text("Адреса: ")
    risk = input("Рівень ризику (низький/середній/високий): ").strip().lower()
    obj, error = services.register_object(name, address, risk)
    if error:
        print("Помилка:", error)
    else:
        print(f"Об'єкт додано. Присвоєно ID: {obj.id}")


def show_objects():
    if not services.objects:
        print("Список об'єктів порожній.")
        return
    print("Список об'єктів:")
    for obj in services.objects:
        print(obj)


def find_object():
    obj = _ask_object()
    if obj:
        print(obj)


def edit_object():
    """Редагування дозволених атрибутів (ID змінювати не можна)."""
    obj = _ask_object()
    if obj is None:
        return
    print("Поточні дані:", obj)
    print("Залиште поле порожнім, щоб не змінювати його.")
    name = _read_text(f"Нова назва [{obj.name}]: ")
    address = _read_text(f"Нова адреса [{obj.address}]: ")
    risk = input(f"Новий рівень ризику [{obj.risk_level}]: ").strip().lower()
    # Порожнє поле = не змінювати
    error = services.update_object(obj, name or None, address or None, risk or None)
    if error:
        print("Помилка:", error, "Зміни не збережено.")
    else:
        print("Об'єкт оновлено:", obj)


def delete_object():
    obj = _ask_object()
    if obj is None:
        return
    refusal = services.check_deletable(obj)
    if refusal:
        print("Видалення заборонено:", refusal)
        return
    print("Буде видалено:", obj)
    if input("Підтвердити видалення? (так/ні): ").strip().lower() == "так":
        services.remove_object(obj)
        print("Об'єкт видалено.")
    else:
        print("Видалення скасовано.")


def load_demo_data():
    print(f"Демо-дані: додано об'єктів — {services.load_demo_data()}.")


# ===== Перевірки =====

def schedule_inspection():
    if not services.objects:
        print("Немає зареєстрованих об'єктів. Спочатку зареєструйте об'єкт.")
        return
    print("Об'єкти:")
    for o in services.objects:
        print(" ", o)
    print("Інспектори:")
    for i in services.inspectors:
        print(" ", i)
    obj_id = input("ID об'єкта: ").strip()
    insp_id = input("ID інспектора: ").strip()
    date_text = input("Дата перевірки (РРРР-ММ-ДД): ").strip()
    if not obj_id.isdigit() or not insp_id.isdigit():
        print("Помилка: ID мають бути цілими числами.")
        return
    inspection, error = services.schedule_inspection(
        int(obj_id), int(insp_id), date_text)
    if error:
        print("Перевірку не заплановано:", error)
    else:
        print("Перевірку заплановано успішно:")
        print(inspection)


def complete_inspection():
    inspection_id = _show_inspections_and_ask("завершення")
    if inspection_id is None:
        return
    result_text = input("Результат перевірки (можна залишити порожнім): ").strip()
    inspection, error = services.complete_inspection(inspection_id, result_text)
    if error:
        print("Перевірку не завершено:", error)
    else:
        print("Перевірку завершено. Статус:", inspection.status)
        print("Результат:", inspection.result)


def cancel_inspection():
    inspection_id = _show_inspections_and_ask("скасування")
    if inspection_id is None:
        return
    inspection, error = services.cancel_inspection(inspection_id)
    if error:
        print("Перевірку не скасовано:", error)
    else:
        print("Перевірку скасовано. Статус:", inspection.status)


# ===== Пошук =====

def search_objects():
    print("Шукати за: 1 - назвою, 2 - адресою, 3 - рівнем ризику")
    strategy = STRATEGIES.get(input("Оберіть критерій: ").strip())
    if strategy is None:
        print("Помилка: невідомий критерій пошуку.")
        return
    query = _read_text(strategy.prompt)
    if not query:
        print("Помилка: запит не може бути порожнім.")
        return
    found = services.search_objects(query, strategy)
    if not found:
        print(f"За запитом «{query}» нічого не знайдено.")
        return
    print(f"Знайдено: {len(found)}")
    for obj in found:
        print(obj)


# ===== Порушення =====

def record_violation():
    done = [i for i in services.inspections if i.status == "проведена"]
    if not done:
        print("Немає проведених перевірок. Спочатку завершіть перевірку (пункт 9).")
        return
    print("Проведені перевірки:")
    for i in done:
        print(" ", i)
    inspection_id = _read_id("ID перевірки: ")
    if inspection_id is None:
        return
    description = _read_text("Опис порушення: ")
    regulation_ref = _read_text("Посилання на норму (можна залишити порожнім): ")
    deadline = input("Строк усунення (РРРР-ММ-ДД): ").strip()
    violation, error = services.register_violation(
        inspection_id, description, regulation_ref, deadline)
    if error:
        print("Порушення не зафіксовано:", error)
    else:
        print("Порушення зафіксовано:")
        print(violation)


def show_overdue_report():
    text = input("Звіт станом на дату (РРРР-ММ-ДД, Enter - сьогодні): ").strip()
    on_date = None
    if text:
        on_date, error = services.parse_date(text)
        if error:
            print("Помилка:", error)
            return
    rows = services.overdue_violations(on_date)
    if not rows:
        print("Прострочених порушень немає.")
        return
    print(f"Прострочені порушення: {len(rows)}")
    for v, days in rows:
        print(v)
        print(f"   прострочено днів: {days}")

