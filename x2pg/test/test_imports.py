import unittest


class ImportsTestCase(unittest.TestCase):

    def test_imports(self):
        from x2pg import ogr2pg
        from x2pg import tab2pg
        from x2pg import db
