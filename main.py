"""Консольне меню програми обліку пожежних об'єктів."""
import console

# Пункт меню -> (підпис, обробник). None — функція ще не реалізована.
MENU = {
    "1": ("Зареєструвати об'єкт", console.add_object),
    "2": ("Переглянути список об'єктів", console.show_objects),
    "3": ("Знайти об'єкт за ID", console.find_object),
    "4": ("Запланувати перевірку", console.schedule_inspection),
    "5": ("Зафіксувати порушення", console.record_violation),
    "6": ("Звіт про прострочені порушення", console.show_overdue_report),
    "7": ("Редагувати об'єкт", console.edit_object),
    "8": ("Видалити об'єкт", console.delete_object),
    "9": ("Завершити перевірку", console.complete_inspection),
    "10": ("Скасувати перевірку", console.cancel_inspection),
    "11": ("Пошук об'єктів (назва / адреса / ризик)", console.search_objects),
    "12": ("Завантажити демо-дані", console.load_demo_data),
}


def print_menu():
    print("\nМеню:")
    for key, (title, _) in MENU.items():
        print(f"{key}. {title}")
    print("0. Вихід")


def main():
    while True:
        print_menu()
        choice = input("Оберіть пункт меню: ").strip()
        if choice == "":
            print("Помилка: пункт меню не обрано.")
        elif choice == "0":
            print("Роботу програми завершено.")
            break
        elif choice not in MENU:
            print("Неправильний пункт меню")
        else:
            handler = MENU[choice][1]
            if handler is None:
                print("Функція буде реалізована пізніше")
            else:
                handler()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C або закритий ввід: коректне завершення без помилки
        print("\nРоботу програми перервано користувачем.")
