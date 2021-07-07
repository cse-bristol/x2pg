# Pin nixpkgs version to 20.09
with (import (fetchTarball "https://github.com/NixOS/nixpkgs/archive/20.09.tar.gz") {});

stdenv.mkDerivation rec {
  name = "vulnerability-mapper";
  env = buildEnv {name = name; paths = buildInputs;};
  buildInputs = [
    python38Full
    python38Packages.psycopg2 # 2.8.5
    python38Packages.openpyxl # 3.0.5
  ];

  builder = builtins.toFile "builder.sh" ''
    source $stdenv/setup; ln -s $env $out
  '';

  shellHook = ''
    export PYTHONPATH=".:$PYTHONPATH"
  '';
}
