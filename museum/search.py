import re

from django.db.models import CharField, TextField
from django.db.models.lookups import IContains, IRegex, IStartsWith


class SQLiteTextSearch:
    """SQLite's LIKE ignores case only for ASCII. Django's REGEXP supports Cyrillic."""

    prefix = ''

    def as_sqlite(self, compiler, connection):
        if isinstance(self.rhs, str):
            pattern = self.prefix + re.escape(self.rhs)
            return IRegex(self.lhs, pattern).as_sql(compiler, connection)
        return super().as_sql(compiler, connection)


class UnicodeContains(SQLiteTextSearch, IContains):
    pass


class UnicodeStartsWith(SQLiteTextSearch, IStartsWith):
    prefix = '^'


def register_text_search():
    for field in (CharField, TextField):
        field.register_lookup(UnicodeContains)
        field.register_lookup(UnicodeStartsWith)
