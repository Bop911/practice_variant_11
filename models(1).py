"""Класи предметної області (за діаграмою docs/class-diagram.png)."""

from datetime import date


class FireObject:
    """Будівля або приміщення, що підлягає перевірці."""

    def __init__(self, id, name, address, owner, category_risk, registered_date=None):
        self.id = id
        self.name = name
        self.address = address
        self.owner = owner
        self.category_risk = category_risk
        self.registered_date = registered_date or date.today()
        self.inspections = []

    def __str__(self):
        return (f"Об'єкт №{self.id}: {self.name}, {self.address}, "
                f"власник: {self.owner}, ризик: {self.category_risk}, "
                f"зареєстрований: {self.registered_date:%d.%m.%Y}")

    def register(self, objects):
        """Додає об'єкт у список, якщо такої пари «назва + адреса» ще немає."""
        for item in objects:
            if (item.name, item.address) == (self.name, self.address):
                return False
        objects.append(self)
        return True

    def update(self, name=None, address=None, owner=None, category_risk=None):
        self.name = name or self.name
        self.address = address or self.address
        self.owner = owner or self.owner
        self.category_risk = category_risk or self.category_risk

    def can_be_deleted(self):
        return not self.inspections

    def delete(self, objects):
        if self in objects and self.can_be_deleted():
            objects.remove(self)
            return True
        return False

    def find(self, text):
        """Чи містить назва, адреса або категорія ризику заданий текст."""
        text = text.lower()
        fields = (self.name, self.address, self.category_risk)
        return any(text in field.lower() for field in fields)


class Inspector:
    """Працівник, який проводить перевірки."""

    def __init__(self, id, full_name, position, phone):
        self.id = id
        self.full_name = full_name
        self.position = position
        self.phone = phone
        self.busy_dates = []

    def __str__(self):
        return (f"Інспектор №{self.id}: {self.full_name}, "
                f"{self.position}, тел. {self.phone}")

    def register(self, inspectors):
        if any(item.id == self.id for item in inspectors):
            return False
        inspectors.append(self)
        return True

    def is_free(self, day):
        return day not in self.busy_dates
