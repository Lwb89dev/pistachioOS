"""Everything Pistachio Drop does apart from the window: recognise games, find the console, pair, copy."""
import hashlib
import json
import os
import socket
import subprocess
import tempfile
import zipfile

# Folder on the console: (name shown, extensions that belong to it alone)
SYSTEMS = {
    "nes": ("NES", ["nes", "unf", "unif"]),
    "snes": ("Super Nintendo", ["sfc", "smc", "fig", "swc"]),
    "gb": ("Game Boy", ["gb"]),
    "gbc": ("Game Boy Color", ["gbc"]),
    "gba": ("Game Boy Advance", ["gba", "agb"]),
    "megadrive": ("Mega Drive", ["md", "gen", "smd", "68k"]),
    "mastersystem": ("Master System", ["sms"]),
    "gamegear": ("Game Gear", ["gg"]),
}
SHARED_BIN = ["snes", "gba", "megadrive", "mastersystem", "gamegear"]
BY_EXTENSION = {ext: system for system, (_, extensions) in SYSTEMS.items() for ext in extensions}
EXTENSIONS = {*BY_EXTENSION, "bin", "zip", "7z"}
RECEIVER = "/usr/local/bin/pistachio-receive"


class ConsoleError(Exception):
    """str() is a short code such as "exists" or "offline"."""


def extension(name):
    return name.rpartition(".")[2].lower() if "." in name else ""


def _identify_bin(head):
    if head[0x100:0x104] == b"SEGA":
        return "megadrive"
    if len(head) > 0xB2 and head[0xB2] == 0x96 and head[3] == 0xEA:
        return "gba"
    return None


def recognise(path):
    """Return (possible systems, best guess). No possible systems means this is not a game we know."""
    ext = extension(os.path.basename(path))
    if ext in BY_EXTENSION:
        return [BY_EXTENSION[ext]], BY_EXTENSION[ext]
    if ext == "bin":
        with open(path, "rb") as f:
            return SHARED_BIN, _identify_bin(f.read(0x200))
    if ext == "zip":
        try:
            with zipfile.ZipFile(path) as archive:
                found = {BY_EXTENSION.get(extension(n)) for n in archive.namelist()} - {None}
        except (zipfile.BadZipFile, OSError):
            return [], None
        return list(SYSTEMS), found.pop() if len(found) == 1 else None
    if ext == "7z":
        return list(SYSTEMS), None
    return [], None


def collect(paths):
    """Expand folders. Hidden files are skipped."""
    for path in paths:
        if os.path.isdir(path):
            for folder, folders, names in os.walk(path):
                folders[:] = sorted(f for f in folders if not f.startswith("."))
                yield from (os.path.join(folder, n) for n in sorted(names) if not n.startswith("."))
        elif os.path.isfile(path):
            yield path


def discover():
    """Consoles on the local network, as a list of (address, user)."""
    try:
        out = subprocess.run(["avahi-browse", "-rpt", "_pistachio._tcp"], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [(address, user) for address, user in parse_discovery(out.stdout) if answers(address)]


def answers(address):
    """The console also announces the address of its USB port, which is no use over Wi-Fi."""
    try:
        with socket.create_connection((address, 22), timeout=2) as connection:
            return connection.recv(4) == b"SSH-"
    except OSError:
        return False


def parse_discovery(text):
    found = []
    for line in text.splitlines():
        part = line.split(";", 9)
        if len(part) == 10 and part[0] == "=" and part[2] == "IPv4":
            user = next((t[5:] for t in part[9].replace('"', "").split() if t.startswith("user=")), "")
            if (part[7], user) not in found:
                found.append((part[7], user))
    return found


class Console:
    def __init__(self, folder=None, command=None):
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        self.folder = folder or os.path.join(base, "pistachio-drop")
        self.command = command  # tests talk to the receiver directly
        self.address, self.user = "", ""
        try:
            with open(os.path.join(self.folder, "console.json")) as f:
                saved = json.load(f)
            self.address, self.user = str(saved["address"]), str(saved["user"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    @property
    def paired(self):
        return bool(self.command or (self.address and os.path.exists(self._key)))

    @property
    def _key(self):
        return os.path.join(self.folder, "key")

    def _ssh(self, *options):
        # -F none: this app must not depend on, or change, the user's own SSH setup.
        return ["ssh", "-F", "none", "-T", "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=5",
                "-o", "ServerAliveCountMax=3", "-o", "StrictHostKeyChecking=accept-new",
                "-o", "HostKeyAlias=pistachio-console",
                "-o", 'UserKnownHostsFile="%s"' % os.path.join(self.folder, "known_hosts"), *options,
                "-l", self.user, "--", self.address]

    def _save(self):
        with open(os.path.join(self.folder, "console.json"), "w") as f:
            json.dump({"address": self.address, "user": self.user}, f)

    def find_again(self):
        """The router may have given the console a new address."""
        for address, user in discover():
            if user == self.user and address != self.address:
                self.address = address
                self._save()
                return True
        return False

    def pair(self, address, user, password):
        """Use the console password once, to install a key that can only add games."""
        if not user or user.startswith("-") or not address or address.startswith("-"):
            raise ConsoleError("offline")
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        self.address, self.user = address, user
        if not os.path.exists(self._key):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "pistachio-drop", "-f", self._key],
                           check=True, stdin=subprocess.DEVNULL, capture_output=True)
        with open(self._key + ".pub") as f:
            line = 'restrict,command="%s" %s\n' % (RECEIVER, f.read().strip())
        install = ('test -x %s || exit 3; umask 077; mkdir -p ~/.ssh; f=~/.ssh/authorized_keys; touch "$f"; '
                   'IFS= read -r line; grep -qxF "$line" "$f" && exit 0; '
                   '[ -z "$(tail -c1 "$f")" ] || echo >> "$f"; printf "%%s\\n" "$line" >> "$f"' % RECEIVER)
        with tempfile.TemporaryDirectory() as temp:
            ask = os.path.join(temp, "ask")
            with open(ask, "w") as f:
                f.write('#!/bin/sh\nprintf "%s\\n" "$PISTACHIO_PASSWORD"\n')
            os.chmod(ask, 0o700)
            env = {**os.environ, "LC_ALL": "C", "SSH_ASKPASS": ask, "SSH_ASKPASS_REQUIRE": "force",
                   "PISTACHIO_PASSWORD": password}
            try:
                done = subprocess.run(
                    self._ssh("-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1",
                              "-o", "PreferredAuthentications=password,keyboard-interactive") + [install],
                    input=line, env=env, capture_output=True, text=True, timeout=30)
            except subprocess.TimeoutExpired:
                raise ConsoleError("offline")
        if done.returncode == 3:
            raise ConsoleError("outdated")
        if done.returncode:
            raise ConsoleError(self._reason(done.stderr))
        self._save()

    @staticmethod
    def _reason(stderr):
        if "Permission denied" in stderr:
            return "denied"
        if "HOST IDENTIFICATION HAS CHANGED" in stderr or "Host key verification failed" in stderr:
            return "changed"
        return "offline"

    def _open(self):
        command = self.command or self._ssh("-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-i", self._key)
        return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env={**os.environ, "LC_ALL": "C"})

    def _read(self, process):
        line = process.stdout.readline()
        if not line:
            raise ConsoleError(self._reason(process.stderr.read().decode(errors="replace")))
        reply = json.loads(line)
        if not reply.get("ok"):
            raise ConsoleError(reply.get("error", "disk"))
        return reply

    def _request(self, request, body=None):
        with self._open() as process:
            try:
                process.stdin.write(json.dumps(request).encode() + b"\n")
                process.stdin.flush()
                reply = self._read(process)
                if body and reply.get("ready"):
                    body(process.stdin)
                    process.stdin.flush()
                    reply = self._read(process)
                return reply
            except BrokenPipeError:
                self._read(process)  # raises with the reason, if the console gave one
                raise ConsoleError("offline")
            except ValueError:
                raise ConsoleError("offline")
            finally:
                try:
                    process.stdin.close()
                except BrokenPipeError:
                    pass

    def status(self):
        return self._request({"op": "status"})

    def refresh(self):
        return self._request({"op": "refresh"})["result"]

    def put_cover(self, system, game, picture):
        self._request({"op": "cover", "system": system, "name": game, "size": len(picture),
                       "sha256": hashlib.sha256(picture).hexdigest()}, lambda pipe: pipe.write(picture))

    def put(self, path, system, replace=False, progress=lambda fraction: None):
        """Copy one game. The original is only read."""
        with open(path, "rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
            size = source.tell()
            source.seek(0)

            def send(pipe):
                sent = 0
                while block := source.read(1 << 18):
                    pipe.write(block)
                    sent += len(block)
                    progress(min(1.0, sent / size))

            self._request({"op": "put", "system": system, "name": os.path.basename(path), "size": size,
                           "sha256": digest, "replace": replace}, send)
