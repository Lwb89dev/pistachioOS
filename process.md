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
| **Fase** | Milestone 3: MVP (ultimi test di M2 in parallelo) |
| **Release target** | `0.1.0-alpha` |
| **Hardware target** | Nintendo Switch Erista / Tegra X1 / ARM64 |
| **Ultimo aggiornamento** | 2026-12-23 |

Legenda: ⬜ da fare · 🟨 in corso · ✅ completato

## Roadmap

| # | Milestone | Stato |
|---|-----------|-------|
| M0 | Hardware e fattibilità | 🟨 |
| M1 | Backup e preparazione | ✅ |
| M2 | Linux baseline (Switchroot) | 🟨 |
| M3 | MVP: rootfs minimale, avvio automatico del frontend, RetroArch | 🟨 |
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
- ✅ Test hardware principali: OpenGL 4.6 / GLES 3.2 su X11, Vulkan 1.1 rilevato, casse, Joy-Con attaccati, sospensione ripetuta (8 cicli su 8): vedi [Hardware tests](docs/HARDWARE_TESTS.md)
- ✅ Prima sessione console: X e RetroArch senza desktop, con Joy-Con configurati e tasto Power in sospensione. RAM usata: 648 MiB, contro 1742 con il desktop
- ✅ pistachioOS si avvia da solo al posto del desktop, che resta installato solo come riserva in caso di guasto
- ✅ Comandi da console: Joy-Con, levetta come croce, touch, tasti volume, Power breve per la sospensione e lungo per lo spegnimento
- ✅ Schermata principale da console: ES-DE 3.5.0 compilato per la Switch, con i colori di pistachioOS. Da lì si avvia un gioco e, chiudendolo, si torna all'elenco
- ✅ [Pistachio Drop](apps/pistachio-drop/README.md), app per Linux: si trascinano i propri dump e arrivano sulla console via Wi-Fi, con la copertina
- ✅ Aspetto di pistachioOS: 12 schemi di colore (6 coppie chiaro/scuro, una in stile HD-2D) e schermate di avvio proprie, dal logo di Hekate all'elenco dei giochi
- ⬜ Prossimi passi: emulatore NES predefinito, rimozione del desktop, icone e suoni originali
- ⬜ Test rimasti: consumo in sospensione prolungata, temperature sotto carico, dock, cuffie, Joy-Con Bluetooth

## Scelte di architettura

- **Base:** Switchroot L4T Ubuntu Noble 24.04 (kernel e driver Tegra), alleggerita senza desktop.
- **Avvio:** Hekate con autoboot diretto su pistachioOS, nessun menu. Su Erista l'avvio a freddo passa da RCM; il tasto Power usa la sospensione, così il jig serve solo dopo uno spegnimento completo. Un modchip resta un'opzione futura, senza impatto sul software.
- **Grafica:** server X minimale in kiosk, senza desktop. KMS diretto è stato provato sul dispositivo e non è utilizzabile con il driver Tegra.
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
- **2026-12-23**: Test hardware principali superati. KMS diretto escluso, scelto un server X minimale. Inizio di M3: prima sessione console funzionante sul dispositivo.
- **2026-12-23**: Avvio diretto in pistachioOS dopo un'accensione a freddo. Sistemati volume, touch, spegnimento e tasti dei Joy-Con che restavano bloccati.
- **2026-12-23**: ES-DE diventa la schermata principale. Se non parte, la console apre RetroArch e poi il desktop di riserva.
- **2026-12-23**: Prima versione di Pistachio Drop, provata copiando giochi e copertine sulla console.
- **2026-12-24**: Dodici temi e nuove schermate di avvio, installati e avviati sulla console. Corretto lo splash di Ubuntu che restava attivo: per il sistema l'avvio non finiva mai, ora si conclude in circa 14 secondi. Pistachio Drop 0.2.0 aggiunge l'avvio della Switch via USB, ancora da provare su una console vera.

## Componenti di terze parti

- [ES-DE](https://gitlab.com/es-de/emulationstation-de): licenza MIT, compilato dal sorgente ufficiale senza modifiche con `build/es-de/build.sh`.
- Copertine: archivio [libretro-thumbnails](https://github.com/libretro-thumbnails), scaricate da Pistachio Drop (si può disattivare). Non sono in questo repository.
- Tema Modern di ES-DE: licenza CC BY-NC-SA, uso non commerciale. Non è in questo repository, che contiene solo i colori e le immagini di pistachioOS: il tema viene costruito sulla console partendo dall'originale.

---

Licenza: [MIT](LICENSE)
