import hashlib,json,pathlib,subprocess,sys,tempfile

archive=pathlib.Path(sys.argv[1])
revision=sys.argv[2]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix="bonaire-preview-extracted-") as temporary:
    directory=pathlib.Path(temporary)
    subprocess.run(["tar","--zstd","-xf",str(archive),"-C",str(directory)],check=True)
    root=directory/"bonaire"
    sums={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        expected,name=line.split("  ",1)
        assert name not in sums
        path=root/name
        assert path.resolve().is_relative_to(root.resolve())
        assert digest(path)==expected,name
        sums[name]=expected
    actual={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    assert actual==set(sums)|{"SHA256SUMS"}
    with (root/"source.tar").open("rb") as stream:
        source_revision=subprocess.check_output(["git","get-tar-commit-id"],stdin=stream,text=True).strip()
    assert source_revision==revision
    drop=json.loads((root/"drop.json").read_text())
    assert drop["engine_commit"]==revision and not drop["ready_for_c1"]
    for name in ("bonaire-diag","bonaire-governor"):
        binary=root/"bin"/name
        dynamic=subprocess.check_output(["readelf","-d",str(binary)],text=True)
        headers=subprocess.check_output(["readelf","-l",str(binary)],text=True)
        assert "(NEEDED)" not in dynamic and "INTERP" not in headers
    for name in ("libdrm-2.4.125.txt","musl-1.2.6.txt","static-notices.json"):
        assert (root/"share/bonaire/licenses"/name).is_file()
    out=directory/"verified-identity"
    subprocess.run(["qemu-x86_64","-cpu","max,-avx2,-fma,-fma4,-bmi2,-avx512f",
                    str(root/"bin/bonaire-diag"),"identity","--dry-run","--out",str(out)],check=True,
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    observed=json.loads((out/"run.json").read_text())
    assert observed["artifacts"]["engine_commit"]==revision
    assert observed["artifacts"]["runtime_sha256"]==sums["bin/bonaire-diag"]
    assert observed["passed_gate"] is False and observed["provenance"]=="mock"
    print(json.dumps({"schema_version":1,"provenance":"lab-archive-verification","console_qualified":False,
        "engine_commit":revision,"archive_sha256":digest(archive),"archive_bytes":archive.stat().st_size,
        "manifest_files_verified":len(sums),"source_tar_commit_verified":True,
        "static_no_interp_or_needed":True,"licenses_present":True,"restricted_qemu_identity":observed,
        "archive":archive.name},indent=2))
