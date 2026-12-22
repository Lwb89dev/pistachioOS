# pistachioOS — Process

> Una console che esegue Linux, non una distribuzione desktop adattata a una console.

**pistachioOS** è un sistema operativo Linux minimale per Nintendo Switch (prima revisione, Erista / Tegra X1), dedicato esclusivamente al retrogaming.
Si avvia da Hekate, carica lo stack hardware Switchroot e porta direttamente a un frontend grafico navigabile solo con il controller.

**Accensione → Launcher → Gioco → Launcher → Spegnimento.**

Questo documento indica a che punto è il progetto. Viene aggiornato a ogni traguardo.

---

## Stato

| | |
|---|---|
| **Fase** | Milestone 2: Linux baseline |
| **Release target** | `0.1.0-alpha` |
| **Hardware target** | Nintendo Switch Erista / Tegra X1 / ARM64 |
| **Ultimo aggiornamento** | 2026-12-22 |

Legenda: ⬜ da fare · 🟨 in corso · ✅ completato

## Roadmap

| # | Milestone | Stato |
|---|-----------|-------|
| M0 | Hardware e fattibilità | 🟨 |
| M1 | Backup e preparazione | ✅ |
| M2 | Linux baseline (Switchroot) | 🟨 |
| M3 | MVP: rootfs minimale, avvio automatico del frontend, RetroArch | ⬜ |
| M4 | Frontend pixel art completo | ⬜ |
| M5 | Ottimizzazione: avvio, consumi, profili energetici, temperature | ⬜ |
| M6 | Release `0.1.0-alpha` | ⬜ |

## A che punto siamo

- ✅ Hardware confermato: Tegra X1 T210 (Erista), avvio via RCM + Hekate 6.5.6
- ✅ Ricerca sulle soluzioni esistenti (Switchroot, Lakka, ES-DE): vedi [Feasibility Report](docs/FEASIBILITY_REPORT.md)
- ✅ Immagine completa della microSD verificata con SHA-256
- ✅ Backup della memoria interna (BOOT0/BOOT1/RAW GPP) verificato
- ✅ microSD ripartizionata (FAT32 16 GB per l'avvio, ext4 103 GB per il sistema)
- ✅ Baseline Switchroot L4T Noble 5.1.2 installata e avviata
- ⬜ Test hardware (GPU, stack grafico senza desktop, audio, Joy-Con, sospensione, temperature)

## Scelte di architettura

- **Base:** Switchroot L4T Ubuntu Noble 24.04 (kernel e driver Tegra), alleggerita senza desktop.
- **Avvio:** Hekate con autoboot diretto su pistachioOS, nessun menu. Su Erista l'avvio a freddo passa da RCM; il tasto Power usa la sospensione, così il jig serve solo dopo uno spegnimento completo. Un modchip resta un'opzione futura, senza impatto sul software.
- **Grafica:** da decidere con i test sul dispositivo: KMS diretto se supportato, altrimenti un server X minimale in kiosk, senza window manager né desktop.
- **Memoria interna:** mai scritta. Horizon OS resta come uscita di emergenza.

## Principi

- **Nessun desktop.** Niente display manager, barre, browser o software che non serva al gioco.
- **La UI è il prodotto.** Il sistema operativo resta invisibile.
- **Compatibilità hardware prima di tutto.** Kernel e driver Switchroot, nessun kernel custom nella prima release.
- **Solo microSD.** La memoria interna della console non viene mai toccata; Hekate e Horizon OS restano avviabili.
- **Backup prima di tutto.** Nessuna scrittura sulla scheda senza backup verificati con checksum.
- **Offline.** Nessun account, telemetria o connessione obbligatoria.
- **Build riproducibile.** Ogni componente esterno è tracciato con versione e checksum.
- **Prestazioni misurate, non promesse.** La compatibilità di ogni piattaforma viene dichiarata solo dopo i test sul dispositivo.

## Cosa non è incluso

pistachioOS non contiene né distribuisce ROM, immagini disco, BIOS protetti da copyright o chiavi della console.
Chi lo usa importa i propri dump, posseduti legalmente.

## Changelog del processo

- **2026-12-22**: Progetto avviato. Repository pubblicato con licenza MIT.
- **2026-12-22**: Hardware confermato (Erista), bozza del feasibility report, backup completo della microSD.
- **2026-12-22**: Backup completati (M1). Prima installazione di Switchroot L4T Noble 5.1.2 avviata sul dispositivo.

---

Licenza: [MIT](LICENSE)
