"""Наскрізні (інтеграційні) сценарії: запуск main.py з імітацією вводу користувача.

Запуск: python -m unittest tests/test_integration.py -v
Перевіряється весь ланцюжок меню -> services -> models без підміни модулів.
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUTURE = "2030-01-15"


def run_app(*lines):
    """Запускає програму, подає рядки як ввід, повертає весь вивід."""
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "main.py")],
        input="\n".join(lines) + "\n0\n",
        capture_output=True, text=True, encoding="utf-8", cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        timeout=20,
    )
    return result.stdout


class ScenarioDemoSearchSchedule(unittest.TestCase):
    """Сценарій 1: демо-дані -> пошук -> планування -> завершення перевірки."""

    def test_full_flow(self):
        out = run_app(
            "12",
            "11", "1", "  СкЛаД  ",
            "4", "2", "1", FUTURE,        # школа №5, інспектор 1
            "9", "1", "все гаразд",       # завершити перевірку 1
        )
        self.assertIn("Демо-дані: додано об'єктів — 5.", out)
        self.assertIn("Знайдено: 2", out)
        self.assertIn("Склад Прикарпаття", out)
        self.assertIn("Склад будматеріалів", out)
        self.assertIn("Перевірку заплановано успішно", out)
        self.assertIn("Перевірку завершено. Статус: проведена", out)
        self.assertIn("Результат: все гаразд", out)

    def test_search_by_address_and_risk(self):
        out = run_app("12", "11", "2", "шкільна", "11", "3", "ВИСОКИЙ")
        self.assertIn("Школа №5", out)
        self.assertIn("Знайдено: 2", out)  # два об'єкти з високим ризиком


class ScenarioScheduleCancelDelete(unittest.TestCase):
    """Сценарій 2: правила цілісності між перевірками та видаленням."""

    def test_flow(self):
        out = run_app(
            "12",
            "4", "2", "1", FUTURE,        # заплановано
            "4", "2", "2", FUTURE,        # друга на той самий об'єкт -> помилка
            "8", "2",                     # видалення з запланованою -> заборонено
            "10", "1",                    # скасувати
            "8", "2", "так",              # тепер видалення дозволено
            "2",                          # у списку немає школи
        )
        self.assertIn("вже є запланована перевірка", out)
        self.assertIn("для об'єкта є запланована перевірка", out)
        self.assertIn("Перевірку скасовано. Статус: скасована", out)
        self.assertIn("Об'єкт видалено.", out)
        tail = out.split("Об'єкт видалено.")[1]
        self.assertNotIn("Школа №5", tail)


class ScenarioErrorsAndRules(unittest.TestCase):
    """Сценарій 3: помилки введення та бізнес-правила, програма не падає."""

    def test_errors(self):
        out = run_app(
            "",                                   # порожній пункт меню
            "99",                                 # неправильний пункт
            "1", "Склад", "вул. Тестова, 1", "дуже високий",   # поганий ризик
            "1", "Склад", "вул. Тестова, 1", "низький",        # ок
            "1", "склад", "ВУЛ. ТЕСТОВА, 1", "низький",        # дубль
            "4", "1", "1", "2000-01-01",          # дата в минулому
            "4", "1", "77", FUTURE,               # немає інспектора
            "4", "1", "1", FUTURE,                # ок
            "9", "1", "",                         # завершити без коментаря
            "9", "1", "",                         # повторно -> заборонений перехід
            "10", "1",                            # скасувати проведену -> заборонено
            "3", "abc",                           # ID не число
            "3", "55",                            # ID не існує
        )
        self.assertIn("Помилка: пункт меню не обрано.", out)
        self.assertIn("Неправильний пункт меню", out)
        self.assertIn("Рівень ризику має бути", out)
        self.assertIn("вже зареєстровано", out)
        self.assertIn("не може бути в минулому", out)
        self.assertIn("Інспектора з ID 77 не знайдено", out)
        self.assertIn("Результат: без коментаря", out)
        self.assertIn("Перехід «проведена» -> «проведена» заборонено", out)
        self.assertIn("Перехід «проведена» -> «скасована» заборонено", out)
        self.assertIn("ID має бути цілим числом", out)
        self.assertIn("Об'єкт з ID 55 не знайдено", out)

    def test_high_risk_cannot_be_deleted_and_edit_works(self):
        out = run_app(
            "12",
            "8", "1",                             # високий ризик -> заборонено
            "7", "1", "Склад Карпати", "", "середній",   # редагування
            "11", "1", "карпати",                 # новий пошук знаходить
            "8", "1", "ні",                       # тепер можна, але скасуємо
        )
        self.assertIn("Видалення заборонено: об'єкт має високий рівень ризику", out)
        self.assertIn("Об'єкт оновлено:", out)
        self.assertIn("Знайдено: 1", out)
        self.assertIn("Видалення скасовано.", out)


if __name__ == "__main__":
    unittest.main()
