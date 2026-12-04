# Original 2013 PS4: arrival checklist

Operator index to the [full guide](original-2013-arrival.md). Use one
[private unit receipt](../../qualification/templates/original-2013-unit.json)
per CUH-10xx, including each Japanese/US unit. No physical USB target is
selected; USB writing and console boot remain unqualified.

## Phase A: TV-attached through the final-shelf check

- [ ] **First facts:** photograph CUH/power labels; establish supply/cord
  compatibility before power. At the TV, record actual firmware and button
  legends. Preserve firmware, internal storage and the recovery entrance.
  [Unit and firmware branches](original-2013-arrival.md#a1-identify-the-unit-before-power-and-network),
  [firmware/loader review](firmware-entrance-review.md).
- [ ] Start offline, including **saved Wi-Fi**; leave PSN/updates unused.
  Prepare the ventilated shelf, inlet thermometer and reachable
  TV/HDMI/controller/boot-USB recovery equipment. A sealed closet fails.
  [A0–A2](original-2013-arrival.md#a0-prepare-the-destination-and-recoverable-inputs).
- [ ] Select one complete, matching boot set. Current NAS inputs:
  - Original universal: `/tmp/ps4-arrival-20261204/original-universal-326941.img`,
    SHA256 **1811866c…**; [full image/boot identities](original-2013-prepared-image.json).
  - Optional Aeolia contingency: `/tmp/ps4-arrival-20261204/original-aeolia-phy-9676b7.img`,
    SHA256 **3799e9a5…**; [candidate and opt-in conditions](original-2013-aeolia-phy-candidate.json).
    PHY polling is **disabled**. It is not the default boot choice.
  - Guarded writer: `/tmp/ps4-arrival-20261204/writer/bin/ps4-usb`.
    Inspect its plan; identify the whole USB by serial/capacity before the
    attended write/readback. Keep the Sony disk untouched. Match full receipt
    hashes and the complete kernel/modules/root set.
- [ ] Establish the **scoped BE550 LAN policy before connecting**: this unit's
  wired reservation, NAS reachability and verified WAN denial, including its
  saved wireless identity. Match the real LAN prefix to the image firewall.
  [A3 network procedure](original-2013-arrival.md#a3-establish-the-be550-path-without-exposing-orbis-to-updates).
- [ ] Boot the reviewed firmware/HEN/loader with display attached. Match the
  physical-screen SSH fingerprint before pinning NAS trust; prove fresh and
  observation SSH sessions. Install/hash-check diagnostics and prove
  runtime-test before H2. [A4 and verified installation commands](original-2013-arrival.md#a4-boot-the-matched-external-linux-system-with-a-display).
- [ ] Complete read-only H0–H2 preliminaries: identity, actual sensors/fan
  setpoint, observed airflow, the **300-s idle trace**, fresh telemetry and
  boot-bound lease. Test HDMI removal and attended cold-boot recovery while
  the display remains available.
  [A5](original-2013-arrival.md#a5-qualify-management-fan-observation-and-hdmi-independence),
  [H1 trace](../../qualification/run-cards/original-2013-headless.md#h1-sensor-and-physical-fan-observations),
  [H2 instructions](../../qualification/run-cards/original-2013-headless.md#h2-lease-and-supervisor-behavior).
- [ ] Shut down cleanly; move only with the indicator fully off. At the final
  shelf, perform an **attended Orbis → HEN → Linux relaunch** with temporary
  display/controller. Repeat H0–H2, the full 300-s trace, fresh governor/lease
  and HDMI-free SSH/telemetry check for this new boot. Only then complete
  Phase A; earlier-location evidence does not pass.
  [Final-shelf handoff](original-2013-arrival.md#a6-move-only-after-a-clean-shutdown-and-complete-phase-a-at-the-shelf).

## Phase B: genuinely headless H0–H7

Follow the [run card](../../qualification/run-cards/original-2013-headless.md)
serially; Codex supervises from NAS. Final-shelf H0–H2 may carry forward only
within the same uninterrupted boot and unchanged cooling arrangement.

| Gate | Admit only the named next work |
|---|---|
| H0 | Read-only unit, boot, storage, network and driver identity. |
| H1 | Both sensors/setpoint, physical airflow and complete idle trace. |
| H2 | Verified governor, fresh boot-bound lease and fail-closed synthetic checks. |
| H3 | First GPU work: A1 no-shader EOP review, then unchanged tiny A2 self-test. |
| H4 | Small coherence/allocation checks, then reviewed capacity increases. |
| H5 | Bounded correct workloads and observed cooling response. |
| H6 | Model inference only with a complete ready package and its console gates. |
| H7 | One qualified model/slot with NAS scheduling, recovery and local admission. |

**No GPU test submissions before H3; prepared weights do not authorize model
inference.** Retain evidence and in-flight ownership on
[stop conditions](../../qualification/run-cards/original-2013-headless.md#stop-conditions);
follow the [recovery record](../../qualification/run-cards/original-2013-headless.md#recovery-record).
Keep recovery equipment reachable. Unattended cold boot is unqualified:
no remote reboot, suspend or power-cycle shortcut; another boot requires the
attended Phase A launch and fresh H0–H2 evidence.
