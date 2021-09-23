import unittest
from os.path import join
from typing import List, Dict, Union

from x2pg import db, paths
from x2pg._ogr2pg import _create_command, _set_or_append, _fix_pg_uri_application_name, \
    ogr2pg


def set_or_append_wrapper(args: Dict[str, Union[str, List[str]]], key: str, val: Union[str, List[str]]):
    _set_or_append(args, key, val)
    return args


class Ogr2ogrTestCase(unittest.TestCase):

    def _parameterised_test(self, mapping: List[tuple], fn):
        for tup in mapping:
            with self.subTest():
                expected = tup[-1]
                actual = fn(*tup[:-1])
                assert expected == actual, f"\nExpected: {expected}\nActual  : {actual}"

    def test_create_command(self):
        self._parameterised_test([
            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {},
             ['ogr2ogr',
              '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '/some-file.gpkg',
              '--config', 'PG_USE_COPY', 'YES']),

            ({"hostname": "localhost",
              "database": "albion",
              "port": 5432,
              "user": "albion_ddl",
              "application_name": "x2pg"}, "/some-file.gpkg",
             {},
             ['ogr2ogr',
              '-f', 'PostgreSQL',
              "PG:hostname='localhost' database='albion' port='5432' user='albion_ddl' application_name='x2pg'",
              '/some-file.gpkg',
              '--config', 'PG_USE_COPY', 'YES']),

            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {'-sql': '"SELECT\n*\n--some comment about the query\nFROM\nblah;"'},
             ['ogr2ogr',
              '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '-sql', 'SELECT\n*\n--some comment about the query\nFROM\nblah;',
              '/some-file.gpkg',
              '--config', 'PG_USE_COPY', 'YES']),

            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {"-lco": "GEOMETRY_NAME=geom_4326"},
             ['ogr2ogr',
              '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '-lco', 'GEOMETRY_NAME=geom_4326',
              '/some-file.gpkg',
              '--config', 'PG_USE_COPY', 'YES']),

            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {"-lco": ["GEOMETRY_NAME=geom_4326", "precision=NO"]},
             ['ogr2ogr',
              '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '-lco', 'GEOMETRY_NAME=geom_4326',
              '-lco', 'precision=NO',
              '/some-file.gpkg',
              '--config', 'PG_USE_COPY', 'YES']),
        ], _create_command)

    def test_set_or_append(self):
        self._parameterised_test([
            ({}, "k", "v", {"k": "v"}),
            ({"k2": "v"}, "k", "v", {"k2": "v", "k": "v"}),
            ({"k": "v1"}, "k", "v2", {"k": ["v1", "v2"]}),
            ({"k": ["v1"]}, "k", "v2", {"k": ["v1", "v2"]}),
            ({"k": ["v1"]}, "k", ["v2"], {"k": ["v1", "v2"]}),
        ], set_or_append_wrapper)

    def test_fix_pg_uri_application_name(self):
        self._parameterised_test([
            ('postgresql://albion_ddl@localhost:5432/albion?application_name=name',
             'postgresql://albion_ddl@localhost:5432/albion?application_name=name'),
            ('host=localhost port=5432 dbname=albion connect_timeout=10',
             'host=localhost port=5432 dbname=albion connect_timeout=10 application_name=x2pg'),
            ('host=localhost port=5432 dbname=albion connect_timeout=10 application_name=name',
             'host=localhost port=5432 dbname=albion connect_timeout=10 application_name=name'),
            ('postgresql://albion_ddl@localhost:5432/albion',
             'postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg'),
            ('postgresql://albion_ddl@localhost:5432/albion?a=b',
             'postgresql://albion_ddl@localhost:5432/albion?a=b&application_name=x2pg'),
        ], _fix_pg_uri_application_name)


class Ogr2OgrDbTestCase(unittest.TestCase):

    def _assertCount(self, expected: int):
        count = db.sql_command(self.pg_conn,
                               "SELECT COUNT(*) FROM test_ogr",
                               result_extractor=lambda row: row[0][0])
        assert count == expected, f"\nExpected: {expected}\nActual  : {count}"

    def _assertFormatLoads(self, format: str):
        if self.pg_conn is None:
            return

        with self.subTest():
            ogr2pg(db_config=self.pg_uri,
                   file_path=join(paths.TEST_DATA_DIR, f"test_ogr.{format}"),
                   table="test_ogr",
                   geom_type="POLYGON",
                   append=False)

            self._assertCount(10)

    def setUp(self) -> None:
        try:
            self.pg_uri = "postgresql://albion_ddl:albion320@localhost:5432/albion"
            self.pg_conn = db.connect(self.pg_uri)
        except:
            self.pg_conn = None
            print("No test database available - skipping database tests!")

    def tearDown(self) -> None:
        if self.pg_conn is None:
            return
        db.sql_command(self.pg_conn, "DROP TABLE IF EXISTS test_ogr")

    def test_formats(self):
        self._assertFormatLoads("gpkg")
        self._assertFormatLoads("geojson")
        self._assertFormatLoads("gz")
        self._assertFormatLoads("zip")
