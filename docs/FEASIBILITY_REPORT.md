# Feasibility Report — M0 (bozza)

Stato: **bozza in corso**. Fonti consultate il 2026-12-22; i punti marcati *da verificare* richiedono test sul dispositivo.

## 1. Hardware target

- Nintendo Switch 2017, SoC **Tegra X1 (T210, Erista)**: confermato dal descrittore USB in modalità RCM (`0955:7321`, "Tegra Erista") e da Hekate → Console Info.
- Console non patchata: RCM + Fusée Gelée funzionante (testato con fusee-nano + Hekate 6.5.6).

## 2. Soluzioni esistenti

### Switchroot — L4T Ubuntu Noble 24.04

| Voce | Dato | Fonte |
|------|------|-------|
| Ultima release | L4T **5.1.2**, build 2026-05-13 | download.switchroot.org/ubuntu-noble |
| Varianti | `kubuntu` (KDE), `ubuntu-unity`; GNOME rimandato; **nessuna variante minimal** | wiki install guide |
| EOL | ELTS 04/2034 | wiki/linux |
| Hekate minimo | 6.0.6 | wiki install guide |
| Kernel | L4T kernel 4.9 (gitlab.com/switchroot/kernel/l4t-kernel-4.9) | wiki sd-card-guide |
| GPU | driver proprietari NVIDIA Tegra: Vulkan, OpenGL, OpenGL ES, EGL, CUDA | wiki linux-features |
| Joy-Con | supporto completo (no NFC/IR); richiede *Dump Joy-Con BT* da Nyx | wiki |
| Audio | speaker, cuffie, HDMI fino a 5.1, microfono | wiki linux-features |
| Energia | profili via `nvpmodel` (`nvpmodel_t210.conf` per Erista); OC opzionali da ini | wiki linux-features |
| Dock | fino a 4K30 / 1440p60 (dock originale) | wiki linux-features |
| Sleep | "Deep Sleep" supportato | wiki linux-features |
| Limiti noti | Snap senza accelerazione GPU; niente HW decode GStreamer (FFmpeg sì); bug frame pacing nei driver Xorg NVIDIA | wiki common-issues |

**Installazione:** Hekate → Tools → Partition SD Card → crea partizione ext4 → *Flash Linux*.
⚠️ Il partizionamento **cancella tutta la SD** tranne i file di Hekate: i file FAT32 (se > 1 GB) e l'emuMMC in partizione vanno salvati prima e ripristinati dopo (Hekate → Backup/Restore eMMC).

### Lakka Switch

- Versione **6.1** (`Lakka-Switch.aarch64-6.1.7z`), Hekate ≥ 6.0.1.
- Installazione: estrazione sulla partizione FAT32 + avvio da *More Configs*. **Nessun partizionamento.**
- Kernel/stack grafico: non documentati nelle pagine lette (*da verificare* ispezionando l'immagine).
- Ruolo: riferimento appliance e **baseline hardware non distruttiva** (Joy-Con, RetroArch, temperature) senza toccare le partizioni.

### ES-DE

- Renderer OpenGL desktop (default) o GLES 3.0 (`-DGLES=on`, pensato per Raspberry Pi).
- `-DDEINIT_ON_LAUNCH=on`: rilascia renderer/finestra/audio al lancio del gioco → uso con KMS/framebuffer diretto.
- Su Raspberry Pi OS richiede di default un display server (Xorg/Wayland) e un sound server.
- Il driver Tegra espone OpenGL desktop completo → il renderer OpenGL standard è candidato; GLES non necessario (*da verificare*).
- Va compilato nativamente per ARM64; l'AppImage non è considerata (vedi specifica).

### dArkOS

- Solo riferimento UX/struttura directory (*audit da completare*).

## 3. Rischio principale: stack grafico senza desktop

Il driver Tegra L4T è proprietario. Nessuna fonte consultata documenta **GBM** o **SDL2 KMSDRM** su questo stack; i riferimenti disponibili parlano di Xorg.

Opzioni, in ordine di preferenza, da testare in M2:

1. **SDL2 KMSDRM / EGL su DRM** direttamente: il più leggero, ma probabilmente non supportato (niente GBM).
2. **Xorg minimale in kiosk**: un solo server X senza window manager e senza desktop, avviato da systemd, che esegue solo frontend ed emulatori. È la strada più probabile; non è un desktop environment.
3. Wayland minimale (es. cage): solo se 1 e 2 falliscono; supporto NVIDIA Tegra non verificato.

## 4. Strategia proposta

1. **Base:** rootfs Switchroot Noble 5.1.2 (kernel, DTB, driver, firmware, pacchetti L4T), alleggerita togliendo KDE/Unity, display manager e servizi desktop. Più avanti, valutare una rootfs mmdebstrap con i soli pacchetti L4T.
2. **Grafica:** decisa dai test di M2 (sezione 3).
3. **Frontend:** ES-DE compilato nativamente (renderer OpenGL, `DEINIT_ON_LAUNCH`); in alternativa Pegasus; frontend custom solo come ultima scelta.
4. **Emulatori:** RetroArch + core aarch64; standalone solo con vantaggio misurato.
5. **Test hardware senza rischi:** Lakka 6.1 sulla FAT32 esistente, prima di qualsiasi partizionamento.

## 5. Rischi

| Rischio | Impatto | Mitigazione |
|---------|---------|-------------|
| Niente KMSDRM/GBM sul driver Tegra | Serve Xorg minimale | Kiosk X senza WM, servizi minimi |
| Il partizionamento di Hekate cancella la SD | Perdita di dati/emuMMC | Backup verificati + **seconda microSD** per i test |
| Bug frame pacing con Xorg NVIDIA | Stuttering | Test frame pacing in M2; workaround Switchroot |
| Togliere pacchetti dalla rootfs rompe dipendenze L4T | Boot o GPU non funzionanti | Rimozione progressiva con test a ogni passo |
| Upgrade di release Ubuntu non supportati | Reflash obbligatorio | Restare su Noble; aggiornamenti manuali testati |

## Fonti

- https://wiki.switchroot.org/wiki/linux/l4t-ubuntu-noble-installation-guide
- https://wiki.switchroot.org/wiki/linux/linux-features
- https://wiki.switchroot.org/wiki/common-issues
- https://wiki.switchroot.org/wiki/sd-card-guide
- https://download.switchroot.org/ubuntu-noble/
- https://www.lakka.tv/doc/Nintendo-Switch/
- https://www.lakka.tv/get/linux/switch/
- https://gitlab.com/es-de/emulationstation-de/-/raw/master/INSTALL-DEV.md
