"""Консольне меню програми обліку пожежних об'єктів."""
import importlib.util
import os


def _load(filename, name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


services = _load("services.py", "services")


def print_menu():
    print("\nМеню:")
    print("1. Зареєструвати об'єкт")
    print("2. Переглянути список об'єктів")
    print("3. Знайти об'єкт")
    print("4. Запланувати перевірку")
    print("5. Зафіксувати порушення")
    print("6. Звіт про прострочені порушення")
    print("7. Редагувати об'єкт")
    print("8. Видалити об'єкт")
    print("9. Завершити перевірку")
    print("10. Скасувати перевірку")
    print("10. Скасувати перевірку")
    print("11. Пошук об'єктів за назвою")
    print("12. Завантажити демо-дані")
    print("0. Вихід")


def main():
    while True:
        print_menu()
        choice = input("Оберіть пункт меню: ").strip()
        if choice == "":
            print("Помилка: пункт меню не обрано.")
        elif choice == "1":
            services.add_object_from_console()
        elif choice == "2":
            services.show_objects()
        elif choice == "3":
            services.find_object_from_console()
        elif choice == "7":
            services.edit_object_from_console()
        elif choice == "8":
            services.delete_object_from_console()
        elif choice == "4":
            services.schedule_inspection_from_console()
        elif choice == "9":
            services.complete_inspection_from_console()
        elif choice == "10":
            services.cancel_inspection_from_console()
        elif choice == "11":
            services.search_objects_from_console()
        elif choice == "12":
            services.load_demo_data()
        elif choice in ("5", "6"):
            print("Функція буде реалізована пізніше")
        elif choice == "0":
            print("Роботу програми завершено.")
            break
        else:
            print("Неправильний пункт меню")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C або закритий ввід: коректне завершення без помилки
        print("\nРоботу програми перервано користувачем.")
