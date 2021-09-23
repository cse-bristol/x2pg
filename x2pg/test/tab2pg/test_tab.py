import re
import unittest
from os.path import join, basename

import x2pg.paths as paths
import x2pg._tab2pg.tab as tab
import x2pg._tab2pg.load_csv as load_csv
import x2pg._tab2pg.load_xlsx as load_xlsx
from x2pg._tab2pg import load_xls


class TestTab2Pg(unittest.TestCase):

    def test_zip_file_iteration(self):
        for file in tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), encoding='utf-8'):
            fname = file.name
            assert fname in ('test1.csv', 'test1.xlsx', 'test1.xls')

            if fname == 'test1.csv':
                rows = list(load_csv.load(
                    file,
                    skiprows=3,
                    skipfooter=2,
                    header_row=0
                ))
                assert rows == [["1", "2", "3"], ["4", "5", "6"]], f"{rows}"
            elif fname == 'test1.xlsx':
                rows = list(load_xlsx.load(
                    file,
                    skiprows=3,
                    skipfooter=2,
                    header_row=0
                ))
                assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"
            elif fname == 'test1.xls':
                rows = list(load_xls.load(
                    file,
                    skiprows=3,
                    skipfooter=2,
                    header_row=0
                ))
                assert rows == [(1, 2, 3), (4, 5, 6)], f"{rows}"

    def test_skipping_with_pattern(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), pattern='.*csv'))
        assert len(files) == 1
        assert files[0].name == 'test1.csv'

    def test_skipping_with_re_pattern(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), pattern=re.compile('.*csv')))
        assert len(files) == 1
        assert files[0].name == 'test1.csv'

    def test_no_skipping(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip")))
        assert len(files) == 3
        assert files[0].name == 'test1.csv'
        assert files[1].name == 'test1.xls'
        assert files[2].name == 'test1.xlsx'

    def test_iterating(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test1.csv")))
        assert len(files) == 1
        assert basename(files[0].name) == "test1.csv", files[0].name

    def test_iterating_file(self):
        with open(join(paths.TEST_DATA_DIR, "test1.csv")) as f:
            files = list(tab.tabular_files(f))
            assert len(files) == 1
            assert basename(files[0].name) == "test1.csv", files[0].name

    def test_iterating_file_list(self):
        with open(join(paths.TEST_DATA_DIR, "test1.csv")) as f:
            files = list(tab.tabular_files([f]))
            assert len(files) == 1
            assert basename(files[0].name) == "test1.csv", files[0].name

    def test_iterating_mixed_list(self):
        with open(join(paths.TEST_DATA_DIR, "test1.csv")) as f:
            files = list(tab.tabular_files([f, join(paths.TEST_DATA_DIR, "test2.csv")]))
            assert len(files) == 2
            assert basename(files[0].name) == "test1.csv", files[0].name
            assert basename(files[1].name) == "test2.csv", files[1].name
