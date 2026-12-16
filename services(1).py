"""Логіка роботи з об'єктами: зберігання у списку Python, додавання, перегляд."""
import importlib.util
import os


def _load(filename, name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FireObject = _load("models(1).py", "models").FireObject

objects = []      # сховище об'єктів (список Python)
_next_id = 1      # лічильник ідентифікаторів


def add_object(name, address, risk_level):
    """Створює об'єкт з унікальним ID і додає його до списку."""
    global _next_id
    obj = FireObject(_next_id, name, address, risk_level)
    _next_id += 1
    objects.append(obj)
    return obj


def add_object_from_console():
    name = input("Назва об'єкта: ").strip()
    address = input("Адреса: ").strip()
    risk_level = input("Рівень ризику (низький/середній/високий): ").strip()
    if not name or not address or not risk_level:
        print("Помилка: усі поля мають бути заповнені.")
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
