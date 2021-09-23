from typing import Dict, Callable, Union, Optional

ColMappingsWithHeader = Dict[str, Callable[[str], str]]
ColMappingsWithoutHeader = Dict[int, Callable[[str], str]]
ColMappings = Union[ColMappingsWithoutHeader, ColMappingsWithHeader]

CsvRowMapper = Callable[[Union[list, dict]], Optional[tuple]]
XlsxRowMapper = Callable[[Union[tuple, dict]], Optional[tuple]]
XlsRowMapper = Callable[[Union[tuple, dict]], Optional[tuple]]
RowMapper = Union[CsvRowMapper, XlsxRowMapper]
