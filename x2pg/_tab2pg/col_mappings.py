"""
Example / frequently-used column-mapping functions that can be used when loading
tabular data
"""
from x2pg import db


def null_if(val, nulls: tuple) -> str:
    """Return `db.PG_NULL` if `val` is in `nulls`, otherwise `val`."""
    return db.PG_NULL if val in nulls else val


def x_if(val, x, nulls: tuple) -> str:
    """Return `x` if `val` is in `nulls`, otherwise `val`."""
    return x if val in nulls else val


def nullable_bool(val, t_vals: tuple, f_vals: tuple, nulls: tuple) -> bool:
    """Map a column containing values representing True, False and NULL."""
    if val in t_vals or val in f_vals:
        return val in t_vals
    elif val in nulls:
        return db.PG_NULL
    else:
        raise ValueError(f"Unexpected bool value {val}")


def map_array(array: str, nulls: tuple, sep: str = "|") -> str:
    """Map a `sep`-separated array to postgres COPY array notation."""
    if array in nulls:
        return '{}'

    filtered = []
    for cell in array.split(sep):
        cell = cell.strip().replace('"', '')
        if cell not in nulls:
            filtered.append(cell)

    return '{"' + '","'.join(filtered) + '"}' if len(filtered) > 0 else '{}'


def map_with_dict(val, mappings: dict) -> str:
    """Map a value based on a dictionary."""
    if val not in mappings:
        raise ValueError(f"Unrecognised value {val}")
    return mappings[val]
