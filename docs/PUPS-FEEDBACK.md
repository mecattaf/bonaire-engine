# Seeing which PS4 menu item is selected

**Keep the existing display and paired controller available for stock startup.**
Once Linux is running, the NAS can supervise inference without continuing
to navigate the console UI. A Bluetooth wake request and a local recording
of controller buttons provide no evidence that the highlighted item on a
particular screen changed.

## What already-owned devices can show

| Channel | Observable information | Limit on this CUH-1003A |
|---|---|---|
| Display and front indicator | Visible selection, unexpected dialogs, unit power transitions | Requires an operator. Check the console label and TV input. [Sony's indicator guide](https://manuals.playstation.net/document/en/ps4/basic/power.html) distinguishes white, orange and dark. |
| [PS Remote Play](https://manuals.playstation.net/document/en/ps4/basic/remoteplay.html) on a compatible phone or computer | A live view of normal stock screens and interactive control | Sony [requires current software](https://www.playstation.com/en-us/remote-play/). The [release history](https://www.playstation.com/en-us/support/hardware/ps4/system-software-info/) lists 14.05 above the recorded 13.52. Preserve the existing firmware. |
| [PS4 Second Screen](https://manuals.playstation.net/document/en/ps4/basic/remoteplay.html) | Basic navigation, keyboard and additional information for supported games | No documented general mirror or focused-menu-item query. [Registration](https://manuals.playstation.net/document/en/ps4/settings/app.html) itself needs a displayed code. |
| [playactor discovery](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/discovery/model.ts#L79-L91) | Identity fields and awake or standby state if the console responds | The ISC-licensed client's declared fields provide no stable focus signal. A timeout is ambiguous. |
| [HDMI Device Link](https://manuals.playstation.net/document/en/ps4/settings/devicelink.html) | Some TV control functions with compatible equipment | Behavior depends on TV, active feature and input. No documented screen or focus readback to NAS. |
| [Admitted Linux session](PUPS-ADMISSION.md) | Pinned host identity, new boot, mounts, temperatures, lease, trial exit and results | Available after Linux entry. SSH loss alone cannot confirm shutdown. |

Sony's [mobile setup](https://www.playstation.com/en-us/support/games/playstation-remote-play-on-mobile-devices/)
also specifies one primary PS4 per account. [Connection requirements](https://www.playstation.com/en-us/support/games/ps4-remote-play-connection-troubleshooting/)
include internet connectivity and the same account. [Manual registration](https://www.playstation.com/en-us/support/games/remote-play-settings/)
still uses a displayed number. There is no supported basis here for four
headless stock screens under one account on the recorded firmware. No
client was installed and no registration, firmware or account change was made.

## Check the actual focus before a second press

1. While attended, read the current [System Information](https://www.playstation.com/en-sk/support/hardware/playstation-system-software-application-version/)
   and local profile on the display. Avoid the update menu. Note whether
   [automatic login](https://manuals.playstation.net/document/gb/ps4/settings/autologin.html)
   is already active. Its selected user depends on who last enabled it.
2. Check any existing [custom button assignments](https://www.playstation.com/en-us/support/hardware/ps4-accessibility-settings/).
   Onscreen prompts can disagree with those assignments. Record one
   harmless movement, its new highlight and a return to the original
   highlight. Stop at unexpected focus, pairing, sign-in or update prompts.
3. If [text to speech](https://manuals.playstation.net/document/en/ps4/settings/accessibility.html)
   already works, compare the spoken label with the screen at each step.
   Availability depends on sales region, US English and screen support.
   Treat it as operator assistance only. Never record private codes.
4. Use the [USB rehearsal](PUPS-CONTROL.md) separately to document the
   gestures. Keep the attended Linux transition independent. A successful
   NAS connection to the verified fresh Linux boot ends the need for
   controller feedback during the job. At the end, request a clean Linux
   shutdown after draining work and confirm the physical indicator goes dark.

This separates a feasible headless inference session from the unresolved
fully unattended cold start. The available evidence gives no performance
or control reason to migrate the engine to the stock OS.
