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
