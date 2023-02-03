from contextlib import ExitStack
from typing import Union, List, Iterable, IO

try:
    from openpyxl import load_workbook
    from openpyxl.worksheet._read_only import ReadOnlyWorksheet
    _xlsx_import = True
except:
    _xlsx_import = False

from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings, row_filter_from_col_filters
from x2pg._tab2pg.types import ColMappings, XlsxRowMapper, XlsxFilter, ColFilters
from x2pg.db import PG_NULL


def load(file: Union[str, IO],
         sheet: Union[str, int] = 0,
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Union[XlsxRowMapper, ColMappings] = None,
         row_filter: Union[XlsxFilter, ColFilters] = None,
         distinct_on: Union[str, int] = None,
         nulls: List[str] = None,
         **kwargs) -> Iterable[tuple]:
    """
    Import data from XLSX files.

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
    if not _xlsx_import:
        raise ValueError("openpyxl must be installed to import .xlsx files")

    with ExitStack() as stack:
        if isinstance(file, str):
            f = stack.enter_context(open(file, mode='rb'))
        else:
            f = file
        workbook = load_workbook(f, read_only=True, keep_links=False, data_only=True)

        if isinstance(sheet, str):
            sheet: ReadOnlyWorksheet = workbook[sheet]
        else:
            sheet: ReadOnlyWorksheet = workbook.worksheets[sheet]

        if sheet.max_column is None or sheet.max_row is None:
            sheet.calculate_dimension(force=True)

        if header_row is not None:
            headers = sheet.iter_rows(min_row=header_row + 1, max_row=header_row + 1, values_only=True)
            headers = next(headers)
        else:
            headers = None

        if use_cols is None:
            # Load all columns:
            use_cols = list(range(0, sheet.max_column))
        col_idxs, header_names = translate_cols(headers, use_cols)

        if distinct_on is not None:
            distinct_on, _ = translate_col(headers, distinct_on)
            seen = set()

        if isinstance(row_mapper, dict):
            row_mapper = row_mapper_from_col_mappings(row_mapper, headers)

        if isinstance(row_filter, dict):
            row_filter = row_filter_from_col_filters(row_filter, headers)

        # openpyxl indexes are 1-based
        start_row = min(skiprows + 1 if skiprows else 1, header_row + 1 if header_row else 1)
        skiprows = skiprows or 0
        end_row = sheet.max_row - skipfooter if skipfooter else None
        start_col = min(col_idxs) + 1
        end_col = max(col_idxs) + 1

        row_num = start_row
        for raw_row in sheet.iter_rows(
                min_row=start_row,
                max_row=end_row,
                min_col=start_col,
                max_col=end_col,
                values_only=True):
            if row_num > skiprows and row_num - 1 != header_row:
                if distinct_on is not None:
                    if raw_row[distinct_on] in seen:
                        row_num += 1
                        continue
                    seen.add(raw_row[distinct_on])

                if nulls:
                    row = tuple(_handle_nulls(raw_row[i - start_col + 1], nulls) for i in col_idxs)
                else:
                    row = tuple(raw_row[i - start_col + 1] for i in col_idxs)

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


def _handle_nulls(value, nulls: List[str]):
    return value if value not in nulls else PG_NULL