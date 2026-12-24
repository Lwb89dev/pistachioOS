# Pistachio Drop

App per Linux che copia sulla console i dump fatti dalle proprie cartucce. Si trascinano i file nella finestra, si preme **Copia sulla Switch** e compaiono nell'elenco dei giochi.

- Riconosce NES, Super Nintendo, Game Boy, Game Boy Color, Game Boy Advance, Mega Drive, Master System e Game Gear. Se un file è ambiguo (`.bin`, `.7z`), chiede la console.
- Trova la Switch da sola sulla rete di casa. La password serve una volta e non viene salvata.
- Ogni copia viene verificata con SHA-256. Un gioco già presente non viene sostituito senza chiedere.
- I file originali vengono solo letti.
- Cerca da sola le copertine, in base al nome del file e alla console. Se il nome è ambiguo non ne mette nessuna. Si può spegnere dal menu.

Non contiene né scarica giochi.

## Avvio della Switch

La scheda **Avvio Switch** controlla le release di Hekate su GitHub a ogni avvio dell'app. Scarica l'ultimo payload Erista dalle [release ufficiali CTCaer](https://github.com/CTCaer/hekate/releases), controlla l'hash SHA-256 pubblicato da GitHub e lo seleziona per l'avvio. GitHub riceve la normale richiesta di rete dal tuo computer. Il download avviene in una cartella privata di Pistachio Drop. Puoi scegliere un altro `.bin`: gli aggiornamenti di Hekate non lo sostituiscono; **Usa Hekate** scarica e seleziona di nuovo la release ufficiale.

Per inviarlo serve [`fusee-launcher.py`](https://github.com/Smeat/fusee-launcher) con `intermezzo.bin` nella stessa cartella, oltre a PyUSB e libusb. Pistachio Drop prova a trovare `fusee-launcher` nel `PATH`; altrimenti puoi indicare lo script con **Scegli…**. Su Debian o Ubuntu, PyUSB è nel pacchetto `python3-usb`. Il `.deb` aggiunge una regola udev per l'accesso alla sola periferica Switch in modalità RCM; nel `.tar.gz` trovi `70-pistachio-drop.rules` da installare manualmente se serve. Metti la Switch in modalità RCM prima di premere **Avvia Switch**.

## Copertine

Vengono dall'archivio [libretro-thumbnails](https://github.com/libretro-thumbnails) su GitHub. L'app scarica l'elenco di ogni console, cerca il nome sul computer e poi scarica solo l'immagine trovata. I nomi dei tuoi file non vengono inviati, ma GitHub vede quali copertine scarichi. Le copertine appartengono ai rispettivi titolari e non sono incluse nell'app.

## Installazione

Dalla pagina [Releases](https://github.com/Lwb89dev/pistachioOS/releases):

- **Ubuntu 24.04, Mint 22, Debian 13 o successivi:** scarica il file `.deb`, aprilo con un doppio clic e premi Installa.
- **Altre distribuzioni:** scarica il `.tar.gz`, estrailo in una cartella che non sposterai ed esegui `install.sh`.

Sulla Switch serve pistachioOS con `pistachio-receive`, installato da `build/scripts/install-session.sh`.

## Requisiti

GTK 4, libadwaita 1.5 o successiva, PyGObject, Python 3.11 o successivo, OpenSSH, Avahi. `install.sh` aggiunge l'app al menu, `install.sh remove` la toglie.

## Sicurezza

L'app crea una propria chiave SSH, che sulla console può eseguire soltanto `pistachio-receive`: elencare i giochi, aggiungerne o sostituirne uno, aggiungere copertine e rileggere l'elenco. Non apre una shell e non può leggere altri file.

## Test

```
python3 tests/test_console.py
python3 tests/test_covers.py
python3 tests/test_window.py   # serve sway; non apre finestre sul desktop
```
