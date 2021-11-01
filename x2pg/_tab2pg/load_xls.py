from contextlib import ExitStack
from typing import List, Union, Iterable, IO, Optional

try:
    import xlrd
    from xlrd.sheet import Sheet
    _xls_import = True
except:
    _xls_import = False

from x2pg._tab2pg.types import ColMappings, XlsRowMapper, XlsFilter, ColFilters
from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings, row_filter_from_col_filters
from x2pg.db import PG_NULL


def load(file: Union[str, IO],
         sheet: Union[str, int] = 0,
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Union[XlsRowMapper, ColMappings] = None,
         row_filter: Union[XlsFilter, ColFilters] = None,
         distinct_on: Union[str, int] = None,
         nulls: List[str] = None,
         **kwargs) -> Iterable[tuple]:
    """
    Import data from XLS files.

    :param sheet: either the sheet index (0-indexed) or the sheet name. Default is the first sheet.
    :param header_row: optional row containing header text (0-indexed - NOT like in excel).
    :param skiprows: optional number of rows from the top to skip.
    :param skipfooter: optional number of rows at the end to skip.
    :param use_cols: optional list of columns - either numbers (0-indexed), or text from the names in the header row
    :param row_mapper: optional function to be applied to each row. If a header row is supplied,
    the function will receive a dict, otherwise a tuple. Can also be a dict from header name
    or index to col mapping function.
    :param row_filter: optional filter to check each row against. If a header row is supplied,
    the function will receive a dict, otherwise a tuple. Can also be a dict from header name
    or index to col mapping function.
    :param distinct_on: Group by this field. No aggregation is applied to other fields - the first value is used.
    :param nulls: a list of null-representations which will be converted into postgres NULLs if a cell matches.
    """
    if not _xls_import:
        raise ValueError("xlrd must be available to import .xls files")

    with ExitStack() as stack:
        if isinstance(file, str):
            f = stack.enter_context(open(file, mode='rb'))
        else:
            f = file

        workbook = xlrd.open_workbook(file_contents=f.read(), on_demand=True)

        if isinstance(sheet, str):
            sheet: Sheet = workbook.sheet_by_name(sheet)
        else:
            sheet: Sheet = workbook.sheet_by_index(sheet)

        if header_row is not None:
            headers = sheet.row_values(header_row)
        else:
            headers = None

        if use_cols is None:
            # Load all columns:
            use_cols = list(range(0, sheet.ncols))
        col_idxs, header_names = translate_cols(headers, use_cols)

        if distinct_on is not None:
            distinct_on, _ = translate_col(headers, distinct_on)
            seen = set()

        if isinstance(row_mapper, dict):
            row_mapper = row_mapper_from_col_mappings(row_mapper, headers)

        if isinstance(row_filter, dict):
            row_filter = row_filter_from_col_filters(row_filter, headers)

        # xlrd indexes are 0-based
        start_row = min(skiprows if skiprows else 0, header_row if header_row else 0)
        skiprows = skiprows or 0
        end_row = sheet.nrows - skipfooter if skipfooter else sheet.nrows

        row_num = start_row
        iter_rows = (sheet.row_values(index) for index in range(start_row, end_row))
        for raw_row in iter_rows:
            if row_num >= skiprows and row_num != header_row:
                if distinct_on is not None:
                    if raw_row[distinct_on] in seen:
                        row_num += 1
                        continue
                    seen.add(raw_row[distinct_on])

                row = tuple(_coerce_cell_value(raw_row[i], nulls) for i in col_idxs)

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


def _coerce_cell_value(value: Union[str, float], nulls: Optional[List[str]]) -> Union[str, float, int]:
    """
    postgres COPY will happily insert ints into a float column, but not
    the other way round; xlrd seems to return floats for all numbers.
    This makes sure that anything that can be an int, is an int.
    """
    if nulls and value in nulls:
        return PG_NULL
    if isinstance(value, str):
        return value
    elif isinstance(value, float):
        return int(value) if value.is_integer() else value
    else:
        return value
