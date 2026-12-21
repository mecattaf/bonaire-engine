# Linux on demand on the original PS4

**Keep the console fully off between jobs.** A paired DualShock 4, its data cable, a screen and the existing NAS are enough for the attended route. There is no demonstrated need for an Orbis inference port. A fully automatic cold launch into Linux remains unproven.

Begin with the [NAS and console prerequisites](PUPS-ADMISSION.md). The disabled network root is a blocker even with all model files present. The [USB pad recorder and interactive rehearsal](PUPS-CONTROL.md) capture only an operator’s reproduction of the gestures. Review the [NFS and interrupt evidence](PUPS-PROBE.md) before any workload. The [500 GB disk](PUPS-LOCAL-DISK.md) has no qualified cache directory.

## What has worked

On the original CUH-1003A, [the December Linux trial](operations/live-linux-9b.md) ran the 9B control on the GPU. Its later long run tripped the thermal limit. The December 5 operator record shows a requested Linux shutdown reaching System Power Off in the journal and subsequent loss of SSH. It omits physical indicator confirmation. Neither a full remote start cycle nor Pack of Pups on hardware was demonstrated.

Sony documents [power from off](https://manuals.playstation.net/document/en/ps4/basic/power.html) with the console button or the PS button of a paired controller. A dark indicator means off. Orange means rest mode. Sony's [network start setting](https://manuals.playstation.net/document/en/ps4/settings/standbymode.html) uses rest mode with network connectivity. There is no evidence here of Ethernet wake from fully off after Linux. Do not rely on Linux suspend preserving the GPU, storage or lease.

## One attended cycle

1. On the NAS, queue the job and verify the existing network root, Ethernet and model storage are available for this unit. Keep them available through shutdown. Keep a screen and the paired pad at hand. Start only the selected machine.
2. Press the PS button or the console button. Observe blue then white and confirm the expected console screen. Follow the [existing attended Linux launch](https://github.com/mecattaf/bonaire-engine/blob/6cd3f9baf903c6787a64fc6f0ca65b9d15814456/docs/operations/original-2013-arrival.md#L394-L416). Stop on unexpected recovery, pairing or update prompts. A white light or menu response alone does not establish Linux readiness.
3. On the new boot verify the host key, changed boot ID, root and model mounts, device identity, sensors, memory and new boot-bound governor lease. Repeat the [admission checks](https://github.com/mecattaf/bonaire-engine/blob/6cd3f9baf903c6787a64fc6f0ca65b9d15814456/docs/operations/original-2013-arrival.md#L419-L462) appropriate to the workload. Keep the 80 °C factory target, clocks and placement unchanged. The earlier cooldown requires both sensors below 72 °C. Never clear a latch by replacing the governor. An unavailable sensor, stop signal or lost lease ends work.
4. Stop dispatch, drain I/O and GPU work, save results and evidence, close the model and release buffers. The attending operator can then request ordinary [systemctl poweroff](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html) on the verified **console** Linux session. Keep the NAS and switch on. The request returns before shutdown completes. Confirm the indicator goes fully dark. A disconnected SSH session cannot establish this. If shutdown stalls, keep power and storage connected and inspect locally.
5. For a second job repeat from off. Record power, menu, Linux readiness, governor admission, loading, first result and shutdown separately. Treat RAM caches, recurrent state and all leases as gone. A successful headless job on one boot proves nothing about the next cold boot.

## What a NAS Bluetooth adapter might add

The December 21 passive inventory found no USB radio on the NAS. Its headless profile disables the Bluetooth service. Leave fleet settings alone during identification. Match the new adapter's physical USB port to its controller, exact chipset, firmware and Bluetooth Classic (BR/EDR) capability. A 5.4 label alone is insufficient. No adapter was exercised here.

| Stage | Evidence | Remaining limit |
|---|---|---|
| Power | [pywakepsx-on-bt](https://github.com/FreeTHX/pywakepsx-on-bt/blob/4811a11e4a8620d327d468a69d2be6a6a303340c/README.md) is a Linux wake tool relying on an already paired pad and privileged, chip-specific adapter support. | [Its compatibility notes](https://github.com/FreeTHX/pywakepsx-on-bt/blob/4811a11e4a8620d327d468a69d2be6a6a303340c/pywakepsx_on_bt/strategies/README.md) exclude Realtek for this implementation and flag persistent changes on some devices. Require a dedicated supported radio, no persistent changes and an observed recovery path. |
| Menu | Sony documents [registered second-screen clients](https://manuals.playstation.net/document/en/ps4/settings/app.html). [playactor](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/src/cli/commands/send-keys.ts#L39-L47) exposes limited menu keys, succeeding [ps4-waker](https://github.com/dhleong/ps4-waker/blob/8c6a96f6aab58f436e0e270a3fd27a846cb138b7/README.md#L29-L40). | Requires a responsive registered console. Menu input does not establish complete gamepad behavior or a reliable path through unexpected dialogs. |
| Gamepad | [GIMX's Linux PS4 Bluetooth guide](https://gimx.fr/wiki/index.php?connectiontype=BT&device=Pad&ostype=linux&platform=ps4&title=Guide) and [Bluetooth connector](https://github.com/matlo/GIMX/blob/e44a1cc9823939165d3d92418e9d679c66496ee1/core/connectors/btds4.c) are precedents. | That recipe depends on a genuine controller for authentication and additional USB hardware for setup. It does not establish a dongle-only, no-purchase solution. |
| Linux | The NAS can verify the Linux identity and supervise admission once the OS is up. | The transition from cold console menus to a fresh Linux session remains the main unattended-start gap. No startup or power service is installed. |

For multiple original units, retain separate identity and admission records. Sony's [controller pairing guide](https://manuals.playstation.net/document/en/ps4/basic/usecontroller.html) explains why moving one pad between systems requires pairing again. Keep each recovery path independently usable. Qualify one complete cycle before attempting to coordinate multiple workers.

These are research references only. The pinned pywakepsx-on-bt and ps4-waker projects use MIT, [playactor declares ISC](https://github.com/dhleong/playactor/blob/08a68e11bf4f3857c3387d0e15af1af5a5a9349b/package.json#L35) and GIMX uses GPLv3. No controller code was imported.
