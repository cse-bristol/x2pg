# This file returns a function that takes a `python3Packages` as input, and produces
# an `x2pg` as output.

python3Packages:

with python3Packages; buildPythonPackage rec {
    name = "x2pg";
    version = "refs/tags/0.3.9";  # Include refs/tags/ to make compatible with newer nix channels (as on bats)

    # Defaults removed in newer python (aka newer nixos)
    pyproject = true;
    build-system = [ setuptools ];

    src = builtins.fetchGit {
        url = "git@github.com:cse-bristol/${name}.git";
        ref = "${version}";
    };
    # If you want to dev x2pg locally with it as a dependency:
    # src = /home/neil/git/x2pg;

    propagatedBuildInputs = [ psycopg2 openpyxl gdal xlrd ];

    meta = {
        homepage = "https://github.com/cse-bristol/${name}";
        description = "Import tabular and geospatial data to postgres";
    };
}
