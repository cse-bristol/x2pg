import csv
import sys
from contextlib import ExitStack
from typing import List, Union, Optional, IO, Iterable

from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings, row_filter_from_col_filters
from x2pg._tab2pg.types import ColMappings, CsvRowMapper, CsvFilter, ColFilters
from x2pg.db import PG_NULL


def _get_row(f: IO, row_num: Optional[int]) -> Optional[tuple]:
    """Get a specific row from an open CSV file."""
    if row_num is None:
        return None

    reader = csv.reader(f)
    row = next(reader)
    for _ in range(0, row_num):
        row = next(reader)
    f.seek(0)
    return row


def _count_rows(f: IO) -> int:
    """Count the rows in an open CSV file."""
    rows = sum(1 for line in f)
    f.seek(0)  # reset iterator to start of file
    return rows


def load(file: Union[str, IO],
         encoding: str = 'utf-8',
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Union[CsvRowMapper, ColMappings] = None,
         row_filter: Union[CsvFilter, ColFilters] = None,
         distinct_on: Union[str, int] = None,
         nulls: List[str] = None,
         **kwargs) -> Iterable[tuple]:
    """
    Import data from CSVs.

    :param header_row: optional row containing header text (0-indexed - NOT like in excel).
    :param skiprows: optional number of rows from the top to skip.
    :param skipfooter: optional number of rows at the end to skip.
    :param use_cols: optional list of columns - either numbers (0-indexed), or text from the names in the header row
    :param row_mapper: optional function to be applied to each row. If a header row is supplied,
    the function will receive a dict, otherwise a list. Can also be a dict from header name or
    index to col mapping function.
    :param row_filter: optional filter to check each row against. If a header row is supplied,
    the function will receive a dict, otherwise a tuple. Can also be a dict from header name
    or index to col mapping function.
    :param distinct_on: Group by this field. No aggregation is applied to other fields - the first value is used.
    :param nulls: a list of null-representations which will be converted into postgres NULLs if a cell matches.
    """
    # If file is a path, open it; if it is an IO object, just use it as-is.
    # ExitStack is a weird python workaround for `with` statements being statements
    # rather than expressions...
    with ExitStack() as stack:
        if isinstance(file, str):
            f = stack.enter_context(open(file, encoding=encoding))
        else:
            f = file

        if skipfooter is not None:
            rows = _count_rows(f)
        reader = csv.reader(line.replace("\t", "") for line in f)
        headers = _get_row(f, header_row)

        if use_cols is None:
            # Load all columns:
            all_cols = list(range(0, len(_get_row(f, header_row or 0))))
        col_idxs, header_names = translate_cols(headers, use_cols or all_cols)

        if distinct_on is not None:
            distinct_on, _ = translate_col(headers, distinct_on)
            seen = set()

        end_row = rows - skipfooter if skipfooter else sys.maxsize
        skiprows = skiprows or 0

        if isinstance(row_mapper, dict):
            row_mapper = row_mapper_from_col_mappings(row_mapper, headers)

        if isinstance(row_filter, dict):
            row_filter = row_filter_from_col_filters(row_filter, headers)

        row_num = 0
        for raw_row in reader:
            if skiprows <= row_num < end_row and row_num != header_row:
                if distinct_on is not None:
                    if raw_row[distinct_on] in seen:
                        row_num += 1
                        continue
                    seen.add(raw_row[distinct_on])

                if use_cols or len(raw_row) != len(all_cols) or nulls:
                    row = [raw_row[i] if i < len(raw_row)
                           and (not nulls or raw_row[i] not in nulls) else PG_NULL
                           for i in col_idxs]
                else:
                    row = raw_row

                if (row_mapper or row_filter) and header_row is not None:
                    with_names = dict(zip(header_names, row))
                else:
                    with_names = None

                if row_filter is not None and not row_filter(with_names or row):
                    row_num += 1
                    continue

                if row_mapper:
                    yield row_mapper(with_names or row)
                else:
                    yield row
            row_num += 1
