from contextlib import ExitStack
from typing import Union, List, Iterable, IO

from openpyxl import load_workbook
from openpyxl.worksheet._read_only import ReadOnlyWorksheet

from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings
from x2pg._tab2pg.types import ColMappings, XlsxRowMapper


def load(file: Union[str, IO],
         sheet: Union[str, int] = 0,
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Union[XlsxRowMapper, ColMappings] = None,
         map_rows_with_headers: bool = True,
         distinct_on: Union[str, int] = None,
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
    :param map_rows_with_headers: If falsy, force the row mapper to be passed an Iterable, rather than a dict.
    :param distinct_on: Group by this field. No aggregation is applied to other fields - the first value is used.
    """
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
            # As the row_mapper is generated, no need to complicate things by allowing
            # it to take a Iterable as argument, rather than a dict, even when the
            # headers are defined:
            map_rows_with_headers = True

        # openpyxl indexes are 1-based
        start_row = min(skiprows + 1 if skiprows else 1, header_row + 1 if header_row else 1)
        skiprows = skiprows or 0
        end_row = sheet.max_row - skipfooter if skipfooter else None
        start_col = min(col_idxs) + 1
        end_col = max(col_idxs) + 1

        row_num = start_row
        for row in sheet.iter_rows(
                min_row=start_row,
                max_row=end_row,
                min_col=start_col,
                max_col=end_col,
                values_only=True):
            if row_num > skiprows and row_num - 1 != header_row:
                filtered = tuple(row[i - start_col + 1] for i in col_idxs) if use_cols else row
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
