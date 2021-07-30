import unittest
from typing import List

from x2pg._tab2pg import util


class TestUtil(unittest.TestCase):

    def _parameterised_test(self, mapping: List[tuple], fn):
        for tup in mapping:
            with self.subTest():
                expected = tup[-1]
                actual = fn(*tup[:-1])
                assert expected == actual, f"\nExpected: {expected}\nActual  : {actual}"

    def test_excel_col_indexing(self):
        self._parameterised_test([
            ("A", 0),
            ("C", 2),
            ("Z", 25),
            ("AA", 26),
            ("AZ", 51),
            ("BZ", 77),
            ("ZZ", 701),
            ("AAA", 702),
            ("AAAA", False, None),
        ],
        util.excel_col)

    def test_excel_slice_indexing(self):
        self._parameterised_test([
            ("A:A", slice(0, 1)),
            ("A:C", slice(0, 3)),
            ("C:Z", slice(2, 26)),
            ("AA:AZ", slice(26, 52)),
            ("AZ:BZ", slice(51, 78)),
            ("BQ:CP", slice(68, 94)),
            ("A:ZZ", slice(0, 702)),
            ("ZZ:A", slice(701, None, -1)),
            ("ZZ:B", slice(701, 0, -1)),
            ("AAA", False, None),
        ],
        util.excel_slice)

    def test_excel_range_indexing(self):
        self._parameterised_test([
            ("A:A", range(0, 1)),
            ("A:C", range(0, 3)),
            ("C:Z", range(2, 26)),
            ("AA:AZ", range(26, 52)),
            ("AZ:BZ", range(51, 78)),
            ("BQ:CP", range(68, 94)),
            ("A:ZZ", range(0, 702)),
            ("ZZ:A", range(701, -1, -1)),
            ("ZZ:B", range(701, 0, -1)),
            ("AAA", False, None),
        ],
        util.excel_range)

    def test_postcode_fixing(self):
        self._parameterised_test([
            ("AA9A9AA", "AA9A 9AA"),
            ("A9A9AA", "A9A 9AA"),
            ("A99AA", "A9 9AA"),
            ("A999AA", "A99 9AA"),
            ("AA99AA", "AA9 9AA"),
            ("AA999AA", "AA99 9AA"),
            (" AA999AA ", "AA99 9AA"),
            ("AL 1 3ST", "AL1 3ST"),
            ("AL1 3ST", "AL1 3ST"),
            ("AL11 3ST", "AL11 3ST"),
            ("B 19 3LY", "B19 3LY"),
            ("B19 3LY", "B19 3LY"),
            ("L  1 4EW", "L1 4EW"),
            (" L  1 4 E W ", "L1 4EW"),
            ("L1 4EW", "L1 4EW"),
            # The only currently-valid postcode where the first half is all alphabetical:
            ("GIR 0AA", "GIR 0AA"),
            ("GIR0AA", "GIR 0AA"),
            ("AAA", None),
            ("AAA AAA", None),
            ("11A A11", None),
            ("SL3`8GH", "SL3 8GH"),
            ("PR45BN.", "PR4 5BN"),
        ], util.fix_postcode)

    def test_translate_col(self):
        self._parameterised_test([
            (["col1", "col2"], "A", (0, "col1")),
            (["col1", "col2"], "C", (2, "C")),
            (["col1", "col2"], 0, (0, "col1")),
            (["col1", "col2"], 2, (2, "2")),
            (["col1", "col2"], "col1", (0, "col1")),
            (None, "A", (0, "A")),
            (None, 0, (0, "0")),
        ], util.translate_col)

    def test_row_mapper_from_col_mappings(self):
        def col_map_fn(val):
            return val + 'a'

        def wrapper(col_mappings, headers, row):
            mapper = util.row_mapper_from_col_mappings(col_mappings, headers)
            return mapper(row)

        self._parameterised_test([
            ({'A': col_map_fn}, ['col1'], {'col1': 'b'}, ('ba',)),
            ({0: col_map_fn}, ['col1'], {'col1': 'b'}, ('ba',)),
            ({'B': col_map_fn}, ['col1'], {'B': 'b'}, ('ba',)),
            ({1: col_map_fn}, ['col1'], {'1': 'b'}, ('ba',)),
            ({'A': col_map_fn}, None, ('b',), ('ba',)),
            ({0: col_map_fn}, None, ('b',), ('ba',)),
        ], wrapper)
