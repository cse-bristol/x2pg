import logging
import re
from typing import Tuple, List, Optional, Union

from x2pg._tab2pg.types import RowMapper, ColMappings, ColFilters, RowFilter

_IS_EXCEL_COL = re.compile("^[A-Z]{1,3}$")
_IS_POSTCODE = re.compile("^[A-Z]{1,2}\\d[A-Z\\d]? \\d[A-Z]{2}|GIR 0AA$")
_NON_ALPHANUMERIC = re.compile("[^A-Z0-9]+")


def is_excel_col(col: str) -> bool:
    return _IS_EXCEL_COL.match(str(col)) is not None


def excel_col(col: str, error_if_invalid: bool = True) -> Optional[int]:
    """
    Convert excel column key to 0-indexed number.
    Example: 'C' -> 2
    """
    if not is_excel_col(col):
        if error_if_invalid:
            raise ValueError(f"Invalid excel column key: {col}")
        return None
    val = 0
    for letter in col:
        val *= 26
        letter_idx = (ord(letter) - ord('A')) + 1
        val += letter_idx

    if error_if_invalid:
        return val - 1
    else:
        return val - 1


def excel_slice(r: str, error_if_invalid: bool = True) -> Optional[slice]:
    """
    Convert an excel column range such as 'A:N' to a slice usable
    with python lists or tuples. Python slices are half-open ranges,
    whereas excel ranges are inclusive, so the upper end of the range
    has 1 added to it, to make them behave like excel ranges.
    """
    cols = r.split(":")
    if len(cols) != 2:
        if error_if_invalid:
            raise ValueError(f"Invalid excel column range: {r}")
        return None
    idx1 = excel_col(cols[0], error_if_invalid=error_if_invalid)
    idx2 = excel_col(cols[1], error_if_invalid=error_if_invalid)
    if not error_if_invalid and (idx1 is None or idx2 is None):
        return None
    if idx1 <= idx2:
        return slice(idx1, idx2 + 1)
    else:
        return slice(idx1, idx2 - 1 if idx2 != 0 else None, -1)


def excel_range(r: str, error_if_invalid: bool = True) -> Optional[range]:
    """
    Convert an excel column range such as 'A:N' to a python range.
    Python ranges are half-open ranges, whereas excel ranges are
    inclusive, so the upper end of the range has 1 added to it,
    to make them behave like excel ranges.
    """
    s = excel_slice(r, error_if_invalid=error_if_invalid)
    return range(s.start,
                 -1 if s.stop is None else s.stop,
                 1 if s.step is None else s.step) if s else None


def fix_postcode(postcode: str, log_errors: bool = True) -> Optional[str]:
    """
    Convert postcodes into a standard format (uppercase, with 1 space between
    the outcode and the incode, and no other spaces).

    If they're just plain wrong, return None.
    """
    initial = postcode
    if postcode is None or len(postcode) < 5:
        if log_errors:
            logging.warning(f"Invalid postcode {initial}")
        return None

    postcode = postcode.strip().upper()
    postcode = _NON_ALPHANUMERIC.sub('', postcode)
    # Add the space in the right place:
    postcode = postcode[:-3] + ' ' + postcode[-3:]

    if _IS_POSTCODE.match(postcode) is None:
        if log_errors:
            logging.warning(f"Invalid postcode '{initial}'")
        return None

    return postcode


def translate_col(headers: Optional[List[str]],
                  col: Union[str, int]) -> Tuple[int, str]:
    idxs, names = translate_cols(headers, [col])
    return idxs[0], names[0]


def translate_cols(headers: Optional[List[str]],
                   cols: List[Union[str, int]]) -> Tuple[List[int], List[str]]:
    """
    Translate the `use_cols` format into a list of 0-based indexes and a list of
    column names. It can take a mixture of indices, column header names (if a headers
    list is provided), and excel column keys.

    :param headers: optionally, a list of column headers. If not provided, columns
    must be referenced by index (0-based) or excel column name ('A', 'B'...)
    :param cols: a mixture of indices, column header names (if a headers
    list is provided), and excel column keys.

    :return: a list of 0-based column indexes and a list of column names from the
    headers input.
    """

    # If no header row specified, cols can only be indexes or excel column keys:
    if headers is None:
        idxs = []
        names = []
        for col in cols:
            if isinstance(col, str):
                index = excel_col(col, error_if_invalid=False)
                if index is None:
                    raise ValueError(
                        f"No header row specified but columns specified by name "
                        f"('{col}'): use 0-based indexes or excel-style column keys "
                        f"instead if not specifying header row.")
                idxs.append(index)
                names.append(col)
            else:
                idxs.append(col)
                names.append(str(col))
        return idxs, names

    header_lookup = {name: i for i, name in enumerate(headers)}

    idxs = []
    names = []
    for name_or_idx in cols:
        if isinstance(name_or_idx, str):
            # Excel column key:
            if name_or_idx not in header_lookup:
                index = excel_col(name_or_idx, error_if_invalid=False)
                if index is None:
                    raise ValueError(f"No column named '{name_or_idx}' found in header row - "
                                     f"contained only ({headers})")
                idxs.append(index)
                if index >= len(headers):
                    # Excel column key outside the range of the header row - can still
                    # be used though.
                    names.append(name_or_idx)
                else:
                    names.append(headers[index])

            # Name from header row:
            else:
                index = header_lookup[name_or_idx]
                idxs.append(index)
                names.append(name_or_idx)

        # Numeric column index:
        elif isinstance(name_or_idx, int):
            idxs.append(name_or_idx)
            name = headers[name_or_idx] if name_or_idx < len(headers) else str(name_or_idx)
            names.append(name if name != '' else str(name_or_idx))
        else:
            raise ValueError(f"Column type not str or int: {name_or_idx} was {type(name_or_idx)}")

    return idxs, names


def row_mapper_from_col_mappings(col_mappings: ColMappings,
                                 headers: Optional[List[str]]) -> RowMapper:
    if headers is None:
        # Map to numeric column indexes:
        col_mappings = {translate_col(headers, col)[0]: fn for col, fn in col_mappings.items()}

        def mapper(row: Union[list, tuple]) -> Optional[tuple]:
            return tuple(col_mappings[i](value) if i in col_mappings
                         else value
                         for i, value in enumerate(row))
    else:
        # Map to column names:
        col_mappings = {translate_col(headers, col)[1]: fn for col, fn in col_mappings.items()}

        def mapper(row: dict) -> Optional[tuple]:
            return tuple(col_mappings[name](value) if name in col_mappings
                         else value
                         for name, value in row.items())

    return mapper


def row_filter_from_col_filters(col_filters: ColFilters,
                                headers: Optional[List[str]]) -> RowFilter:
    if headers is None:
        # Map to numeric column indexes:
        col_filters = {translate_col(headers, col)[0]: fn for col, fn in col_filters.items()}

        def filter_pred(row: Union[list, tuple]) -> bool:
            for i, value in enumerate(row):
                if i in col_filters:
                    if not col_filters[i](value):
                        return False
            return True

    else:
        # Map to column names:
        col_filters = {translate_col(headers, col)[1]: fn for col, fn in col_filters.items()}

        def filter_pred(row: dict) -> bool:
            for name, value in row.items():
                if name in col_filters:
                    if not col_filters[name](value):
                        return False
            return True

    return filter_pred
