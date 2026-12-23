# Hardware tests: Linux baseline (M2)

Status: **in progress**. Measured on 2026-12-23 on a Nintendo Switch Erista (T210), handheld mode, charging,
with a stock Switchroot Ubuntu Noble 5.1.2 (Unity) image. Nothing was tuned before measuring.

## Results

| Area | Result | Evidence |
|---|---|---|
| Kernel / BSP | OK | Linux 4.9.140-l4t, L4T R32.3.1, Ubuntu 24.04.4 |
| OpenGL (X11) | OK | 4.6, NVIDIA 32.3.1, direct rendering |
| OpenGL ES (X11, EGL 1.5) | OK | ES 3.2, NVIDIA |
| Vulkan | OK (device enumeration only) | NVIDIA Tegra X1, API 1.1.85; llvmpipe is also listed |
| SDL2 x11 | OK | video driver initialises |
| SDL2 KMSDRM | Not usable | fails even with `tegra-udrm modeset=1` loaded and Xorg stopped |
| EGL on GBM / Wayland | Not available as shipped | `eglInitialize` fails |
| Internal display | OK | DSI-0, 1280x720 at 60 Hz |
| External display (dock) | Not tested | DP-0 disconnected |
| Audio, speakers | OK | test tones heard clearly |
| Audio, headphones and HDMI | Not tested | devices detected |
| Joy-Con (attached) | OK | combined device: 18 of 18 mapped buttons and 4 axes over full range; SL/SR are not mapped on it |
| Joy-Con (Bluetooth) | Not tested | |
| Touchscreen | OK | on-screen keyboard used during setup |
| Wi-Fi | OK | SSH over WLAN |
| Suspend / resume | OK | 8 of 8 timer-woken cycles of about 18 s with RetroArch running, plus manual suspends of up to 29 minutes |
| Battery | OK | reported; full charge is 92% of design capacity |

## Baseline numbers

| Metric | Value |
|---|---|
| Boot (kernel + userspace) | 20.1 s (8.7 + 11.4), bootloader excluded |
| RAM used, Unity desktop | 1742 of 3991 MiB, with update tools running |
| Root filesystem used | 8.9 GB |
| CPU / GPU limits (Handheld profile) | 1428 MHz / 460.8 MHz |
| CPU / GPU temperature, near idle | 33.5 C / 32 C |

## Findings

1. **The frontend will run on a minimal Xorg, without a desktop.** X11 is the only display path verified to work.
2. **KMSDRM is ruled out for the MVP.** Loading `tegra-udrm` creates `/dev/dri/card0`, but no connectors appear and
   `drmModeGetResources` returns `EINVAL` with the standard libdrm, so SDL2 reports "kmsdrm not available".
   NVIDIA's own libdrm (`libdrm.orig`) also returned no resources, but it was only tried while Xorg was running.
3. **Vulkan is limited to 1.1.** Emulator cores that need a newer version must use OpenGL. Applications must
   also select the NVIDIA device explicitly, or they may pick llvmpipe (software rendering).
4. **Memory can be recovered.** GNOME Software (about 467 MiB) and Update Manager (about 309 MiB) were the largest
   processes by resident memory. The console image needs neither.
5. **A second Power press while the console is falling asleep cancels the suspend.** Entering suspend takes about
   3 seconds, but the screen goes dark earlier. This was reproduced on purpose once; an earlier failure shows the
   same key timing with a different error code. The interface should say that the console is suspending.
6. **The console session needs far less memory.** Used RAM is 648 MiB with RetroArch in its menu, against 1742 MiB
   on the Unity desktop.
7. **RetroArch's `udev` controller driver can leave buttons stuck.** The kernel drops queued input when a reader falls
   behind, which was seen on the console during start-up and play. RetroArch 1.18.0 does not handle that notice
   (`SYN_DROPPED`), so a lost release keeps the button held. With a release dropped on purpose, `udev` misbehaved in
   3 of 3 runs (Down ignored in two, endless scrolling in one) and `sdl2` was correct in 3 of 3. The session uses `sdl2`.
   Why Down was ignored is not explained.
8. **True fullscreen breaks touch in RetroArch.** It captures the mouse and moves the pointer back to the centre.
   Windowed fullscreen covers the same area without a desktop and does not.
9. **The Power button reports `KEY_SLEEP`.** logind therefore needs the `HandleSuspendKey` settings for it, not only
   `HandlePowerKey`.

## Remaining tests

- [x] KMSDRM with `tegra-udrm` loaded and Xorg stopped
- [x] Audio playback: speakers
- [ ] Audio playback: headphones, HDMI, and speakers after resume
- [x] Joy-Con buttons and sticks, attached
- [ ] Joy-Con over Bluetooth
- [x] Suspend and resume, repeated
- [x] Cold boot straight into the console session
- [ ] Overnight suspend, with battery drain measured
- [ ] Dock output
- [ ] Temperatures and clocks under sustained GPU load
