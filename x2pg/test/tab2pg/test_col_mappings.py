import unittest
from typing import List

from x2pg import db
from x2pg._tab2pg import col_mappings


class TestUtil(unittest.TestCase):

    def _parameterised_test(self, mapping: List[tuple], fn):
        for tup in mapping:
            with self.subTest():
                expected = tup[-1]
                actual = fn(*tup[:-1])
                assert expected == actual, f"\nExpected: {expected}\nActual  : {actual}"

    def test_x_if(self):
        self._parameterised_test([
            ('a', 'b', ('', ' '), 'a'),
            ('', 'b', ('', ' '), 'b'),
            (' ', 'b', ('', ' '), 'b'),
        ], col_mappings.x_if)

    def test_null_if(self):
        self._parameterised_test([
            ('a', ('', ' '), 'a'),
            ('', ('', ' '), db.PG_NULL),
            (' ', ('', ' '), db.PG_NULL),
        ], col_mappings.null_if)

    def test_nullable_bool(self):
        self._parameterised_test([
            ('Y', ('Y', 'y'), ('N', 'n'), ('', ' '), True),
            ('y', ('Y', 'y'), ('N', 'n'), ('', ' '), True),
            ('N', ('Y', 'y'), ('N', 'n'), ('', ' '), False),
            ('n', ('Y', 'y'), ('N', 'n'), ('', ' '), False),
            ('', ('Y', 'y'), ('N', 'n'), ('', ' '), db.PG_NULL),
            (' ', ('Y', 'y'), ('N', 'n'), ('', ' '), db.PG_NULL),
        ], col_mappings.nullable_bool)

    def test_map_array(self):
        self._parameterised_test([
            ('', ('', 'N/A'), '{}'),
            ('N/A', ('', 'N/A'), '{}'),
            ('""', ('', 'N/A'), '{}'),
            ('a|b', ('', 'N/A'), '{"a","b"}'),
            ('a | b', ('', 'N/A'), '{"a","b"}'),
            ('a | b | |', ('', 'N/A'), '{"a","b"}'),
            ('a | b | N/A |', ('', 'N/A'), '{"a","b"}'),
            ('a | b ||', ('', 'N/A'), '{"a","b"}'),
            ('a | b | | c |', ('', 'N/A'), '{"a","b","c"}'),
            ('"a" | "b"', ('', 'N/A'), '{"a","b"}'),
            ('"a | b |"', ('', 'N/A'), '{"a","b"}'),
            ('a,|b', ('', 'N/A'), '{"a,","b"}'),
        ], col_mappings.map_array)

    def test_map_with_dict(self):
        self._parameterised_test([
            ('a', {'a': '1', 'b': '2'}, '1'),
            ('b', {'a': '1', 'b': '2'}, '2'),
        ], col_mappings.map_with_dict)
