from typing import Callable, List, Union, Iterable, Sequence, IO


def load(file: Union[str, IO],
         sheet: Union[str, int] = 0,
         header_row: int = None,
         skiprows: int = None,
         skipfooter: int = None,
         use_cols: List[Union[str, int]] = None,
         row_mapper: Callable[[Sequence], tuple] = None,
         map_rows_with_headers: bool = True,
         distinct_on: Union[str, int] = None,
         **kwargs) -> Iterable[tuple]:
    # todo: load xls files
    raise NotImplementedError("xls files not implemented yet!")
