{ lib, fetchFromGitHub, llvmPackages_21, cmake }:

llvmPackages_21.stdenv.mkDerivation {
  pname = "clrx";
  version = "0.1.9-fb8fbf9";
  src = fetchFromGitHub {
    owner = "CLRX";
    repo = "CLRX-mirror";
    rev = "fb8fbf972e19ea1fb1f7a9c8d84fdef1bf7cc3df";
    hash = "sha256-VDg31MEzEy/klU/leXLRslCYnPgR51nl6vdNXZkW3g8=";
  };
  nativeBuildInputs = [ cmake ];
  cmakeFlags = [
    "-DCMAKE_POLICY_VERSION_MINIMUM=3.5"
    "-DNO_CLWRAPPER=ON"
    "-DBUILD_TESTS=ON"
    "-DBUILD_SAMPLES=OFF"
    "-DBUILD_DOCUMENTATION=OFF"
    "-DGCC5CXX11NEWABI=ON"
  ];
  doCheck = true;
  checkPhase = "ctest --output-on-failure";
  postInstall = ''
    install -Dm644 ../COPYING "$out/share/licenses/clrx/COPYING"
    install -Dm644 ../COPYING.LIB "$out/share/licenses/clrx/COPYING.LIB"
  '';
  postFixup = ''
    mkdir -p "$out/share/clrx"
    cat > "$out/share/clrx/source.json" <<'EOF'
    ${builtins.toJSON {
      repository = "https://github.com/CLRX/CLRX-mirror";
      revision = "fb8fbf972e19ea1fb1f7a9c8d84fdef1bf7cc3df";
      source_sri = "sha256-VDg31MEzEy/klU/leXLRslCYnPgR51nl6vdNXZkW3g8=";
      compiler_version = llvmPackages_21.clang.version;
      qualification = "CPU-only assembler/disassembler; no GPU driver or execution";
    }}
    EOF
    (cd "$out"; sha256sum bin/clrxasm bin/clrxdisasm > share/clrx/SHA256SUMS)
  '';
  meta = {
    description = "Pinned GCN assembler/disassembler for offline Bonaire byte inspection";
    homepage = "https://github.com/CLRX/CLRX-mirror";
    license = with lib.licenses; [ gpl2Plus lgpl21Plus ];
    platforms = [ "x86_64-linux" ];
  };
}
