"""Fetch and verify the official Hekate payload from CTCaer's GitHub releases."""
import hashlib
import json
import os
import re
import tempfile
import urllib.error
import urllib.request


API_URL = "https://api.github.com/repos/CTCaer/hekate/releases/latest"
USER_AGENT = "PistachioDrop"
MAX_API_BYTES = 2 * 1024 * 1024
MAX_PAYLOAD_BYTES = 4 * 1024 * 1024
PAYLOAD_NAME = re.compile(r"^hekate_ctcaer_(\d+(?:\.\d+)+)\.bin$")
TAG_NAME = re.compile(r"^v?\d+(?:\.\d+)+$")
SHA256 = re.compile(r"^sha256:([0-9a-f]{64})$")


class HekateUpdateError(Exception):
    """An actionable problem checking or downloading an official release."""


def _request(url, accept):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        return urllib.request.urlopen(request, timeout=20)
    except urllib.error.HTTPError as error:
        if error.code == 403:
            raise HekateUpdateError("GitHub ha limitato temporaneamente le richieste. Riprova più tardi.")
        raise HekateUpdateError("GitHub non è raggiungibile (HTTP %d)." % error.code)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise HekateUpdateError("Non riesco a raggiungere GitHub: %s" % getattr(error, "reason", error))


def _latest_asset():
    with _request(API_URL, "application/vnd.github+json") as response:
        raw = response.read(MAX_API_BYTES + 1)
    if len(raw) > MAX_API_BYTES:
        raise HekateUpdateError("La risposta di GitHub è troppo grande.")
    try:
        release = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HekateUpdateError("GitHub ha restituito dati non validi.")
    if not isinstance(release, dict):
        raise HekateUpdateError("GitHub ha restituito dati non validi.")

    tag = release.get("tag_name")
    if not isinstance(tag, str) or not TAG_NAME.fullmatch(tag):
        raise HekateUpdateError("La release Hekate non contiene una versione riconosciuta.")

    assets = release.get("assets")
    if not isinstance(assets, list):
        raise HekateUpdateError("La release Hekate non contiene gli allegati attesi.")
    candidates = [(asset, PAYLOAD_NAME.fullmatch(asset["name"])) for asset in assets
                  if isinstance(asset, dict) and isinstance(asset.get("name"), str)
                  and PAYLOAD_NAME.fullmatch(asset["name"])]
    if len(candidates) != 1:
        raise HekateUpdateError("Non trovo un payload Hekate Erista univoco nella release ufficiale.")

    asset, payload_version = candidates[0]
    url = asset.get("browser_download_url")
    expected_size = asset.get("size")
    digest = asset.get("digest")
    match = SHA256.fullmatch(digest) if isinstance(digest, str) else None
    if (tag.removeprefix("v") != payload_version.group(1)
            or not isinstance(url, str)
            or url != "https://github.com/CTCaer/hekate/releases/download/%s/%s" % (tag, asset["name"])
            or not isinstance(expected_size, int) or isinstance(expected_size, bool)
            or expected_size <= 0 or expected_size > MAX_PAYLOAD_BYTES
            or not match):
        raise HekateUpdateError("La release Hekate non fornisce un payload e un hash SHA-256 verificabili.")
    return tag, asset["name"], url, expected_size, match.group(1)


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as payload:
        while block := payload.read(64 * 1024):
            digest.update(block)
    return digest.hexdigest()


def _download(url, target, expected_size, expected_digest):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                   "Accept": "application/octet-stream"})
    temporary = None
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            fd, temporary = tempfile.mkstemp(prefix=".hekate-", suffix=".part", dir=os.path.dirname(target))
            digest = hashlib.sha256()
            total = 0
            with os.fdopen(fd, "wb") as output:
                while block := response.read(64 * 1024):
                    total += len(block)
                    if total > MAX_PAYLOAD_BYTES:
                        raise HekateUpdateError("Il payload scaricato supera la dimensione prevista.")
                    output.write(block)
                    digest.update(block)
                output.flush()
                os.fsync(output.fileno())
        if total != expected_size or digest.hexdigest() != expected_digest:
            raise HekateUpdateError("Il payload scaricato non corrisponde all'hash SHA-256 della release.")
        os.chmod(temporary, 0o600)
        os.replace(temporary, target)
        temporary = None
    except urllib.error.HTTPError as error:
        raise HekateUpdateError("GitHub non ha consegnato il payload (HTTP %d)." % error.code)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise HekateUpdateError("Non riesco a scaricare il payload Hekate: %s" % getattr(error, "reason", error))
    finally:
        if temporary:
            try:
                os.unlink(temporary)
            except OSError:
                pass


def ensure_latest(data_folder, current_file, notify, activate=True):
    """Cache the latest official Erista payload, optionally selecting it for launch."""
    tag, name, url, expected_size, expected_digest = _latest_asset()
    try:
        os.makedirs(data_folder, mode=0o700, exist_ok=True)
        root = os.path.realpath(data_folder)
        payloads = os.path.join(data_folder, "payloads")
        os.makedirs(payloads, mode=0o700, exist_ok=True)
        payloads = os.path.realpath(payloads)
        if os.path.commonpath((root, payloads)) != root:
            raise HekateUpdateError("La cartella dei payload esce dalla cartella dati di Pistachio Drop.")
        cache = os.path.join(payloads, "hekate")
        os.makedirs(cache, mode=0o700, exist_ok=True)
    except OSError as error:
        raise HekateUpdateError("Non riesco a creare la cartella dei payload: %s" % error.strerror)
    cache = os.path.realpath(cache)
    if os.path.commonpath((root, cache)) != root:
        raise HekateUpdateError("La cartella dei payload esce dalla cartella dati di Pistachio Drop.")
    target = os.path.join(cache, name)

    cached = False
    try:
        cached = (not os.path.islink(target) and os.path.isfile(target) and os.path.getsize(target) == expected_size
                  and _sha256(target) == expected_digest)
    except OSError:
        cached = False
    downloaded = not cached
    if downloaded:
        notify("downloading", "Scarico Hekate %s dalla release ufficiale…" % tag)
        _download(url, target, expected_size, expected_digest)

    if activate:
        selected = os.path.realpath(current_file) if current_file else ""
        if downloaded or selected != os.path.realpath(target):
            state = "updated"
            message = "Hekate %s pronto e selezionato per l'avvio." % tag
        else:
            state = "up-to-date"
            message = "Hekate %s è già selezionato e aggiornato." % tag
        notify(state, message, file_path=target, version=tag)
    else:
        state = "updated" if downloaded else "up-to-date"
        if downloaded:
            message = "Hekate %s scaricato. Il file scelto manualmente resta selezionato." % tag
        else:
            message = "Hekate %s è aggiornato. Il file scelto manualmente resta selezionato." % tag
        notify(state, message)
