"""Моделі даних системи обліку перевірок пожежної безпеки."""

from dataclasses import dataclass
from datetime import date


@dataclass
class InspectionObject:
    """Об'єкт, що підлягає перевірці."""

    id: int
    name: str
    address: str
    owner: str
    category_risk: str
    registered_date: date


@dataclass
class Inspector:
    """Працівник, який проводить перевірки."""

    id: int
    full_name: str
    position: str
    phone: str


@dataclass
class Inspection:
    """Запланована або проведена перевірка."""

    id: int
    object_id: int
    inspector_id: int
    planned_date: date
    type: str
    status: str = "запланована"
    actual_date: date | None = None
    result: str = ""


@dataclass
class Violation:
    """Порушення, виявлене під час перевірки."""

    id: int
    inspection_id: int
    description: str
    regulation_ref: str
    deadline: date
    status: str = "виявлено"
    fixed_date: date | None = None
