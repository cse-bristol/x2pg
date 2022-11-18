"""Import GIS data into postGIS using ogr2ogr"""
import logging
import os
import time
from os.path import join
from typing import Dict, Set, List, Union, Optional
import subprocess
import textwrap
import shlex
from urllib.parse import urlparse


def _create_command(db_config: Union[dict, str], path: str, args: Dict[str, Union[str, List[str]]]) -> List[str]:
    """Construct the ogr2ogr command from arguments"""
    arglist = []
    for arg, val in args.items():
        if isinstance(val, list):
            for v in val:
                arglist.append((arg, v))
        else:
            arglist.append((arg, val))

    if isinstance(db_config, dict):
        pg_uri = ' '.join([f"{k}='{v}'" for k, v in db_config.items()])
    else:
        pg_uri = _fix_pg_uri_application_name(db_config)

    command = shlex.split(textwrap.dedent(f"""\
        ogr2ogr -f PostgreSQL PG:"{pg_uri}"
        {' '.join([f'{k} {v}' for k, v in arglist])}
        "{path}"
        --config PG_USE_COPY YES
    """))
    return command


def _set_or_append(args: Dict[str, Union[str, List[str]]], key: str, val: Union[str, List[str]]) -> None:
    if key not in args:
        args[key] = val
    else:
        val = [val] if isinstance(val, str) else val
        args[key] = [args[key]] if isinstance(args[key], str) else args[key]
        args[key].extend(val)


def _fix_pg_uri_application_name(pg_uri: str) -> str:
    """
    Some versions of ogr2ogr attempt to add an 'application name' parameter
    to the connection string, assuming it is the 'key=value' form of postgres
    connection string. This mangles any URI-form connection strings which do not
    contain the text 'application_name'.
    """
    if 'application_name' in pg_uri:
        return pg_uri

    parsed = urlparse(pg_uri)
    if parsed.scheme == '':
        # Not a URI, probably the 'key=value' form of PG connection string:
        return pg_uri + ' ' + 'application_name=x2pg'

    if len(parsed.query) == 0:
        return parsed._replace(query='application_name=x2pg').geturl()
    else:
        return parsed._replace(query=f'{parsed.query}&application_name=x2pg').geturl()


def ogr2pg_raw(db_config: Union[dict, str], path: str, args: Dict[str, Union[str, List[str]]], allowed_errs: Set = None) -> None:
    command = _create_command(db_config, path, args)
    t1 = time.time()
    res = subprocess.run(command, capture_output=True, text=True)

    t2 = time.time()
    if len(res.stdout) > 0:
        logging.info("ogr2ogr stdout:")
        logging.info(res.stdout)
    if len(res.stderr) > 0:
        logging.info("ogr2ogr stderr:")
        logging.info(res.stderr)

    fname = os.path.basename(path)
    table = args['-nln'] if '-nln' in args else ''
    logging.info(f"loaded : {fname} : {table} : {round(t2 - t1, 2)} s")

    allowed_errs = allowed_errs or set()
    if ('ERROR 1: COPY statement failed' in res.stderr or res.returncode != 0) and res.stderr not in allowed_errs:
        raise ValueError(f"command: {' '.join(command)}\n"
                         f"stderr: {res.stderr}")


def ogr2pg(db_config: Union[dict, str],
           file_path: str,
           table: str,
           geom_type: str,
           path_in_zip: str = None,
           sql: str = None,
           geom_col: Optional[str] = 'geom_4326',
           source_srs: Optional[str] = None,
           target_srs: Optional[str] = 'EPSG:4326',
           append: bool = True,
           transaction_rows: int = 65536,
           args: Dict[str, Union[str, List[str]]] = None,
           allowed_errs: Set = None,
           where: str = None,
           preserve_fid: bool = False) -> None:
    """
    Wrapper for the command-line GDAL program ogr2ogr, which assumes
    data is being loaded into postGIS, with named arguments for most common
    flags and defaults for most common flag values.

    If `source_srs` or `target_srs` is None, ogr2ogr will attempt to detect it.

    See:
        * ogr2ogr docs: https://gdal.org/programs/ogr2ogr.html#ogr2ogr
        * postgis driver docs: https://gdal.org/drivers/vector/pg.html
        * gdal virtual filesystems docs: https://gdal.org/user/virtual_file_systems.html#virtual-file-systems
    """
    args = args or {}
    args['-nln'] = table
    args['-nlt'] = geom_type
    args['-gt'] = str(transaction_rows)
    if geom_col:
        _set_or_append(args, '-lco', f'GEOMETRY_NAME={geom_col}')

    if source_srs:
        args['-s_srs'] = source_srs
    if target_srs:
        args['-t_srs'] = target_srs
    if sql:
        args['-sql'] = f'"{sql.strip().rstrip(";")}"'
    elif where:
        args['-where'] = f'"{where.strip().rstrip(";")}"'
    if preserve_fid:
        args['-preserve_fid'] = ""

    _, ext = os.path.splitext(file_path)
    if ext in ('.gzip', '.gz'):
        args['--config CPL_VSIL_GZIP_WRITE_PROPERTIES'] = 'NO'
        file_path = f'/vsigzip/{file_path}'
        if path_in_zip is not None:
            file_path = join(file_path, path_in_zip)
    elif ext == '.zip':
        file_path = f'/vsizip/{file_path}'
        if path_in_zip is not None:
            file_path = join(file_path, path_in_zip)

    if append:
        args['-append'] = ""
        args['-update'] = ""
    else:
        args['-overwrite'] = ""

    ogr2pg_raw(db_config, file_path, args, allowed_errs=allowed_errs)
