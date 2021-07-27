import csv
import sys
from contextlib import ExitStack
from typing import List, Union, Optional, IO, Iterable

from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings
from x2pg._tab2pg.types import ColMappings, CsvRowMapper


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
         map_rows_with_headers: bool = True,
         distinct_on: Union[str, int] = None,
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
    :param map_rows_with_headers: If falsy, force the row mapper to be passed an Iterable, rather than a dict.
    :param distinct_on: Group by this field. No aggregation is applied to other fields - the first value is used.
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
            # As the row_mapper is generated, no need to complicate things by allowing
            # it to take a Iterable as argument, rather than a dict, even when the
            # headers are defined:
            map_rows_with_headers = True

        row_num = 0
        for row in reader:
            if skiprows <= row_num < end_row and row_num != header_row:
                if use_cols or len(row) != len(all_cols):
                    filtered = [row[i] if i < len(row) else "" for i in col_idxs]
                else:
                    filtered = row

                if distinct_on is not None:
                    if row[distinct_on] in seen:
                        continue
                    seen.add(row[distinct_on])

                if header_row is None or not map_rows_with_headers:
                    yield row_mapper(filtered) if row_mapper else filtered
                elif row_mapper is not None:
                    with_names = dict(zip(header_names, filtered))
                    yield row_mapper(with_names)
                else:
                    yield filtered
            row_num += 1
