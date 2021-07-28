import re
import unittest
from os.path import join

import x2pg.paths as paths
import x2pg._tab2pg.tab as tab
import x2pg._tab2pg.load_csv as load_csv
import x2pg._tab2pg.load_xlsx as load_xlsx


class TestTab2Pg(unittest.TestCase):

    def test_zip_file_iteration(self):
        for file, fname in tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), 'utf-8'):
            assert fname in ('test1.csv', 'test1.xlsx')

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

    def test_skipping_with_pattern(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), pattern='.*csv'))
        assert len(files) == 1
        assert files[0][1] == 'test1.csv'

    def test_skipping_with_re_pattern(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip"), pattern=re.compile('.*csv')))
        assert len(files) == 1
        assert files[0][1] == 'test1.csv'

    def test_no_skipping(self):
        files = list(tab.tabular_files(join(paths.TEST_DATA_DIR, "test.zip")))
        assert len(files) == 2
        assert files[0][1] == 'test1.csv'
        assert files[1][1] == 'test1.xlsx'
