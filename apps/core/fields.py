import re

from rest_framework import serializers


class MonthDateField(serializers.DateField):
    """Accepte 'YYYY-MM' (jour = 01) en entrée, sérialise 'YYYY-MM'."""

    _re = re.compile(r"^\d{4}-\d{2}$")

    def to_internal_value(self, value):
        if isinstance(value, str) and self._re.match(value):
            value = f"{value}-01"
        return super().to_internal_value(value)

    def to_representation(self, value):
        if value is None:
            return None
        return value.strftime("%Y-%m")
