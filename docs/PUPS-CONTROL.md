# A cold start and a clean stop for one original PS4

**Keep the NAS in charge of the job and leave the PS4 off between jobs.**
The first useful test is one attended cycle on the original CUH-1003A.
Use the paired pad, USB data cable, temporary display, wired network and
existing Linux network root. Keep the NAS and switch powered through shutdown.

A pad plugged into the NAS reports its inputs to Linux. It cannot observe
another connection between that pad and the PS4. The method here is to
observe the real screens once, then **reproduce the gestures separately**
with the USB pad on the NAS. This records menu choices and durations without
recording Bluetooth traffic or handling pairing secrets. The recorder never
transmits anything to the console. It cannot prove the screen changed.

## Separate evidence for each transition

Use a private sheet per unit. Record UTC times, placement, firmware, physical
pad label and the expected console and Linux identities. Keep addresses,
screenshots, PINs and account details out of the input file. Mark the first
missing observation as the stopping point. Do not retry a power or menu
action on a timeout.

| Stage | What to do once | Evidence needed to progress |
|---|---|---|
| Fully off | Check the selected unit and its recovery pad. Check NAS root and model availability. | Indicator dark. Orange means rest mode. Silence on Ethernet is inconclusive. |
| Power on | Use the paired pad's PS button or the console button. | Observe blue followed by white and the intended console on the display. A recorded PS tap cannot establish wake. |
| Stock menu | With the real controller, note a short local label for the screen and highlighted selection before and after each press. | Confirm each selection visually. Stop at recovery, login challenges, update prompts or mismatched focus. Never record PIN entry. |
| Linux entry | End the menu recording at the known handoff. Use the existing [attended launch](PUPS-ON-DEMAND.md). | Require a pinned host key, changed boot ID, expected wired identity and root. Loss of the stock menu service alone proves nothing. |
| Run | Complete the [headless admission checks](../qualification/run-cards/original-2013-headless.md) for this boot and the selected bounded trial. | Preserve every exit status, numerical receipt, telemetry and any faults. A failed gate ends the test. |
| Stop | Stop new work, drain I/O and GPU work, keep in-use resources through completion, save results and close the model. | With the correct live Linux identity verified, the operator can request ordinary systemctl poweroff **on the console**. Never emulate a button hold in Linux. |
| Fully off again | Keep the network root available until shutdown completes. | Preserve the shutdown journal if available. Observe the indicator fully dark, independently of SSH loss. On a stall, keep power attached and inspect locally. |

If still in the stock OS, use Sony's **Power → Turn Off PS4** on the
verified screen. [Sony's power guide](https://manuals.playstation.net/document/en/ps4/basic/power.html)
distinguishes a complete shutdown from rest mode. Its
[network wake option](https://manuals.playstation.net/document/en/ps4/settings/standbymode.html)
depends on rest mode. A previous Linux shutdown reached System Power Off in
the journal. A paired-pad cold start after that shutdown still needs a
physical trial. Repeat the entire cycle after clean Linux shutdown before
considering another unit. Record the two cold starts separately.

## Rehearse without any hardware

From the repository root on the NAS, print a synthetic two-gesture example.

```sh
python3 -B qualification/control/pad.py rehearse --unit example qualification/control/example.json
```

Add `--interactive` for one checkpoint at a time. Type the current selection
label from the private sheet. A mismatch stops the rehearsal before the
next gesture is shown. Labels are manual observations. This software has
no video feed, SSH connection, power interface or send mode.

## Capture a rehearsal on the NAS

1. While using the actual console, note which physical button confirms
   selections. Record only menu movement. For example, an upward tap
   might take `home` to `functions`, then a downward tap returns to `home`.
   Give different highlights different labels. A screen name alone can
   hide a wrong selection. Keep the actual [paired controller](https://manuals.playstation.net/document/en/ps4/basic/usecontroller.html)
   usable for recovery. Finish the attended console cycle before moving it.
2. Connect one genuine Sony DS4 over USB to the NAS. Use the pad's physical
   port and the newly appearing joystick link in `ls -l /dev/input/by-path/`
   to identify its literal `/dev/input/eventN`. Recheck after reconnecting.
   Use only a host account with read access to that one node. Avoid blanket
   input-group membership. No Bluetooth service is required.
3. Replace the illustrative event number and labels below. Work in a private
   directory outside the repository for output. Start with a harmless
   D-pad round trip. Leave the real PS button alone during the first test.
   Press one button at a time, then release it fully. Supply one more
   label than the number of gestures. A failed capture emits no usable record.

```sh
(
  umask 077
  set -C
  python3 -B qualification/control/pad.py capture --unit original-1 \
    --device /dev/input/event17 --confirm cross --screens home functions home \
    > "$HOME/original-1-menu.json"
)
python3 -B qualification/control/pad.py rehearse --interactive \
  --unit original-1 "$HOME/original-1-menu.json"
```

The Python standard library uses the NAS Linux x86-64 evdev ABI directly.
The NAS had no Python evdev module or evtest executable during preparation.
The selected open descriptor must match a USB hid-playstation device,
Sony 054c with product 05c4 or 09cc, and the exact gamepad axes and button
map. These checks filter mistakes. They cannot authenticate the hardware.
No keyboard stream, motion sensor or touchpad is recorded. The device is
opened read-only with no grab. Only the D-pad, Cross, Circle, Options and
PS are accepted. A dropped frame, unexpected button, diagonal, repeat,
substantial stick motion or incomplete release invalidates the run.
Capture is bounded to 32 gestures and 120 seconds. Holds over five seconds
are rejected. Times describe the rehearsal and must never drive blind replay.

The [Linux 7.3.4 driver](https://github.com/gregkh/linux/blob/v7.3.4/drivers/hid/hid-playstation.c#L563-L577)
and [evdev interface](https://github.com/gregkh/linux/blob/v7.3.4/include/uapi/linux/input.h#L133-L179)
define the mapping and queries. See [Linux event framing](https://www.kernel.org/doc/html/latest/input/event-codes.html).
No driver or third-party tool source is bundled.

## What to qualify for a headless installation

* **Start.** Compare an ordinary paired-pad start after stock shutdown
  and after Linux shutdown. Only after both observations, check the
  existing dedicated radio against the [chipset and restoration limits](PUPS-ON-DEMAND.md).
  The 5.4 label cannot establish compatibility. The wake candidate supplies
  no menu input. Avoid persistent radio changes.
* **Navigate.** Test one harmless directional press on a verified,
  [registered second-screen session](https://manuals.playstation.net/document/en/ps4/settings/app.html)
  while watching the display. Check each resulting highlight. A menu
  transition without an observable result remains attended.
  [playactor 08a68e11](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/cli/commands/send-keys.ts#L39-L47)
  (ISC) exposes directions, enter, back, option and PS. It does not expose
  arbitrary controller buttons. Its [connection path](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/device/resolved.ts)
  invokes the waker. Use [check](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/cli/commands/check.ts)
  only for the coarse awake, standby or unknown indication. If a normal
  installed title is needed, evaluate [start-id with no-auto-quit](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/cli/commands/start-id.ts)
  before considering multiple menu steps. Title launch alone proves no
  Linux transition. No registered session has been tested here.
* **Stop.** A Linux shutdown request needs neither Bluetooth nor menu
  input. Without an independent indicator observation, leave the state
  as shutdown requested or unknown. Never infer permission to power-cycle
  from an unreachable host.

The example and regression tests use simulated data only. No controller,
radio, console or account was exercised during preparation.
