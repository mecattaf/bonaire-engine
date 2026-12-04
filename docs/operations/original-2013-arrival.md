# Original 2013 PS4 arrival and headless operation

This procedure takes an original CUH-10xx PS4 from the TV to a ventilated
shelf, connected by Ethernet through the BE550 to the NAS. Phase A ends only
after the particular unit works without HDMI at its final location. Phase B
qualifies computation under Codex supervision. Passing preparation checks on
Strix does not pass either phase on the console.

**Current state, 4 December 2026:** no PS4 has been contacted by this project.
The engine has host/lab tests and model preparation, but no qualified
whole-model PS4 inference. [STATUS](../../STATUS.md) states the implementation
frontier. [The headless run card](../../qualification/run-cards/original-2013-headless.md)
defines the sequence after first boot. Keep a separate copy of the
[private unit receipt](../../qualification/templates/original-2013-unit.json)
for every console.

The NAS remains the brain: Codex sessions, credentials, artifacts, deployment
and evidence review stay there. Strix compiles and prepares models. The PS4
runs the qualified workload and its local safety checks. Internet access,
GPU load and automatic reboot are separate capabilities; none follows merely
from an SSH login.

## Phase A From the TV to the final shelf

Use this as the TV-side order; the linked sections carry the exact branches.
Stop at the first missing gate rather than skipping it to reach the closet.

| Order | Physical operator | NAS/Codex preparation and pass condition |
|---|---|---|
| [1. Before power](#a1-identify-the-unit-before-power-and-network) | Read CUH/power label; inspect cord, vents and fan condition | Correct original unit and compatible supply recorded privately |
| [2. At the TV](#a2-preserve-firmware-and-choose-its-actual-entrance) | Start offline; read System Information; follow actual button legends | Firmware preserved; exact supported HEN/Linux entrance selected |
| [3. LAN path](#a3-establish-the-be550-path-without-exposing-orbis-to-updates) | Attach the identified Ethernet cable after its policy is ready | BE550 wired reservation; NAS path works; scoped Internet policy and real firewall prefix match |
| [4. External Linux](#a4-boot-the-matched-external-linux-system-with-a-display) | Launch the verified native payload with matching USB boot set | Correct kernel/modules/root; screen-confirmed host fingerprint; two NAS SSH sessions |
| [5. Before removing TV](#a5-qualify-management-fan-observation-and-hdmi-independence) | Observe airflow; keep display/controller for recovery | H0–H2 preliminaries pass, then HDMI removal keeps SSH and telemetry alive |
| [6. Move](#a6-move-only-after-a-clean-shutdown-and-complete-phase-a-at-the-shelf) | Clean shutdown; indicator fully off; relocate; attended launch at shelf | Same unit/key, new boot receipt; final-location HDMI-free check passes |
| [7. Handoff](#phase-b-headless-qualification-and-operation) | Leave vents open and recovery equipment reachable | Phase A receipt complete; only the next bounded Phase B stage is admitted |

### A0 Prepare the destination and recoverable inputs

Use a firm horizontal shelf with an unobstructed intake and exhaust, room for
cables and physical access to power and controller. Do not stack the console
on the NAS, router, another console or textiles. Sony's original-model guide
requires at least 10 cm from a wall and prohibits cramped spaces and closed
cabinets where heat accumulates. Its operating ambient range is 5–35 °C.
A sealed closet fails this gate. A ventilated closet needs a real path for
heat to leave the room; opening a cabinet door is the initial arrangement,
not evidence that the final arrangement will cool the console. Record the
inlet temperature separately from the APU reading. [Sony CUH-1001A safety
guide, precautions and specifications](https://manuals.playstation.net/document/pdf/CUH-1001A-1.5_3.pdf)

Have the working TV/HDMI cable, a paired controller and a data-capable USB
cable, Ethernet, and the identified boot USB available together. A USB
keyboard helps at the first Linux console. Use an ambient-air thermometer
at the console's inlet for cooling qualification; a surface or APU reading
does not supply that air temperature. Keep recovery equipment reachable after the
move: the present exploit route is not a demonstrated unattended cold boot.

For either console already used at home, account for saved Wi-Fi before its
first power-on there. An unplugged Ethernet cable does not prevent a saved
wireless connection. Apply the previously verified per-device Internet
denial to its wireless identity too, or perform the initial inventory where
that saved network cannot be joined. Do not change the household's SSID or
disconnect everybody's network. At the TV, uncheck **Settings → Network →
Connect to the Internet** until the reviewed A3 LAN path is ready.
[Sony's PS4 wireless-disconnection setting](https://www.playstation.com/en-gb/legal/ecodesign/)

Select and hash a complete boot set before writing USB. The earlier NixOS
work is [dotfiles PR 819](https://github.com/mecattaf/dotfiles/pull/819), source
`326941685e1fb58938da82341ca357afdb8fc2a7`. Its default kernel targets a
different southbridge. The **universal** candidate contains Aeolia support;
its original-console boot is unqualified. Do not select the default image
because its filename says `ps4-dummy`.

The universal image and guarded writer were rebuilt on Strix from the pinned
branch on 4 December. The [current preparation receipt](original-2013-prepared-image.json)
records their exact paths, sizes and checksums. The image is 9,920,577,536
bytes, requiring a nominal 16 GB or larger USB. Its whole-file hash differs
from the November image: use the new receipt. The writer's read-only image
inspection passed; physical USB writing and console boot remain untested.
Before each later `nix build`, check Strix `/nix` free space and stop below
25 GB. No NAS build fallback.
That receipt also identifies the kernel/modules and FAT-root boot files,
including the loader source and ELF/BIN hashes. Those included payloads
still need the actual firmware/launcher check in A2/A4; a rebuilt image
does not qualify an exploit entrance or a 14.02 payload automatically.
Use the branch's guarded USB writer: inspect its plan, match the selected
whole USB's serial and byte capacity, then perform the explicit attended
write and complete readback hash. Preserve the internal Sony disk.
[Boot installation procedure](https://github.com/mecattaf/dotfiles/blob/326941685e1fb58938da82341ca357afdb8fc2a7/docs/ps4-dummy-install.md)

Keep a second, known complete recovery boot set and its own checksum list.
Never mix a kernel, initramfs or modules from different builds. The first
root remains external USB; an internal filesystem-image install is a later
storage change, not required for headless operation.

### A1 Identify the unit before power and network

Photograph the CUH model and power label; retain serial numbers privately.
The target is the launch design, CUH-10xx. A CUH-11xx or CUH-12xx is a later
fat revision: record the mismatch and re-evaluate its board rather than
quietly qualifying it as the 2013 unit. The exterior label gives a useful
starting point, but Linux still records the real GPU and southbridge.
[Sony model-label locations](https://www.playstation.com/en-us/support/hardware/ps4-find-serial-and-model-numbers/)

| Observation | Action before continuing |
|---|---|
| Japanese, US or European unit | Keep the exact CUH suffix, electrical label, UI language and confirm/cancel buttons in its own receipt. Region is not a kernel selector. |
| Input voltage/frequency not proven compatible with the local supply | Leave unplugged until the exact unit's supply compatibility is established. Do not infer universal input from shape, another unit or a plug adapter. |
| Missing label, suspect replacement PSU, damaged cord, liquid residue, grinding fan, unusual smell or obvious blockage | Stop ordinary bring-up and resolve the physical condition. Software cannot qualify damaged cooling or power hardware. |
| Different storage or previous owner's setup | Record it; do not initialize, repartition, delete games/saves or install a PUP as a setup shortcut. |

Sony's original Japanese family announcement lists 100–240 V, 50/60 Hz,
whereas the US CUH-1001A safety guide lists 120 V, 60 Hz. Those documents do
not establish what an aged or repaired individual unit contains. Use its
actual rating and appropriate approved cord; do not prescribe a travel
transformer as a generic workaround. [Sony Japanese launch specifications](https://sonyinteractive.com/jp/press-releases/2013/130909a/),
[US model safety guide](https://manuals.playstation.net/document/pdf/CUH-1001A-1.5_3.pdf)

Connect HDMI and controller while equipment is off, then power up on the
ventilated TV-side surface. Follow the on-screen button legends; do not
hard-code cross as confirm or circle as cancel on an imported system. Leave
the network disconnected, including saved Wi-Fi, for this first inventory.

### A2 Preserve firmware and choose its actual entrance

Read **Settings → System → System Information → System Software**. Record
the complete version. Do not enter *System Software Update* to inspect it.
Do not sign in to PSN, initialize or accept an update prompt for this
project. Disable system-software automatic downloads and automatic restart;
inspect/cancel a queued update without launching it. Record rest-mode
settings and disable its Internet connectivity for bring-up.
[System Information](https://manuals.playstation.net/document/en/ps4/settings/system.html),
[Automatic Downloads](https://manuals.playstation.net/document/en/ps4/settings/autoupdate.html),
[Rest-mode features](https://manuals.playstation.net/document/en/ps4/settings/standbymode.html)

Prefer an already working compatible entrance. Otherwise pin the exact
firmware row in [WebKitty](https://github.com/ArabPixel/WebKitty/tree/21b24736b22f926310776c2e1880b790f5716799)
and record host, exploit chain, HEN version, payload format and SHA256.
Serve the selected existing host locally rather than inventing another
exploit wrapper. A browser exploit obtaining HEN and a native HEN launcher
executing Linux are separate steps.

| Actual firmware/condition | Contingency |
|---|---|
| Existing lower-firmware entrance works | Preserve it. Select its supported native Linux payload; there is no need to update to 14.02. |
| 12.00–13.52 without a working entrance | Match the exact current WebKitty/Afterglow support row, including intermediate versions; do not generalize a range from its endpoints. |
| 14.00 or 14.02 | Afterglow is a real published chain. For 14.02, original CUH-1004A/Aeolia A2 success is reported with GoldHEN 2.4b18.14 and multiboot. Use the specifically matching payload. |
| Above 14.02, unsupported row or unknown version | Stop exploit selection. This investigation establishes no working route there. Preserve the unit and firmware. |
| PPPwn selected | Follow its Ethernet/PPPoE topology explicitly; ordinary router DHCP is a different network mode. Restore the normal BE550 LAN plan before headless admission. |
| Exploit shuts down or hangs | Record the exact stage and upstream warning; preserve storage. Do not repeatedly trigger a failing chain or close a browser that reports unsafe surviving handles. Resume through its documented recovery with the physical operator present. |

[Afterglow upstream](https://github.com/well0nez/afterglow-web/tree/587c00a564c4765b78ab413e400a392efdd9a780),
[exact CUH-1004A report](https://github.com/blue0x1/ps4-multiboot/issues/18)

The historical `ps4-linux/ps4-linux-loader` URL returned 404 during this
refresh. Do not treat an indexed README as an available download. WebKitty
and [multiboot beta 9](https://github.com/blue0x1/ps4-multiboot/releases/tag/v1.5.0-beta.9)
have current payload artifacts, but each still needs its own pinned identity
and matching boot set. Firmware 14.02 has a separately named multiboot
payload; a generic filename is insufficient.

### A3 Establish the BE550 path without exposing Orbis to updates

Before enabling the console's LAN connection, establish the scoped Internet
policy. The BE550 V1/V2 manuals document a native per-profile Internet pause
under **HomeShield → Parental Controls**: create a profile containing only
this PS4's wired MAC and pause its Internet access. Start with that native
feature if it is available on the installed version, and verify both that
the NAS remains reachable and that Internet access is denied. A BE550
feature called *Access Control* may block LAN membership,
which would also remove the NAS path; it is not automatically equivalent to
a WAN-only pause. Check the installed BE550 hardware/firmware's documented
behavior. Prove that the chosen per-device policy preserves NAS access while
denying Internet access, or use a previously verified isolated LAN entrance.
Do not disconnect the household WAN, change the router's LAN subnet or
replace everybody's DNS as a shortcut. Automatic-update checkboxes alone are
not network isolation. Check every active path, including IPv6 if present;
a DNS failure alone does not demonstrate WAN denial. Keep the saved wireless
identity covered until Orbis is deliberately using the reviewed wired path.
[BE550 V1 HomeShield profile pause, page 59](https://static.tp-link.com/upload/manual/2023/202307/20230721/1910013423_Archer%20BE550_UG_REV1.0.0.pdf#page=63)

On the BE550, retain its existing subnet and DHCP server. Add a reservation
for this console's **wired** MAC and an unused address in that subnet.
The BE550 manual places this under **Advanced → Network → DHCP Server →
Address Reservation**; match the installed version's UI. Record BE550 LAN
prefix, reserved address, NAS address and cable/port. Do not use a guest or
isolated client network that prevents access to the NAS.
[BE550 V1 user guide, DHCP reservation](https://static.tp-link.com/upload/manual/2023/202307/20230721/1910013423_Archer%20BE550_UG_REV1.0.0.pdf)

The prepared NixOS first-boot firewall allows `10.42.0.0/24` and the unit's
own Tailscale interface. NAS's connected Ethernet route was that prefix on
4 December; still verify the actual BE550 lease and console cable path.
If the real BE550 prefix differs, select/build the
reviewed actual prefix before USB writing. Do not disable the firewall after
an inaccessible first boot. Tailscale enrollment is this unit's own identity
and may require a deliberate, narrow Internet exception under Linux; it is
not necessary for NAS access on the same wired LAN.

In Orbis select LAN cable/DHCP and record View Connection Status. A lease is
not a PSN login, a Linux lease or an SSH test. Keep PSN unused. Confirm the
router client entry against the physical unit before making its reservation.

### A4 Boot the matched external Linux system with a display

Choose a single reviewed route. The project route is the Aeolia-capable
**universal** NixOS candidate with its modules and external root. If it does
not boot, the multiboot original-console report supplies a separately
qualified community baseline candidate; it is not permission to mix its
initramfs into NixOS or overwrite the internal disk.

Load the actual native format: GoldHEN PayLoader LaunchPad uses ELF;
Payload Guest uses BIN. Renaming a file does not convert it. If using FTP,
transfer binaries in binary mode and verify full hashes. Do not send an
empty TCP probe, HTTP request or `nc -z` to PayLoader port 9090; the prior
boot record reports that killing the listener.
[Pinned launch/format procedure](https://github.com/mecattaf/dotfiles/blob/326941685e1fb58938da82341ca357afdb8fc2a7/docs/ps4-dummy-install.md)

Keep `bzImage`, `initramfs.cpio.gz`, first-line `bootargs.txt`, `vram.txt`,
modules and checksum receipt together. NixOS `boot.kernelParams` does not
change this externally loaded kernel. `vram.txt` can override the payload's
nominal reservation. Do not copy a new dynamic-GTT recommendation onto the
old pinned kernel without checking its actual support. Do not select Sony's
*Format as Extended Storage* for the prepared USB.

The prepared 128 MiB carve-out is an experimental configuration for this
headless compute path. WebKitty now recommends 512 MiB for current kernels
using GTT; that is separate community guidance, not a result for this image.
The pinned psX documentation distinguishes an existing GTT allocation path
from true runtime resizing of the physical carve-out, which it does not
provide. Selecting a 512 MiB-named payload while `vram.txt` remains 128 does
not change the experiment. A different carve-out needs its own complete
hashed boot set, actual memory map, A1 review and capacity budget; use the
paired 1024 MiB recovery set only through its documented complete-file
procedure. No carve-out size has passed this project's original console.
[WebKitty recommendation](https://github.com/ArabPixel/WebKitty/pull/54),
[pinned psX memory contract](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/docs/PS4-DYNAMIC-MEMORY.md)

At the Linux console, record boot ID, kernel, command line, CUH, GPU/southbridge,
root mount and modules. Keep internal SATA disabled under the first NixOS
profile. Record the newly generated SSH host fingerprint on the physical
screen before accepting it on NAS:

```sh
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256
ip -br address
```

Never copy another machine's private host key or bypass host-key checking.
Connect from NAS with the existing public login key and run
`ps4-host-check --json`. Verify both a new SSH session and a separate
long-lived observation session. Keep all harnesses and credentials on NAS.

If the desktop goes black but SSH works, collect boot/display logs before
calling it a failed kernel boot. Original Aeolia reports distinguish a
working initramfs from an incorrect monitor mode; one December 4 repair
used explicit 1080p60 timing. The headless image needs no desktop. Do not
restart a working session's compositor or user manager to chase a TV mode.
[Original-console display report](https://github.com/blue0x1/ps4-multiboot/issues/30)

### A5 Qualify management, fan observation and HDMI independence

Before GPU work, use the run card's H0–H2 gates: identity, the two real hwmon
readings, the actual fan setpoint, idle thermal trace, fresh lease and
physical fan/airflow observation. No readable fan RPM or memory-junction
sensor is supplied by the current driver. A plausible APU number is not a
fan test.

With the console stationary, idle and still attended, unplug HDMI only after
NAS SSH and telemetry are stable. Verify the same boot ID, continuing
telemetry and a fresh SSH connection. Do not move it while powered. If
HDMI removal destabilizes the system, restore the display path and retain
the failed evidence; the unit has not passed headless admission.

Demonstrate the ordinary recovery entrance while the display is available.
After a planned clean shutdown, normal power-on must still reach Orbis,
the recorded HEN path and the matching external Linux boot. This is an
attended cold-boot recovery drill, not an abrupt-power-loss experiment.
Do not test suspend/resume, Linux-to-Linux kexec, watchdog resets or power
cuts as recovery shortcuts.

### A6 Move only after a clean shutdown and complete Phase A at the shelf

Sony prohibits moving the system while its indicator is lit/blinking.
Stop the test workload, retain evidence, shut down cleanly, wait for the
indicator to go fully off, then disconnect and move it. Do not carry the
running console to preserve a Linux session.
[Sony original-model handling instructions](https://manuals.playstation.net/document/pdf/CUH-1001A-1.5_3.pdf)

At the final shelf, use a temporary display/HDMI extension and controller
for the attended Orbis → HEN → Linux launch. This second physical launch
is still **Phase A**. Repeat H0–H2 for the new boot: LAN identity, boot ID,
host key, root identity, sensors/setpoint and physical airflow, the full
300-s idle trace in the final inlet arrangement, and a fresh governor with
a new telemetry file and boot-bound lease. The earlier location's trace or
lease does not pass this step. Repeat the HDMI-removal check there. The TV
can then be removed from ordinary use while recovery equipment remains
reachable.

Phase A passes when all receipt gates are explicitly passed: correct
physical unit/power, preserved firmware/recovery, matched Linux boot set,
protected storage, pinned NAS SSH trust, actual BE550 reachability, both
sensors/setpoint and observed airflow, and stable operation with HDMI
disconnected at the final ventilated location. Any missing gate leaves it
TV-attached/attended. A closed-door thermal trial is not a substitute for
ventilation.

## Phase B Headless qualification and operation

Follow the [original-console headless run card](../../qualification/run-cards/original-2013-headless.md)
serially. Codex on NAS reads each result and admits the next bounded stage;
the PS4 enforces the lease locally before submission. A model cannot
authorize another model, run instructions from its text or approve its own
qualification.

| Gate | Work allowed after earlier gates pass | Result needed before advancement |
|---|---|---|
| H0 management | Read-only inventory, boot/storage/network and log capture | Actual CUH-10xx/Liverpool/Aeolia identity, matching source/module map, trusted NAS path |
| H1 cooling observations | Named sensors/setpoint and physical fan/inlet checks | Both readable, plausible stable readings; airflow observed; no unusual noise/smell |
| H2 fail-closed supervision | Idle governor and synthetic private-root fault fixtures | Missing/stale/mismatched sensor/setpoint/lease refuses work; no live sensor tampering |
| H3 first device execution | A1 review, then unchanged tiny A2 self-test | Required identity/EOP evidence and zero numerical mismatches, no GPU faults |
| H4 memory and coherence | Small allocation/coherence, then reviewed increases | Exact checksums; no OOM/swapout/reset; measured headroom and temperature |
| H5 bounded thermal workload | Short serial correct workloads, then longer reviewed repeats | Stable temperature trend, observed fan response where natural load exercises it, exact repeated outputs |
| H6 published model | Only a complete ready package with its graph/tokenizer/reference proofs | Actual original-console token/logit/16K and memory gates; prepared weights alone do not enable this stage |
| H7 routine service | One qualified model/slot with NAS scheduling | Cancel/exit recovery, local lease enforcement, telemetry/evidence retention and operator recovery all pass |

Closet cooling must pass under the real intended, ventilated placement.
Record inlet and APU trends together, and stop if hot exhaust recirculates.
Do not wrap the console, obstruct vents or artificially heat its intake to
test margins. APU sensors do not measure GDDR5 or PSU hotspots, and none of
these checks proves an aged console cannot fail.

**Headless session** means this boot performs its admitted jobs without a
display. **Unattended cold boot** requires a separately demonstrated path
from power-off through exploit and Linux without a person. It is not
established by current preparation or the community report. Until it is
qualified, Codex must not remotely reboot, suspend or power-cycle the PS4;
a power outage requires the Phase A physical launch. Place the console so
that this remains possible, including the Japanese/US units at home.

Every unit gets its own device profile, boot receipt, host key, calibration
and readiness record. Shared package bits may be reused after hashes match;
a CUH suffix, region or the success of one sibling unit does not copy fan,
thermal, memory or cold-boot qualification to another.
