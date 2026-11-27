# Host preview

Class: safe, CPU mock only. This command runs on Strix and opens no GPU. It checks the portable binary, record schema and mock allocation boundary:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-engine -- \
  /home/tom/.local/bin/runtime-test -- \
  ./result-static/bin/bonaire-diag identity --dry-run \
  --out /tmp/bonaire-preview-identity
```

Choose a new output directory for every invocation. Expect exit 0, `platform=mock`, `gate_verdict=dry_run`, `passed_gate=false`, and `gpu_dispatched=false`. A mock run cannot settle A1 or any later console gate.

Builds run on Strix through fleet-exec. Before every nix build, inspect `df -h /nix` there and stop below 25 GB free. The default package uses the Nix closure; `#static` supplies the binaries for the standalone drop. Kernel compilation uses the separately pinned Clang and package manifests, not the host compiler target.

## Unknowns and proposed defaults

No console result follows from this preview. Restore source from the journal bundle if the temporary checkout has aged out.
