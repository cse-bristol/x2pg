import unittest
from os.path import join
from typing import List

from psycopg2.sql import SQL, Literal

from x2pg import db, paths


class DbTest(unittest.TestCase):

    def _parameterised_test(self, mapping: List[dict], fn):
        for test in mapping:
            with self.subTest():
                expected = test.get('expected', None)
                if 'expected' in test:
                    del test['expected']
                actual = fn(**test)
                assert expected == actual, f"\nExpected: {expected}\nActual  : {actual}"

    def setUp(self) -> None:
        try:
            self.pg_conn = db.connect("postgresql://albion_ddl:albion320@localhost:5432/albion")
        except:
            self.pg_conn = None
            print("No test database available - skipping database tests!")

    def test_sql_command_binding(self):
        if self.pg_conn is None:
            return

        base = {"pg_conn": self.pg_conn,
                "result_extractor": lambda res: res[0][0]}

        self._parameterised_test([
            dict(command="SELECT '{not_binding}'", expected='{not_binding}', **base),
            dict(command=SQL("SELECT '{not_binding}'"), expected="{not_binding}", **base),
            dict(command="SELECT {binding}", binding=Literal("bound"), expected="bound", **base),
            dict(command=SQL("SELECT {binding}"), binding=Literal("bound"), expected="bound", **base),
        ], db.sql_command)

    def test_sql_command_prepared_statement_binding(self):
        if self.pg_conn is None:
            return

        base = {"pg_conn": self.pg_conn,
                "result_extractor": lambda res: res[0][0]}

        self._parameterised_test([
            dict(command="SELECT '%(not_binding)s'", expected='%(not_binding)s', **base),
            dict(command=SQL("SELECT '%(not_binding)s'"), expected='%(not_binding)s', **base),
            dict(command="SELECT 5 % 2", expected=1, **base),
            dict(command=SQL("SELECT 5 % 2"), expected=1, **base),
            dict(command="SELECT %(binding)s", bindings={'binding': 'bound'}, expected='bound', **base),
            dict(command=SQL("SELECT %(binding)s"), bindings={'binding': 'bound'}, expected='bound', **base),
            dict(command="SELECT 5 %% 2", bindings={'b': 'b'}, expected=1, **base),
            dict(command=SQL("SELECT 5 %% 2"), bindings={'b': 'b'}, expected=1, **base),
        ], db.sql_command)

    def test_copy_tsv(self):
        if self.pg_conn is None:
            return

        db.sql_command(self.pg_conn, "DROP TABLE IF EXISTS testtable")
        db.sql_command(self.pg_conn, "CREATE TABLE testtable (a int, b int, c int)")
        db.copy_tsv(self.pg_conn, join(paths.TEST_DATA_DIR, "to_copy.tsv"), "testtable")
        count = db.sql_command(self.pg_conn, "SELECT COUNT(*) FROM testtable",
                              result_extractor=lambda res: res[0][0])

        assert count == 2, f"{count} should be 2"

        db.sql_command(self.pg_conn, "DROP TABLE IF EXISTS testtable")
