"""Система обліку перевірок пожежної безпеки."""

import importlib
services = importlib.import_module("services(1)")

PROGRAM_NAME = "Система обліку перевірок пожежної безпеки"
VARIANT = 11
AUTHOR = "Семкулич Володимир Михайлович"

MENU = {
    "1": ("Зареєструвати об'єкт", services.add_object),
    "2": ("Переглянути список об'єктів", services.show_objects),
    "3": ("Знайти об'єкт", services.find_object),
    "4": ("Запланувати перевірку", services.plan_inspection),
    "5": ("Зафіксувати порушення", services.register_violation),
    "6": ("Звіт про прострочені порушення", services.show_overdue_violations),
}
EXIT_KEY = "0"


def show_header():
    print("=" * 50)
    print(PROGRAM_NAME)
    print(f"Варіант: {VARIANT}")
    print(f"Автор: {AUTHOR}")
    print("=" * 50)


def show_menu():
    print("\nМеню:")
    for key, (title, _) in MENU.items():
        print(f"{key}. {title}")
    print(f"{EXIT_KEY}. Вихід")


def main():
    show_header()
    while True:
        show_menu()
        try:
            choice = input("Оберіть пункт меню: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == EXIT_KEY:
            break

        if choice in MENU:
            _, action = MENU[choice]
            action()
        else:
            print(f"Неправильний пункт меню. Введіть число від 0 до {len(MENU)}.")

    print("Роботу програми завершено.")


if __name__ == "__main__":
    main()
