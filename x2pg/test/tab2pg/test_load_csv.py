import unittest
from os.path import join

import x2pg._tab2pg.load_csv as load_csv
from x2pg import paths, tabular_files
from x2pg.db import PG_NULL


class TestLoadCsv(unittest.TestCase):

    def test_skip_rows_after_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_skip_no_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_skip_rows_before_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test2.csv"),
            skiprows=2,
            skipfooter=2,
            header_row=2
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_skip_rows_around_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            header_row=2
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_use_cols(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            use_cols=["col1", 2]
        ))
        assert rows == [["1", "3"], ["4", "6"]], f"{rows}"

    def test_row_mapper(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            use_cols=["col1", 2],
            row_mapper=lambda row: tuple(cell * 2 for cell in row.values())
        ))
        assert rows == [("11", "33"), ("44", "66")], f"{rows}"

    def test_col_mappings(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            row_mapper={"col1": lambda val: val + 'a',
                        "col3": lambda val: val + 'b'}
        ))
        assert rows == [("1a", "2", "3b"), ("4a", "5", "6b")], f"{rows}"

    def test_col_mappings_with_excel_names(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            header_row=2,
            row_mapper={"A": lambda val: val + 'a',
                        "C": lambda val: val + 'b'}
        ))
        assert rows == [("1a", "2", "3b"), ("4a", "5", "6b")], f"{rows}"

    def test_col_mappings_with_excel_names_without_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            row_mapper={"A": lambda val: val + 'a',
                        "C": lambda val: val + 'b'}
        ))
        assert rows == [("1a", "2", "3b"), ("4a", "5", "6b")], f"{rows}"

    def test_col_mappings_without_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            row_mapper={0: lambda val: val + 'a',
                        2: lambda val: val + 'b'}
        ))
        assert rows == [("1a", "2", "3b"), ("4a", "5", "6b")], f"{rows}"

    def test_no_skip_no_header(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test4.csv"),
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_use_excel_col_keys(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test3.csv"),
            skiprows=4,
            skipfooter=2,
            use_cols=["A", "C"]
        ))
        assert rows == [["1", "3"], ["4", "6"]], f"{rows}"

    def test_use_cols_works_with_header_row_0(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            use_cols=["col1"]
        ))
        assert rows == [["1"], ["4"]], f"{rows}"

    def test_distinct_on(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test-distinct-on.csv"),
            header_row=0,
            distinct_on="key",
            skipfooter=1,
        ))
        assert rows == [['a', "1", "2"], ['b', "3", "4"], ['c', "5", "6"]], f"{rows}"

    def test_already_open_file(self):
        with open(join(paths.TEST_DATA_DIR, "test1.csv")) as f:
            rows = list(load_csv.load(
                f,
                skiprows=3,
                skipfooter=2,
                header_row=0
            ))
            assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_ignore_unrecognised_kwargs(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            sheet="sheetname"
        ))
        assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"

    def test_missing_cols(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test-missing-cols.csv"),
            header_row=0,
        ))
        assert rows == [["1", "2", "3"], ["4", PG_NULL, PG_NULL], ["5", "6", "7"]], f"{rows}"

    def test_missing_cols_with_use_cols(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test-missing-cols.csv"),
            header_row=0,
            use_cols=["col3"]
        ))
        assert rows == [["3"], [PG_NULL], ["7"]], f"{rows}"

    def test_with_files_generator(self):
        count = 0
        for file in tabular_files(join(paths.TEST_DATA_DIR, "test1.csv"), encoding='utf-8'):
            rows = list(load_csv.load(
                file,
                skiprows=3,
                skipfooter=2,
                header_row=0,
            ))
            assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"
            count += 1
        assert count == 1

    def test_with_files_generator_zipped(self):
        count = 0
        for file in tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), encoding='utf-8'):
            fname = file.name
            if not fname.endswith(".csv"):
                continue
            rows = list(load_csv.load(
                file,
                skiprows=3,
                skipfooter=2,
                header_row=0,
            ))
            assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"
            count += 1
        assert count == 1

    def test_filtering(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            row_filter=lambda row: row['col1'] == "1"
        ))
        assert rows == [["1", "2", "3"]], f"{rows}"

    def test_filtering_without_headers(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            row_filter=lambda row: row[0] == "1"
        ))
        assert rows == [["1", "2", "3"]], f"{rows}"

    def test_col_filtering(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            row_filter={'col1': lambda val: val == "1"}
        ))
        assert rows == [["1", "2", "3"]], f"{rows}"

    def test_col_filtering_with_multiple_cols(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            header_row=0,
            row_filter={'col1': lambda val: val == "1",
                        'col2': lambda val: val == "5"}
        ))
        assert rows == [], f"{rows}"

    def test_col_filtering_without_headers(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "test1.csv"),
            skiprows=3,
            skipfooter=2,
            row_filter={0: lambda val: val == "1"}
        ))
        assert rows == [["1", "2", "3"]], f"{rows}"

    def test_nulls(self):
        rows = list(load_csv.load(
            join(paths.TEST_DATA_DIR, "testnulls.csv"),
            header_row=0,
            nulls=[" ", "N/A"]
        ))
        assert rows == [["1", PG_NULL, "3"], ["4", "5", PG_NULL]], f"{rows}"
