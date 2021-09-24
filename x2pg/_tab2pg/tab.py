"""Import tabular data to postgres."""
import logging
import os
import re
import time
import zipfile
from io import TextIOWrapper
from os.path import join
from typing import List, Union, Iterable, IO, Tuple, Pattern, Optional

from psycopg2.sql import SQL

from x2pg import db
from x2pg._tab2pg import load_xlsx, load_xls, load_csv
from x2pg._tab2pg.types import ColMappings, RowMapper, ColFilters, RowFilter


def tabular_in_zip(file: str,
                   pattern: Union[str, Pattern] = None,
                   encoding: str = 'utf-8') -> Iterable[IO]:
    """
    Generator function: yields a tuple of a readable object and the filename
    for each tabular data file (csv, xls, xlsx) in a zip.

    Files are opened within a `with` statement and so do not need closing.

    If `pattern` is provided, only files which match the regex will be included.

    csv files are opened in the given encoding; xlsx and xls files are opened
    in binary mode.
    """
    with zipfile.ZipFile(file) as z:
        for zipped_file_name in z.namelist():
            _, ext = os.path.splitext(zipped_file_name)
            if ext not in ('.csv', '.xls', '.xlsx'):
                continue
            if pattern and re.match(pattern, zipped_file_name) is None:
                continue
            with z.open(zipped_file_name) as f:
                if ext == '.csv':
                    yield TextIOWrapper(f, encoding)
                else:
                    yield f


def tabular_files(files: Union[str, List[Union[str, IO]], IO],
                  pattern: Union[str, Pattern] = None,
                  encoding: Optional[str] = 'utf-8') -> Iterable[IO]:
    """
    Generator function: yields a tuple of a readable object and the filename
    for each tabular data file (csv, xls, xlsx) in the `files` argument.

    Files are opened within a `with` statement and so do not need closing.

    Directories are entered but not recursively. Zip files are entered.

    If `pattern` is provided, only files which match the regex will be included.
    Directory names and zipfile names are not checked against the pattern; only their
    contents.

    csv files are opened in the given encoding; xlsx and xls files are opened
    in binary mode.
    """
    files = [files] if not isinstance(files, list) else files

    expanded_files = []
    for file in files:
        if isinstance(file, str) and os.path.isdir(file):
            dir_contents = os.listdir(file)
            dir_contents.sort()
            expanded_files.extend([os.path.join(file, fname) for fname in dir_contents])
        else:
            expanded_files.append(file)

    for file in expanded_files:
        if not isinstance(file, str):
            yield file
        else:
            _, ext = os.path.splitext(file)
            if ext == ".zip":
                yield from tabular_in_zip(file, pattern, encoding)
            elif ext == ".csv":
                if pattern and re.match(pattern, file) is None:
                    continue
                with open(file, encoding=encoding) as f:
                    yield f
            else:
                if pattern and re.match(pattern, file) is None:
                    continue
                with open(file, mode='rb') as f:
                    yield f


def tab2pg(pg_conn,
           file: Union[str, List[Union[str, IO]], IO],
           table: str,
           tmp_dir: str,
           pattern: Union[str, Pattern] = None,
           encoding: str = 'utf-8',
           sheet: Union[str, int] = 0,
           header_row: int = None,
           skiprows: int = None,
           skipfooter: int = None,
           use_cols: List[Union[str, int]] = None,
           row_mapper: Union[RowMapper, ColMappings] = None,
           row_filter: Union[RowFilter, ColFilters] = None,
           distinct_on: Union[str, int] = None,
           nulls: List[str] = None,
           sql_script: str = None,
           sql_command: str = None,
           append: bool = False):
    """
    Import data from CSVs or XLSX files.

    :param pg_conn: pscyopg2 database connection.
    :param file: file to import, or list of files, or directory containing files, or zip containing files.
    :param sheet: name or 0-based index of XLSX sheet. Ignored for CSVs.
    :param pattern: files must match this regex string or will be skipped.
    :param encoding: file encoding (for CSVs only)
    :param header_row: optional row containing header text (0-indexed - NOT like in excel). This ignores `skiprows`.
    :param skiprows: optional number of rows from the top to skip.
    :param skipfooter: optional number of rows at the end to skip.
    :param use_cols: optional list of columns - either numbers (0-indexed), or text from the names in the header row
    :param row_mapper: optional function to be applied to each row. If a header row is supplied,
    the function will receive a dict, otherwise an Iterable (tuple for CSVs and list for XLSX). For CSVs, all fields
    are strings, whereas for excel files if the cell is a number in the underlying file, it will come through
    as a number. Can also be a dict from header name or index to col mapping function.
    :param row_filter: optional filter to check each row against. If a header row is supplied,
    the function will receive a dict, otherwise a tuple. Can also be a dict from header name
    or index to col mapping function.
    :param distinct_on: Group by this field. No aggregation is applied to other fields - the first value is used.
    :param nulls: a list of null-representations which will be converted into postgres NULLs if a cell matches.
    :param sql_script: SQL file to run post-load.
    :param sql_command: SQL command to run post-load.
    :param append: if True, add rows to end of table. If false, truncate table before loading.
    """
    single_file = not isinstance(file, list) and (not isinstance(file, str) or os.path.isfile(file))
    os.makedirs(tmp_dir, exist_ok=True)

    if not append:
        db.sql_command(pg_conn, "TRUNCATE TABLE {table}", table=SQL(table))

    for file in tabular_files(file, pattern, encoding):
        fname = os.path.basename(file.name)
        _, ext = os.path.splitext(fname)
        if ext == '.xlsx':
            load_fn = load_xlsx.load
        elif ext == '.xls':
            load_fn = load_xls.load
        elif ext == '.csv':
            load_fn = load_csv.load
        elif single_file:
            raise ValueError(f"Cannot handle files of type {ext} (file {fname})")
        else:
            logging.info(f"Skipping {fname}, cannot handle type {ext}")
            continue

        start_time = time.time()
        os.makedirs(tmp_dir, exist_ok=True)
        temp_tsv = join(tmp_dir, f"{start_time}.tsv")
        with open(temp_tsv, "w", encoding="utf-8") as out:
            for row in load_fn(file=file,
                               table=table,
                               encoding=encoding,
                               sheet=sheet,
                               header_row=header_row,
                               skiprows=skiprows,
                               skipfooter=skipfooter,
                               use_cols=use_cols,
                               row_mapper=row_mapper,
                               row_filter=row_filter,
                               distinct_on=distinct_on,
                               nulls=nulls):
                if row is not None:
                    out.write('\t'.join([str(cell) for cell in row]) + '\n')

        db.copy_tsv(pg_conn, temp_tsv, table)

        os.remove(temp_tsv)

        logging.info(f"loaded : {fname} : {table} : {round(time.time() - start_time, 2)} s")

    if sql_script is not None:
        db.sql_script(pg_conn, sql_script)
    if sql_command is not None:
        db.sql_command(pg_conn, sql_command)
