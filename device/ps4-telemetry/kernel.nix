let
  nixpkgs = builtins.getFlake "github:NixOS/nixpkgs/f36469d0b0e4633696a109f3867195c0464d1353";
  pkgs = import nixpkgs.outPath { system = "x86_64-linux"; };
in
(pkgs.linuxManualConfig {
  version = "6.15.4";
  modDirVersion = "6.15.4-crashnt-2";
  src = pkgs.fetchFromGitHub {
    owner = "feeRnt";
    repo = "ps4-linux-12xx";
    rev = "d70956c5002f1872343eaffd3276ba11b0a229cb";
    hash = "sha256-qINV+onUmtxfBvY1rBWmggQ/8upusYEMhjI8SHVhtM8=";
  };
  configfile = ./live-kernel.config;
  kernelPatches = [ { name = "ps4-fan-hwmon"; patch = ./fan-driver.patch; } ];
}).overrideAttrs (old: {
  postPatch = (old.postPatch or "") + ''
    # This original driver registers hwmon without changing the fan target.
    printf '\nobj-m += ps4-fan.o\n' >> drivers/ps4/Makefile
  '';
})
