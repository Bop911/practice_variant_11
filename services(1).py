"""Функції системи та приклади використання класів."""

import importlib
from datetime import date

models = importlib.import_module("models(1)")

NOT_IMPLEMENTED = "Функція буде реалізована пізніше"


def add_object():
    print(NOT_IMPLEMENTED)


def show_objects():
    print(NOT_IMPLEMENTED)


def find_object():
    print(NOT_IMPLEMENTED)


def plan_inspection():
    print(NOT_IMPLEMENTED)


def register_violation():
    print(NOT_IMPLEMENTED)


def show_overdue_violations():
    print(NOT_IMPLEMENTED)


def demo():
    """Створює приклади об'єктів і викликає їхні методи."""
    objects = []
    inspectors = []

    school = models.FireObject(1, "Ліцей №1", "вул. Шевченка, 10",
                               "Міська рада", "високий")
    shop = models.FireObject(2, "Магазин «Продукти»", "вул. Франка, 5",
                             "ФОП Іваненко І. І.", "середній")
    inspector = models.Inspector(1, "Петренко Олег Іванович",
                                 "інспектор", "0501234567")

    print("Реєстрація ліцею:", school.register(objects))
    print("Реєстрація магазину:", shop.register(objects))
    print("Повторна реєстрація ліцею:", school.register(objects))
    print("Реєстрація інспектора:", inspector.register(inspectors))

    print(school)
    print(shop)
    print(inspector)

    shop.update(category_risk="низький")
    print("Після оновлення:", shop)

    print("Пошук «шевченка»:")
    for item in objects:
        if item.find("шевченка"):
            print(item)

    print("Інспектор вільний сьогодні:", inspector.is_free(date.today()))
    print("Магазин видалено:", shop.delete(objects))
    print("Залишилося об'єктів:", len(objects))


if __name__ == "__main__":
    demo()
