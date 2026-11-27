# Implementation frontier

Primary reference: Garlic upstream e8263d9cea086297d826092b668d5c86a89a793a. Orbis donor: 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee. The final PS4 handoff is authoritative.

MEASURED on Strix: pinned Clang 21.1.8 is available; libdrm 2.4.125 builds from its pinned tarball. Synthetic governor/lease and SHA256 known-vector tests build for Jaguar and pass inside runtime-test. These are host checks, not console qualification.

Harvested: unchanged control bundle and its GPL source. Kernel package, codec, DRM runtime and Orbis instrumentation lanes are active. Predeclared gate criteria are in qualification/gates.json.

No console gate has passed. No console has been contacted. No inference or performance is claimed. The canonical control bundle remains unchanged; the source rebuild's reported speech-kernel scratch rejection is under investigation and does not qualify as a rebuilt bundle.

Next: integrate the device/diagnostic boundary, collect formal kernel tooling evidence, and run the combined host suite on Strix. Root is coordinating the shared checkout; rollback is the last journal Git bundle.

## Unknowns and proposed defaults

GitHub owner/name/visibility/license remains D1: preserve local source through journal bundles. Boot-config V, first-line DPM settings, southbridge image selection and isolated Orbis link remain boot-thread/operator actions. Live Gufo and the boot branch remain untouched.
