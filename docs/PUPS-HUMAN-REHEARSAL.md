# First attended PS4 controller rehearsal

**Before any power-on**, verify this unit’s [network isolation](operations/original-2013-arrival.md#a3-establish-the-be550-path-without-exposing-orbis-to-updates). Cover the saved Wi-Fi identity and Ethernet, including IPv6 if present. For Linux keep local NAS access. An unplugged cable, failed DNS or automatic-update setting alone cannot establish isolation. If uncertain, keep the unit off and rehearse on paper.

**Use one CUH-1003A, its paired DualShock 4 and a visible display.** The first physical objective is a controlled start, one reversible change of selection and a clean return to fully off. A second person can log what happens while the operator holds the pad. Working alone, keep the sheet beside the screen and pause after each change. No model run, radio setup or new hardware is necessary to learn the menu.

The [Linux preflight](PUPS-ADMISSION.md) recorded a disabled NAS network root. Keep the Linux trial blocked until its prerequisites have been separately established **before power-on**. An independent stock-menu observation ends in the stock OS. The offline practice below needs no console.

## Practice first, with no devices

From the repository root, use the [existing simulated recording](../qualification/control/example.json).

```sh
python3 -B qualification/control/pad.py rehearse --interactive \
  --unit example qualification/control/example.json
```

For this example only, enter `home`, `functions`, then `home` when prompted. The example displays an Up hold of 104 ms and a Down hold of 93 ms. Those are invented USB durations. Try a deliberately wrong first label. The expected result is a nonzero exit at that prompt. This exercises the operator check without opening an input device or sending anything. The program displays the expected label, so a correct entry proves only what the operator typed.

Use the [simulated frame recording](../qualification/control/example-frames.json) to practice checking an independent observation. Enter the same three labels from the sheet. Here `--blind` hides the expected labels and gestures. **Always watch the actual display during a real run.** This mode compares a completed log after the fact. For a negative control, change only `--expect up,down` to `--expect down,up`. It should stop before asking for a label.

```sh
python3 -B qualification/control/pad.py rehearse --blind --unit example \
  --expect up,down qualification/control/example-frames.json
```

Copy the [blank log](../qualification/control/human-log.txt) to paper or a private directory outside the checkout. Use a fresh copy for each real start or separate USB reproduction. This optional shell fragment creates a new directory and prints its path.

```sh
ps4_observation_dir=$(mktemp -d "$HOME/ps4-observation.XXXXXXXX") &&
  install -m 600 qualification/control/human-log.txt "$ps4_observation_dir/log.txt" &&
  printf '%s\n' "$ps4_observation_dir"
```

Record UTC for the milestones. For individual gestures, use one elapsed clock, starting at an identified UTC event. Record its resolution and the times of press, release and first stable new selection. If you cannot observe an edge, write `?`. Never infer the missing time from a later rehearsal. A transition can complete before release. Keep private identifiers, user names, codes and screen images out of these records.

## Choose the correct starting state

Check the **console indicator**. The controller's light bar can change color or go dark independently. Have the charged pad, a known data cable and the correct display input available. Keep the unit stationary and ventilated. Check the physical unit against the private record. Only the chosen console should receive input.

| Initial observation | First action and how to label the session |
|---|---|
| Dark, AC maintained after a witnessed stock shutdown | Log `off after stock`. Press the paired pad's PS button once and release. A separate trial started with the console button establishes that path only. |
| Dark, AC maintained after a witnessed Linux shutdown | Log `off after Linux` with the previous receipt alias. Try the same paired-pad start once. Record whether stock UI returns and accepts input. This is the important missing comparison. |
| Orange | Record `rest`. If authorized to resume, use a paired PS or console button once. Check for suspended work before any shutdown. A resume is a separate observation. [Network wake](https://manuals.playstation.net/document/en/ps4/settings/standbymode.html) depends on stock rest settings. Leave them unchanged. |
| Solid white | Identify the existing session. From a normal stock screen start a menu-only record. For known Linux use the verified Linux session below. Do not send a wake action. |
| Transitioning, previous power loss, unknown source or no visible state | Wait for a settled observation. Record an unknown prior shutdown or AC restoration separately. Stop on recovery or storage checks. Do not induce a power cut to create a test case. |

Watch for [blue followed by white](https://manuals.playstation.net/document/en/ps4/basic/power.html) and log the actual transition. Record the first stable screen separately. If a button press appears ineffective, stop this attempt. Diagnose the display, unit and pad before a separately recorded fallback. A second blind press can act on a different screen.

## Run one visible round trip

1. Reach the usual home screen with the operator present. Handle any ordinary profile choice privately. End the recorded sequence before authentication, an unexpected update, storage recovery, pairing or other interruption. Never record private input. Verify the physical button mapping. [Custom assignments can contradict the displayed legends](https://www.playstation.com/en-us/support/hardware/ps4-accessibility-settings/). An unknown mapping blocks gestures that depend on it.
2. Start on a known highlighted tile in the **content row**. Give the tile a short alias such as `home-a`. Write the expected destination before acting. Tap and release physical D-pad **Up** once. Confirm the [function screen](https://manuals.playstation.net/document/en/ps4/basic/screens.html) and record which item actually has focus, for example `functions-b`. The first observation may establish the specific item. Mark any previously unknown focus as discovery.
3. Only while the expected function screen is visible, tap and release **Down** once. Confirm the original row **and the original tile**. Stop on skipped items, an extra move, a dialog or an unexpected return. For later repetitions, predict the exact destination before each press. The home row can reorder as applications are used. Avoid absolute counts of left or right presses.
4. For a stock-only session, end the gesture sample here. With the display still visible, use **Power → Turn Off PS4**, looking under **Power Options** if necessary. Check the actual choice before confirming. Record the request, transition and fully dark indicator separately. Orange means the console entered rest. Record that outcome and end this attempt. Keep the power transition out of the replay sample.

If the starting state was uncertain, a witnessed normal stock shutdown provides a known starting point for the *next* session. Preserve the prior incomplete record.

## Reproduce the observed gestures on NAS

**Finish the console session before moving the pad.** USB evdev on NAS measures a separate performance of the gestures. It cannot observe the pad's Bluetooth session with the PS4. Keep two independent records. Use the first session to define the expected physical buttons and screen labels. For a fresh visual comparison, have an observer write down the actual focus on a later attended run using the same aliases, without looking at the expected sequence. Keep the records linked by session alias and row numbers. Re-entering the same sheet used for capture checks transcription only.

1. With the console confirmed off, inspect `ls -l /dev/input/by-path/` before and after connecting the genuine DS4 to NAS with its USB data cable. Identify the new joystick link at the physical port and its literal `/dev/input/eventN` target. Stop on ambiguous links, a missing device or insufficient read permission. Avoid general input access, elevated capture, remapping and driver changes.
2. Use [the recorder](../qualification/control/pad.py) from the checkout. Replace all illustrative values with the verified node, unit alias, physical confirm and observed highlights. Run the directory command above again for USB reproduction and keep that terminal open. Check that `ps4_observation_dir` points to the new private directory. If confirm is unknown or the effective mapping cannot be represented, keep the paper record only. This example assumes Cross confirms.
3. Wait for the ready message. Press **Up**, release fully, press **Down**, release fully. Leave sticks, triggers and the PS button alone. Record the exit status. Only a successful capture is usable. Redirection can leave an empty file on failure. Start a fresh record after diagnosis.

```sh
(
  set -euC
  umask 077
  : "${ps4_observation_dir:?Create the private USB rehearsal directory first}"
  python3 -B qualification/control/pad.py capture --record-frames --unit original-1 \
    --device /dev/input/event17 --confirm cross \
    --screens home-a functions-b home-a > "$ps4_observation_dir/menu.json"
)
```

Take the value for `--expect` from the physical plan, independent of the JSON. List physical buttons in order, lowercase, separated by commas without spaces. The check below requires a complete Up press and release followed by a complete Down press and release. A reversed pair fails. At each prompt, type one label from the fresh observation. The final focus counts too. If the observations are missing, mark that portion incomplete.

```sh
python3 -B qualification/control/pad.py rehearse --blind --expect up,down \
  --unit original-1 "${ps4_observation_dir:?}/menu.json"
```

The original v1 format remains the default. It records button names, holds and supplied labels. `--record-frames` creates v2, adding two validated digital changes per gesture. Each row holds Linux event type, code, value, microseconds from that press to the event, and microseconds from that press to its synchronization report. For D-pad Up the type, code and press value are `3,17,-1`. Down uses `3,17,1`. Each release uses the same axis and zero. Offline validation checks the event pairs against the listed gestures and durations before prompting. `--expect` requires v2. Both versions support `--blind`. Neither stores analog samples, gaps between gestures, UTC, screen images or indicator state. The file is editable. Internal consistency cannot establish its provenance or whether the PS4 responded.

The [input limits](PUPS-CONTROL.md) include 32 gestures, 120 seconds total and five seconds per hold. Never use a recorded hold or observed UI delay to time the next action. Return the recovery pad to its own console. Recheck a real movement at the next attended start. Confirm a second matching round trip on a separate attended start before treating this sequence as a repeatable **human checklist**. An incorrect focus must stop it.

## Linux handoff and shutdown are separate tests

If the operator selected an admitted Linux session in advance, end the stock input record before the [attended handoff](PUPS-ON-DEMAND.md). Keep the display, recovery pad, wired path, switch and NAS available. Record the handoff time. Require the pinned host key, changed boot ID, wired unit identity, actual root and a second independent login before marking Linux reachable. Keep raw identity and diagnostic evidence in the separate private unit receipt.

Use the [H0–H2 run card](../qualification/run-cards/original-2013-headless.md) before any workload. Record each gate separately. A usable SSH session establishes management only. A display-free job also requires the [stationary HDMI independence check](operations/original-2013-arrival.md#a5-qualify-management-fan-observation-and-hdmi-independence) at the intended placement. Keep HDMI attached for this first controller observation.

For shutdown, stop dispatch, drain work and outstanding I/O, preserve results, close the workload and verify governor exit and lease revocation if active. Only in the verified **PS4 Linux** session may the authorized operator request ordinary [`systemctl poweroff`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html). Never issue it on NAS or Strix. Record the request, any shutdown evidence, SSH loss and the physical indicator separately. The command queues shutdown. Keep power and the network root available through completion. If the light cannot be observed, mark shutdown unconfirmed. The earlier Linux shutdown record lacked that physical check. A new boot needs new admission evidence.

## When to stop

| Symptom | Safe next observation |
|---|---|
| Animated screen, charged pad, no selection change | End the sequence. Check which unit and user own the controller. An animation alone cannot tell you whether the controller works. For recovery on the intended running stock console, use [Sony's USB controller procedure](https://manuals.playstation.net/document/en/ps4/basic/usecontroller.html) separately. Keep the pad on that unit. |
| White light, no image | Check the selected input and [display path](https://www.playstation.com/en-us/support/hardware/ps4-picture-sound-issues/). If already handed off, check independently verified Linux management. With neither channel, send no keys. |
| Persistent abnormal light, thermal warning, missing fan or unusual smell | End use and follow [Sony's indicator and safety guidance](https://www.playstation.com/en-us/support/hardware/ps5-ps4-power-indicator-lights/). A test log never takes priority over physical safety. |
| Network loss, shutdown stall or missing evidence | Stop dispatch. Preserve power, storage and the network where safe. Inspect locally. Do not resubmit, force power off, suspend or assume the console is off. |

## What Bluetooth 5.4 can establish

The [NAS inventory and candidate review](PUPS-ON-DEMAND.md) found no radio at the time and a disabled Bluetooth service. No radio is needed for USB capture or Linux shutdown. For the owned dongle, separately correlate its physical USB port, vendor/product ID, controller index, chipset, firmware and Classic BR/EDR support. A local inventory is sufficient for identification. Leave pairing, addresses and service settings alone. Never link the NAS and PS4 with a host-to-host USB cable.

A wake-only client supplies no menu feedback. A registered second-screen client supplies limited input. Neither establishes the selected item. [Display alternatives](PUPS-FEEDBACK.md) remain unverified on this firmware. Before any future assisted input, require the intended unit, an independently observed matching selection, one bounded action, the observed result and a working local stop. Any mismatch ends the attempt. The current tool **never transmits**. No number of matched rehearsals qualifies blind replay, unattended cold boot or a four-console controller.
