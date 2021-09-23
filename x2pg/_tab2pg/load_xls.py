from contextlib import ExitStack
from typing import List, Union, Iterable, IO

import xlrd
from xlrd.sheet import Sheet

from x2pg._tab2pg.types import ColMappings, XlsRowMapper
from x2pg._tab2pg.util import translate_cols, translate_col, \
    row_mapper_from_col_mappings


def load(file: Union[str, IO],
         sheet: Union[str, int] = 0,
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Union[XlsRowMapper, ColMappings] = None,
         map_rows_with_headers: bool = True,
         distinct_on: Union[str, int] = None,
         **kwargs) -> Iterable[tuple]:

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
            # The generated row mappers always expect headers:
            map_rows_with_headers = True

        # xlrd indexes are 0-based
        start_row = min(skiprows if skiprows else 0, header_row if header_row else 0)
        skiprows = skiprows or 0
        end_row = sheet.nrows - skipfooter if skipfooter else sheet.nrows

        row_num = start_row
        iter_rows = (sheet.row_values(index) for index in range(start_row, end_row))
        for row in iter_rows:
            if row_num >= skiprows and row_num != header_row:
                filtered = tuple(_coerce_cell_value(row[i]) for i in col_idxs)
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


def _coerce_cell_value(value: Union[str, float]) -> Union[str, float, int]:
    """
    postgres COPY will happily insert ints into a float column, but not
    the other way round; xlrd seems to return floats for all numbers.
    This makes sure that anything that can be an int, is an int.
    """
    if isinstance(value, str):
        return value
    elif isinstance(value, float):
        return int(value) if value.is_integer() else value
    else:
        return value
