{
  description = "Bonaire engine, Jaguar host tools and offline kernel packages";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/f36469d0b0e4633696a109f3867195c0464d1353";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      pythonEnv = pkgs.python3.withPackages (p: [ p.numpy p.jsonschema ]);
      labRuntime = assert pkgs.rocmPackages.clr.version == "7.2.3"; pkgs.rocmPackages.clr;
      labLinker = assert pkgs.rocmPackages.llvm.lld.version == "22.0.0-rocm"; pkgs.rocmPackages.llvm.lld;
      kernelCompiler = pkgs.llvmPackages_21.clang.cc;
      clrx = pkgs.callPackage ./tools/compile/clrx.nix { };
      runtimeTest = pkgs.writeShellApplication {
        name = "runtime-test";
        runtimeInputs = [ pkgs.bubblewrap pkgs.coreutils ];
        text = builtins.readFile ./tools/runtime-test;
      };
      developmentPackages = [ pkgs.cmake pkgs.ninja pkgs.pkg-config pkgs.gcc
        (drm pkgs) pythonEnv pkgs.binutils pkgs.qemu pkgs.zstd
        pkgs.llvmPackages_21.clang pkgs.bubblewrap runtimeTest ];
      drm = p: p.libdrm.overrideAttrs (_: {
        version = "2.4.125";
        src = pkgs.fetchurl {
          url = "https://dri.freedesktop.org/libdrm/libdrm-2.4.125.tar.xz";
          hash = "sha256-1LrpJ5elD4GpNSR2LgQQpJzYTPoPmXeVvAFyrI+x2Wo=";
        };
      });
      mkEngine = p: paired: p.stdenv.mkDerivation {
        pname = "bonaire-engine";
        version = "0.1.0";
        src = self;
        nativeBuildInputs = [ pkgs.cmake pkgs.pkg-config pkgs.python3 pkgs.binutils pkgs.qemu ];
        buildInputs = [ (drm p) ];
        cmakeFlags = [ "-DBONAIRE_JAGUAR=ON" "-DBUILD_TESTING=ON" ]
          ++ pkgs.lib.optional paired "-DBONAIRE_LOYAL_PAIR=ON"
          ++ pkgs.lib.optional (self ? rev) "-DBONAIRE_ENGINE_COMMIT=${self.rev}";
        doCheck = true;
        dontPatchELF = p.stdenv.hostPlatform.isMusl;
        checkPhase = "ctest --output-on-failure";
        # pkgsStatic is a musl cross stdenv; these x86_64 binaries execute on
        # the Linux build host, so run checks explicitly when Nix skips them.
        preInstall = pkgs.lib.optionalString p.stdenv.hostPlatform.isMusl ''
          ctest --output-on-failure
        '';
        postInstall = ''
          python3 ../tools/check_jaguar.py "$out/bin/bonaire-diag" "$out/bin/bonaire-governor" "$out/bin/bonaire-control" "$out/bin/pups-gpu" \
            ${pkgs.lib.optionalString paired ''"$out/bin/pups-gpu-pair" "$out/bin/pups-gpu-tentative"''} \
            --out "$out/share/bonaire/jaguar-isa.json"
          BONAIRE_EMULATOR='qemu-x86_64 -cpu max,-avx2,-fma,-fma4,-bmi2,-avx512f' \
            BONAIRE_DIAG="$out/bin/bonaire-diag" \
            BONAIRE_GOVERNOR="$out/bin/bonaire-governor" \
            python3 ../tests/test_diag.py
          BONAIRE_EMULATOR='qemu-x86_64 -cpu max,-avx2,-fma,-fma4,-bmi2,-avx512f' \
            BONAIRE_CONTROL="$out/bin/bonaire-control" \
            python3 ../tests/test_control_cli.py
        '';
        meta.license = pkgs.lib.licenses.gpl3Only;
      };
    in {
      packages.${system} = {
        default = mkEngine pkgs false;
        static = mkEngine pkgs.pkgsStatic false;
        static-pair = mkEngine pkgs.pkgsStatic true;
        kernel-compiler = pkgs.llvmPackages_21.clang;
        lab-runtime = labRuntime;
        lab-linker = labLinker;
        runtime-test = runtimeTest;
        inherit clrx;
      };
      devShells.${system} = {
        default = pkgs.mkShell {
          packages = developmentPackages;
        };
        gpuLab = pkgs.mkShell {
          packages = developmentPackages ++ [ labRuntime labLinker ];
          BONAIRE_HIP_LIBRARY = "${labRuntime}/lib/libamdhip64.so";
          BONAIRE_LAB_LINKER = "${labLinker}/bin/ld.lld";
          BONAIRE_KERNEL_COMPILER = "${kernelCompiler}/bin/clang";
        };
      };
      checks.${system}.offline-fixtures = pkgs.runCommand "bonaire-offline-fixtures" {
        nativeBuildInputs = [ pythonEnv pkgs.gcc pkgs.bash pkgs.zstd pkgs.binutils ];
      } ''
        export PYTHONDONTWRITEBYTECODE=1
        export PYTHONPATH=${self}
        cc -std=c11 -O2 -march=btver2 -fPIC -shared \
          ${self}/references/prism/dequant_oracle.c -o "$TMPDIR/prism-oracle.so"
        cc -std=c11 -O2 -march=btver2 -fPIC -shared \
          ${self}/references/prism/kquant_oracle.c -o "$TMPDIR/kquant-oracle.so"
        export PRISM_ORACLE_SO="$TMPDIR/prism-oracle.so"
        export KQUANT_ORACLE_SO="$TMPDIR/kquant-oracle.so"
        python3 ${self}/references/mtp/build_oracle.py --out "$TMPDIR/mtp-cpu"
        export BONAIRE_MTP_ACCEPTANCE_SO="$TMPDIR/mtp-cpu/libmtp-acceptance-cpu.so"
        for fixture in test_kernel_package.py test_compile_pipeline.py test_codec.py test_codec_conventions.py test_codec_kquant.py test_package_pipeline.py test_prepared_weights.py test_extensions.py test_io_paths.py test_bonsai2b_io.py test_direct_isa_audit.py; do
          test -f "${self}/tests/$fixture"
          python3 -m unittest discover -s ${self}/tests -p "$fixture" -v
        done
        # This fixture assembles real instructions before disassembly.
        PATH=${pkgs.binutils}/bin:$PATH python3 -m unittest discover -s ${self}/tests -p test_jaguar_isa.py -v
        python3 -m unittest discover -s ${self}/tests -p test_linux_vm_bundle.py -v
        python3 -m unittest discover -s ${self}/tests -p test_mtp_acceptance.py -v
        python3 -m unittest discover -s ${self}/tests -p test_mtp_recurrent.py -v
        python3 -m unittest discover -s ${self}/tests -p test_bonsai27b_plan.py -v
        python3 -m unittest discover -s ${self}/tests -p "test_loyal_*.py" -v
        python3 ${self}/references/tokenizer_asset_tests.py -v
        python3 -m unittest discover -s ${self}/engines/qwen35/tests -p test_tuning.py -v
        python3 -m unittest discover -s ${self}/tests -p test_lab_dependencies.py -v
        python3 -m unittest discover -s ${self}/tests -p test_runtime_guard.py -v
        python3 -m unittest discover -s ${self}/bench/tests -v
        touch "$out"
      '';
    };
}
