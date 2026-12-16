"""Патерн Strategy: взаємозамінні критерії пошуку пожежних об'єктів."""


def _norm(text):
    """Нормалізація: зайві пробіли прибираються, регістр не враховується."""
    return " ".join(text.split()).casefold()


class SearchStrategy:
    """Спільний інтерфейс усіх критеріїв пошуку."""

    prompt = "Введіть запит: "

    def matches(self, obj, query):
        """Повертає True, якщо об'єкт відповідає нормалізованому запиту."""
        raise NotImplementedError


class NameSearch(SearchStrategy):
    prompt = "Введіть частину назви: "

    def matches(self, obj, query):
        return query in obj.name.casefold()


class AddressSearch(SearchStrategy):
    prompt = "Введіть частину адреси: "

    def matches(self, obj, query):
        return query in obj.address.casefold()


class RiskSearch(SearchStrategy):
    prompt = "Введіть рівень ризику (низький/середній/високий): "

    def matches(self, obj, query):
        return obj.risk_level.casefold() == query


class ObjectSearcher:
    """Контекст: виконує пошук, не знаючи, за яким саме критерієм."""

    def __init__(self, strategy):
        self.strategy = strategy

    def set_strategy(self, strategy):
        self.strategy = strategy

    def search(self, items, query):
        q = _norm(query)
        if not q:
            return []
        return [o for o in items if self.strategy.matches(o, q)]


# Реєстр критеріїв для меню: новий критерій = новий клас + один рядок тут.
STRATEGIES = {
    "1": NameSearch(),
    "2": AddressSearch(),
    "3": RiskSearch(),
}
