import unittest
from typing import List, Dict, Union

from x2pg._ogr2pg import _create_command, _set_or_append, _fix_pg_uri_application_name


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
             ['ogr2ogr', '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '/some-file.gpkg', '--config', 'PG_USE_COPY', 'YES']),
            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {"-lco": "GEOMETRY_NAME=geom_4326"},
             ['ogr2ogr', '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '-lco', 'GEOMETRY_NAME=geom_4326', '/some-file.gpkg', '--config', 'PG_USE_COPY', 'YES']),
            ("postgresql://albion_ddl@localhost:5432/albion", "/some-file.gpkg",
             {"-lco": ["GEOMETRY_NAME=geom_4326", "precision=NO"]},
             ['ogr2ogr', '-f', 'PostgreSQL', 'PG:postgresql://albion_ddl@localhost:5432/albion?application_name=x2pg',
              '-lco', 'GEOMETRY_NAME=geom_4326', '-lco', 'precision=NO', '/some-file.gpkg', '--config', 'PG_USE_COPY', 'YES']),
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