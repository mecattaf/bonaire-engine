{
  description = "Bonaire engine, Jaguar host tools and offline kernel packages";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/f36469d0b0e4633696a109f3867195c0464d1353";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      drm = p: p.libdrm.overrideAttrs (_: {
        version = "2.4.125";
        src = pkgs.fetchurl {
          url = "https://dri.freedesktop.org/libdrm/libdrm-2.4.125.tar.xz";
          hash = "sha256-1LrpJ5elD4GpNSR2LgQQpJzYTPoPmXeVvAFyrI+x2Wo=";
        };
      });
      mkEngine = p: p.stdenv.mkDerivation {
        pname = "bonaire-engine";
        version = "0.1.0";
        src = self;
        nativeBuildInputs = [ pkgs.cmake pkgs.pkg-config pkgs.python3 ];
        buildInputs = [ (drm p) ];
        cmakeFlags = [ "-DBONAIRE_JAGUAR=ON" "-DBUILD_TESTING=ON" ]
          ++ pkgs.lib.optional (self ? rev) "-DBONAIRE_ENGINE_COMMIT=${self.rev}";
        doCheck = true;
        checkPhase = "ctest --output-on-failure";
        meta.license = pkgs.lib.licenses.gpl3Only;
      };
    in {
      packages.${system} = {
        default = mkEngine pkgs;
        static = mkEngine pkgs.pkgsStatic;
        kernel-compiler = pkgs.llvmPackages_21.clang;
      };
      devShells.${system}.default = pkgs.mkShell {
        packages = [ pkgs.cmake pkgs.ninja pkgs.pkg-config pkgs.gcc (drm pkgs) pkgs.python3 pkgs.binutils pkgs.qemu pkgs.zstd pkgs.llvmPackages_21.clang ];
      };
    };
}
