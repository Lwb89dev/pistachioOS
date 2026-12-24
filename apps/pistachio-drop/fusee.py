"""Run an installed fusee-launcher against a user-selected Switch payload."""
import os
import shutil
import subprocess
import sys


class FuseeError(Exception):
    """An actionable problem while preparing or running fusee-launcher."""


def locate_launcher(configured=None):
    """Return a configured or discoverable fusee-launcher path."""
    if configured:
        path = os.path.abspath(os.path.expanduser(configured))
        if not os.path.isfile(path):
            raise FuseeError("Il file fusee-launcher selezionato non esiste più.")
        if not path.lower().endswith(".py") and not os.access(path, os.X_OK):
            raise FuseeError("Il fusee-launcher selezionato non è eseguibile.")
        path = os.path.realpath(path)
        if path.lower().endswith(".py") and not os.path.isfile(os.path.join(os.path.dirname(path), "intermezzo.bin")):
            raise FuseeError("Manca intermezzo.bin accanto a fusee-launcher.py.")
        return path

    override = os.environ.get("PISTACHIO_FUSEE_LAUNCHER")
    if override:
        return locate_launcher(override)

    for name in ("fusee-launcher", "fusee-launcher.py"):
        path = shutil.which(name)
        if path:
            return locate_launcher(path)
    return None


def _command(path):
    if path.lower().endswith(".py"):
        relocator = os.path.join(os.path.dirname(path), "intermezzo.bin")
        if not os.path.isfile(relocator):
            raise FuseeError("Manca intermezzo.bin accanto a fusee-launcher.py.")
        return [sys.executable, path, "--relocator", relocator], os.path.dirname(path)
    if not os.access(path, os.X_OK):
        raise FuseeError("Il fusee-launcher selezionato non è eseguibile.")
    return [path], os.path.dirname(path)


def _failure_message(output):
    lower = output.lower()
    if "no module named 'usb'" in lower or 'no module named "usb"' in lower:
        return "Manca PyUSB. Installa il pacchetto python3-usb per il Python usato da Pistachio Drop."
    if "no backend available" in lower:
        return "PyUSB non trova libusb. Installa libusb per la tua distribuzione."
    if "no tegrarcm device found" in lower or "no device found" in lower:
        return "Switch non rilevata: mettila in modalità RCM e collegala via USB."
    if "permission denied" in lower and "/dev/bus/usb" in lower:
        return "Accesso USB negato. Concedi al tuo utente l'accesso al dispositivo Switch e riprova."
    if "xhci" in lower or "usb 3.0" in lower:
        return "Collega la Switch a una porta USB 3.0/XHCI e riprova."

    lines = [line.strip() for line in output.splitlines() if line.strip()]
    detail = "\n".join(lines[-3:])
    if detail:
        return "fusee-launcher non è riuscito a inviare il payload:\n" + detail[-600:]
    return "fusee-launcher non è riuscito a inviare il payload."


def launch_payload(payload_path, launcher_path=None):
    """Send the selected .bin to a Switch in RCM mode, without invoking a shell."""
    payload = os.path.abspath(os.path.expanduser(payload_path))
    if not os.path.isfile(payload) or not payload.lower().endswith(".bin"):
        raise FuseeError("Scegli un file .bin esistente.")
    if not os.access(payload, os.R_OK):
        raise FuseeError("Non riesco a leggere il file .bin selezionato.")
    if os.path.getsize(payload) == 0:
        raise FuseeError("Il file .bin selezionato è vuoto.")

    launcher = locate_launcher(launcher_path)
    if not launcher:
        raise FuseeError("Non trovo fusee-launcher. Seleziona fusee-launcher.py qui sotto.")
    command, working_directory = _command(launcher)

    try:
        result = subprocess.run(command + [payload], cwd=working_directory,
                                capture_output=True, text=True, errors="replace", timeout=60,
                                check=False)
    except subprocess.TimeoutExpired:
        raise FuseeError("fusee-launcher non ha terminato entro un minuto.")
    except OSError as error:
        raise FuseeError("Non riesco ad avviare fusee-launcher: %s" % error.strerror)

    if result.returncode:
        raise FuseeError(_failure_message("\n".join((result.stdout, result.stderr))))
    return "Payload inviato. La Switch si sta avviando."
