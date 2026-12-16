"""Класи предметної області: пожежний об'єкт, інспектор, перевірка."""


class FireObject:
    def __init__(self, obj_id, name, address, risk_level):
        self.id = obj_id
        self.name = name
        self.address = address
        self.risk_level = risk_level

    def __str__(self):
        return (f"[ID {self.id}] {self.name} | адреса: {self.address} "
                f"| рівень ризику: {self.risk_level}")


class Inspector:
    def __init__(self, inspector_id, full_name, rank):
        self.id = inspector_id
        self.full_name = full_name
        self.rank = rank

    def __str__(self):
        return f"[ID {self.id}] {self.full_name} ({self.rank})"


class Inspection:
    """Перевірка пожежного об'єкта інспектором."""

    def __init__(self, inspection_id, fire_object, inspector, date):
        self.id = inspection_id
        self.fire_object = fire_object
        self.inspector = inspector
        self.date = date
        self.status = "запланована"
        self.result = None  # заповнюється при завершенні перевірки

    def __str__(self):
        return (f"[ID {self.id}] об'єкт: {self.fire_object.name} | "
                f"інспектор: {self.inspector.full_name} | "
                f"дата: {self.date} | статус: {self.status}")
