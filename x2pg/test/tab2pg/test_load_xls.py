import unittest
from os.path import join

from x2pg import paths, tabular_files
import x2pg._tab2pg.load_xls as load_xls


class TestLoadXls(unittest.TestCase):

    def test_skip_rows_after_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test1.xls"),
            skiprows=3,
            skipfooter=2,
            header_row=0
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_skip_no_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test1.xls"),
            skiprows=3,
            skipfooter=2,
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_skip_rows_before_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test2.xls"),
            skiprows=2,
            skipfooter=2,
            header_row=2
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_skip_rows_around_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_use_cols(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            use_cols=["col1", 2]
        ))
        assert rows == [(1, 3), (4, 6)], f"{rows}"

    def test_use_cols_without_first(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            use_cols=[2]
        ))
        assert rows == [(3,), (6,)], f"{rows}"

    def test_row_mapper(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            use_cols=["col1", 2],
            row_mapper=lambda row: tuple(cell * 2 for cell in row.values())
        ))
        assert rows == [(2, 6), (8, 12)], f"{rows}"

    def test_row_mapper_without_headers(self):
        def row_mapper(row):
            return tuple(cell * 2 for cell in row)
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            map_rows_with_headers=False,
            use_cols=["col1", 2],
            row_mapper=row_mapper
        ))
        assert rows == [(2, 6), (8, 12)], f"{rows}"

    def test_col_mappings(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            row_mapper={"col1": lambda val: str(val) + 'a',
                        "col3": lambda val: str(val) + 'b'}
        ))
        assert rows == [("1a", 2, "3b"), ("4a", 5, "6b")], f"{rows}"

    def test_col_mappings_with_excel_names(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            row_mapper={"A": lambda val: str(val) + 'a',
                        "C": lambda val: str(val) + 'b'}
        ))
        assert rows == [("1a", 2, "3b"), ("4a", 5, "6b")], f"{rows}"

    def test_col_mappings_with_excel_names_and_non_header_mapper(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            map_rows_with_headers=False,
            row_mapper={"A": lambda val: str(val) + 'a',
                        "C": lambda val: str(val) + 'b'}
        ))
        assert rows == [("1a", 2, "3b"), ("4a", 5, "6b")], f"{rows}"

    def test_col_mappings_with_excel_names_without_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            row_mapper={"A": lambda val: str(val) + 'a',
                        "C": lambda val: str(val) + 'b'}
        ))
        assert rows == [("1a", 2, "3b"), ("4a", 5, "6b")], f"{rows}"

    def test_col_mappings_without_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            row_mapper={0: lambda val: str(val) + 'a',
                        2: lambda val: str(val) + 'b'}
        ))
        assert rows == [("1a", 2, "3b"), ("4a", 5, "6b")], f"{rows}"

    def test_no_skip_no_header(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test4.xls"),
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_use_excel_col_keys(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test3.xls"),
            skiprows=4,
            skipfooter=2,
            use_cols=["A", "C"]
        ))
        assert rows == [(1, 3), (4, 6)], f"{rows}"

    def test_distinct_on(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test-distinct-on.xls"),
            header_row=0,
            distinct_on="key"
        ))
        assert rows == [('a', 1, 2), ('b', 3, 4), ('c', 5, 6)], f"{rows}"

    def test_already_open_file(self):
        with open(join(paths.TEST_DATA_DIR, "test1.xls"), 'rb') as f:
            rows = list(load_xls.load(
                f,
                skiprows=3,
                skipfooter=2,
                header_row=0
            ))
            assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_ignore_unrecognised_kwargs(self):
        rows = list(load_xls.load(
            join(paths.TEST_DATA_DIR, "test1.xls"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            encoding="blah"
        ))
        assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_with_files_generator(self):
        count = 0
        for file in tabular_files(join(paths.TEST_DATA_DIR, "test1.xls"), encoding=None):
            rows = list(load_xls.load(
                file,
                skiprows=3,
                skipfooter=2,
                header_row=0,
            ))
            assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"
            count += 1
        assert count == 1

    def test_with_files_generator_zipped(self):
        count = 0
        for file in tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), encoding=None):
            fname = file.name
            if not fname.endswith(".xls"):
                continue
            rows = list(load_xls.load(
                file,
                skiprows=3,
                skipfooter=2,
                header_row=0,
            ))
            assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"
            count += 1
        assert count == 1
