"""Database helper functions"""
from contextlib import contextmanager
from typing import List, Union

import psycopg2
from psycopg2.sql import SQL, Identifier, Composed, Literal

PG_NULL = "\\N"


def sql_command(pg_conn, command: Union[str, Composed], bindings: dict = None, result_extractor=None, **kwargs):
    """
    Execute a SQL command, with optional named prepared-statement bindings
    (https://www.psycopg.org/docs/usage.html#query-parameters).

    The SQL will be interpolated with the keyword args in the standard psycopg2 way
    (https://www.psycopg.org/docs/sql.html#module-psycopg2.sql).
    """
    with pg_conn.cursor() as cursor:
        if len(kwargs) != 0:
            if isinstance(command, str):
                command = SQL(command).format(**kwargs)
            else:
                command = command.format(**kwargs)

        if bindings is not None:
            cursor.execute(command, bindings)
        else:
            cursor.execute(command)
        pg_conn.commit()
        if result_extractor is not None:
            return result_extractor(cursor.fetchall())


def sql_script(pg_conn, script_name: str, bindings: dict = None, **kwargs):
    """
    Run one of the SQL scripts in the `sql` directory, with optional named
    prepared-statement bindings (https://www.psycopg.org/docs/usage.html#query-parameters).

    The SQL will be interpolated with the keyword args in the standard psycopg2 way
    (https://www.psycopg.org/docs/sql.html#module-psycopg2.sql).
    """
    with open(script_name) as schema_file:
        sql_command(pg_conn, schema_file.read(), bindings, **kwargs)


def copy_tsv(pg_conn, file_name: str, table: str, cols: List[str] = None, sep='\t', null=PG_NULL, encoding='utf-8'):
    """
    Using the postgres COPY command, load data into a table from a TSV file.

    `cols` should only be specified if not all columns need copying.

    The file should not have a header.
    """
    with pg_conn.cursor() as cursor, open(file_name, encoding=encoding) as f:
        if cols is None:
            copy_sql = SQL("COPY {table} FROM stdin (DELIMITER {sep}, NULL {null})").format(
                table=Identifier(*table.split(".")),
                sep=Literal(sep),
                null=Literal(null))
        else:
            copy_sql = SQL("COPY {table} ({cols}) FROM stdin (DELIMITER {sep}, NULL {null})").format(
                table=Identifier(*table.split(".")),
                cols=SQL(',').join([Identifier(col) for col in cols]),
                sep=Literal(sep),
                null=Literal(null))

        cursor.copy_expert(copy_sql, f)
        pg_conn.commit()


def copy_csv(pg_conn, file_name: str, table: str, cols: List[str] = None, encoding='utf-8', header: bool = True):
    """
    Using the postgres COPY command, load data into a table from a CSV file.

    `cols` should only be specified if not all columns need copying. These are column names from "table".
    """
    with pg_conn.cursor() as cursor, open(file_name, encoding=encoding) as f:
        header_str: str = ")"
        if header:
            header_str = ", HEADER)"
        if cols is None:
            copy_sql = SQL("COPY {} FROM stdin (FORMAT 'csv'" + header_str).format(Identifier(*table.split(".")))
        else:
            copy_sql = SQL("COPY {table} ({cols}) FROM stdin (FORMAT 'csv'" + header_str).format(
                table=Identifier(*table.split(".")),
                cols=SQL(',').join([Identifier(col) for col in cols]))

        cursor.copy_expert(copy_sql, f)
        pg_conn.commit()


def to_csv(pg_conn, file_name: str, table: str, encoding='utf-8'):
    """Using the postgres COPY command, export a table to a CSV file."""
    with pg_conn.cursor() as cursor, open(file_name, 'w', encoding=encoding) as f:
        copy_sql = SQL("COPY {} TO stdin (FORMAT 'csv', HEADER)").format(Identifier(*table.split(".")))
        cursor.copy_expert(copy_sql, f)
        pg_conn.commit()


def command_to_csv(pg_conn, file_name: str, command: str, encoding='utf-8', **kwargs):
    """Using the postgres COPY command, export the output of a SQL command to a CSV file."""
    with pg_conn.cursor() as cursor, open(file_name, 'w', encoding=encoding) as f:
        copy_sql = SQL("COPY ({}) TO stdin (FORMAT 'csv', HEADER)").format(SQL(command).format(**kwargs))
        cursor.copy_expert(copy_sql, f)
        pg_conn.commit()


def connect(db_config: Union[dict, str], **kwargs):
    if isinstance(db_config, dict):
        return psycopg2.connect(**db_config, **kwargs)
    else:
        return psycopg2.connect(db_config, **kwargs)


@contextmanager
def connection(pg_uri: str, **kwargs):
    pg_conn = connect(pg_uri, **kwargs)
    try:
        yield pg_conn
    finally:
        pg_conn.close()
