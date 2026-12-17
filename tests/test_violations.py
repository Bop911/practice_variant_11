"""Модульні тести порушень: фіксація (FR-6, BR-4, BR-5) і звіт про прострочені (FR-8).

Запуск: python -m unittest discover -s tests -v
Тести працюють із модулем services у пам'яті й не змінюють жодних файлів.
"""
import importlib
import os
import sys
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import services  # noqa: E402

FUTURE = "2030-01-15"


class ViolationTests(unittest.TestCase):
    def setUp(self):
        importlib.reload(services)  # чистий стан для кожного тесту
        self.obj, _ = services.register_object("Склад Карпати", "вул. Тестова, 1", "низький")

    def _held_inspection(self):
        ins, err = services.schedule_inspection(self.obj.id, 1, FUTURE)
        self.assertIsNone(err)
        services.complete_inspection(ins.id, "є порушення")
        return ins

    def test_register_violation_ok(self):
        ins = self._held_inspection()
        v, err = services.register_violation(ins.id, "Захаращено евакуаційний вихід", "п. 2.3", FUTURE)
        self.assertIsNone(err)
        self.assertEqual(v.id, 1)
        self.assertEqual(v.status, "виявлено")
        self.assertIs(v.inspection, ins)

    def test_violation_requires_held_inspection(self):
        ins, _ = services.schedule_inspection(self.obj.id, 1, FUTURE)  # лише запланована
        v, err = services.register_violation(ins.id, "Немає вогнегасників", "", FUTURE)
        self.assertIsNone(v)
        self.assertIn("лише в проведеній перевірці", err)
        self.assertEqual(services.violations, [])

    def test_deadline_not_before_inspection_date(self):
        ins = self._held_inspection()
        v, err = services.register_violation(ins.id, "Немає вогнегасників", "", "2029-12-31")
        self.assertIsNone(v)
        self.assertIn("раніше за дату перевірки", err)

    def test_invalid_fields_rejected(self):
        ins = self._held_inspection()
        self.assertIn("порожнім", services.register_violation(ins.id, "", "", FUTURE)[1])
        self.assertIn("від 5 до 300", services.register_violation(ins.id, "абв", "", FUTURE)[1])
        self.assertIn("Некоректна дата", services.register_violation(ins.id, "Немає вогнегасників", "", "30.01.2030")[1])
        self.assertIn("не знайдено", services.register_violation(99, "Немає вогнегасників", "", FUTURE)[1])
        self.assertEqual(services.violations, [])

    def test_overdue_report(self):
        ins = self._held_inspection()
        v, _ = services.register_violation(ins.id, "Немає вогнегасників", "", FUTURE)
        self.assertEqual(services.overdue_violations(date(2030, 1, 15)), [])  # строк ще не минув
        rows = services.overdue_violations(date(2030, 1, 20))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 5)
        self.assertEqual(v.status, "прострочено")

    def test_object_with_open_violation_not_deletable(self):
        ins = self._held_inspection()
        services.register_violation(ins.id, "Немає вогнегасників", "", FUTURE)
        self.assertEqual(services.check_deletable(self.obj), "для об'єкта є неусунені порушення.")


if __name__ == "__main__":
    unittest.main()
