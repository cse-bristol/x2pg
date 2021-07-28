import unittest


class ImportsTestCase(unittest.TestCase):

    def test_imports(self):
        from x2pg import ogr2pg
        from x2pg import tab2pg
        from x2pg import db
        from x2pg import tabular_in_zip
        from x2pg import tabular_files
        from x2pg import types
        from x2pg import col_mappings
