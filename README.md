# x2pg

Import various things (x) to postgres or postGIS (pg): x2pg

Currently includes python functions for importing CSV files, XLSX files, and any GIS format that [ogr2ogr](https://gdal.org/programs/ogr2ogr.html#ogr2ogr) can handle.

Used by:
* [Albion import](https://github.com/cse-bristol/320-albion)
* [Vulnerability mapper](https://github.com/cse-bristol/vulnerability-mapper)
* [Smart and fair Consumer Classification Model](https://github.com/cse-bristol/787-ccm/)

## Importing

Move `x2pg.nix` into your project, then:
In nix definition:
```nix
let x2pg = import ./x2pg.nix;
in
stdenv.mkDerivation rec {
    buildInputs = [
        (python37.withPackages (pps: with pps; [
            # ... Any other python packages you want
            (x2pg pps) # note the brackets - `x2pg` here is a function that, 
                       # given a python3Packages object, produces the x2pg python package
        ]))
    ];
    
    # ... Other features of the derivation
}

```
(Because this fetches from a private repo, you will need your ssh key registered with git from wherever you run this)

This has been tested with nixpkgs 20-09 and probably works with others, too.

Or if using requirements.txt:
```
git+ssh://git@github.com/cse-bristol/x2pg.git
```
(Because this fetches from a private repo, you will need your ssh key registered with git from wherever you run this)

If you have trouble building `psycopg2` during the `pip install` process, for local development you can run (within your virtualenv) `pip install psycopg2-binary`  instead, and then `pip install --no-deps git+ssh://git@github.com/cse-bristol/x2pg.git`. You'll have to install the other x2pg dependencies too.

## Usage

```python
from x2pg import ogr2pg, tab2pg, db

pg_conn = db.connect("connection string or dict")

# Load an XLSX or CSV file to postgres - see function docstring for more params and guidance
tab2pg(pg_conn,
       file="some/file/path.xlsx",
       table="destination_table",
       tmp_dir="/tmp",
       skiprows=2,
       skipfooter=3,
       header_row=1,
       use_cols=[0, "A", "A header"])

# Load a geopackage to postgres - see function docstring for more params and guidance
ogr2pg(db_config="connection string or dict",
       file_path="some/gis/file.gpkg",
       sql=f"SELECT * FROM layer_name WHERE x = 1",
       source_srs="EPSG:27700",
       table=f"destination_table",
       geom_type="MULTIPOLYGON",
       append=False)
```
