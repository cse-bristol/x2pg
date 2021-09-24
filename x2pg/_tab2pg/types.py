from typing import Dict, Callable, Union, Optional, Any

ColMappingsWithHeader = Dict[str, Callable[[Any], str]]
ColMappingsWithoutHeader = Dict[int, Callable[[Any], str]]
ColMappings = Union[ColMappingsWithoutHeader, ColMappingsWithHeader]

ColFiltersWithHeader = Dict[str, Callable[[Any], bool]]
ColFiltersWithoutHeader = Dict[int, Callable[[Any], bool]]
ColFilters = Union[ColFiltersWithoutHeader, ColFiltersWithHeader]

CsvRowMapper = Callable[[Union[list, dict]], Optional[tuple]]
XlsxRowMapper = Callable[[Union[tuple, dict]], Optional[tuple]]
XlsRowMapper = Callable[[Union[tuple, dict]], Optional[tuple]]
RowMapper = Union[CsvRowMapper, XlsxRowMapper, XlsRowMapper]

CsvFilter = Callable[[Union[list, dict]], bool]
XlsxFilter = Callable[[Union[tuple, dict]], bool]
XlsFilter = Callable[[Union[tuple, dict]], bool]
RowFilter = Union[CsvFilter, XlsxFilter, XlsFilter]
