import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import console  # noqa: E402

RECEIVER = os.path.join(HERE, "../../../configs/session/pistachio-receive")


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pc, self.data = temp.name + "/pc", temp.name + "/data"
        os.makedirs(self.pc)
        os.makedirs(self.data)
        os.environ.update(PISTACHIO_DATA=self.data, PISTACHIO_FLAG=temp.name + "/flag")
        self.console = console.Console(folder=temp.name + "/state", command=[RECEIVER])

    def file(self, name, content=b"game"):
        path = os.path.join(self.pc, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        return path

    def on_console(self):
        return sorted(os.path.relpath(os.path.join(d, n), self.data) for d, _, names in os.walk(self.data) for n in names)

    def raw(self, request, body=b""):
        line = request if isinstance(request, bytes) else json.dumps(request).encode()
        out = subprocess.run([RECEIVER], input=line + b"\n" + body, capture_output=True, timeout=10)
        self.assertEqual(out.stderr, b"")
        return json.loads(out.stdout.splitlines()[-1])


class Recognise(Case):
    def test_extensions(self):
        for name, system in {"a.gba": "gba", "B.SFC": "snes", "c.nes": "nes", "d.gbc": "gbc", "e.md": "megadrive"}.items():
            self.assertEqual(console.recognise(self.file(name))[1], system)

    def test_not_a_game(self):
        for name in ("photo.jpg", "noextension", "broken.zip"):
            self.assertEqual(console.recognise(self.file(name)), ([], None))

    def test_bin(self):
        self.assertEqual(console.recognise(self.file("m.bin", bytes(0x100) + b"SEGA MEGA DRIVE"))[1], "megadrive")
        self.assertEqual(console.recognise(self.file("x.bin", bytes(600))), (console.SHARED_BIN, None))
        self.assertEqual(console.recognise(self.file("tiny.bin", b"x"))[1], None)

    def test_zip(self):
        for names, system in ((["a.gba", "read.txt"], "gba"), (["a.gba", "b.nes"], None), (["read.txt"], None)):
            path = self.file("z.zip")
            with zipfile.ZipFile(path, "w") as z:
                for n in names:
                    z.writestr(n, "x")
            self.assertEqual(console.recognise(path)[1], system)

    def test_folders(self):
        self.file("set/a.gba"), self.file("set/deep/b.nes"), self.file("set/.hidden")
        self.assertEqual([os.path.basename(p) for p in console.collect([self.pc])], ["a.gba", "b.nes"])

    def test_discovery(self):
        text = ('+;wlan0;IPv4;x;_pistachio._tcp;local\n'
                '=;wlan0;IPv4;pistachioOS\\032on\\032s;_pistachio._tcp;local;s.local;10.0.0.7;22;"user=player"\n'
                '=;wlan0;IPv6;x;_pistachio._tcp;local;s.local;fe80::1;22;"user=player"\nnonsense\n')
        self.assertEqual(console.parse_discovery(text), [("10.0.0.7", "player")])


    def test_discovery_skips_addresses_that_do_not_answer(self):
        line = "=;w;IPv4;x;_pistachio._tcp;local;s.local;%s;22;\"user=player\"\\n"
        self.file("bin/avahi-browse", ("#!/bin/sh\nprintf '" + line % "10.0.0.1" + line % "10.0.0.2" + "'\n").encode())
        os.chmod(self.pc + "/bin/avahi-browse", 0o755)
        with mock.patch.dict(os.environ, PATH=self.pc + "/bin:" + os.environ["PATH"]), \
                mock.patch.object(console, "answers", lambda address: address == "10.0.0.2"):
            self.assertEqual(console.discover(), [("10.0.0.2", "player")])


class Copy(Case):
    def test_copy_keeps_name_and_content(self):
        content = os.urandom(3_000_001)
        path, seen = self.file("Gioco è bello (Europe) [!] 'x' $(id).gba", content), []
        self.console.put(path, "gba", progress=seen.append)
        with open(os.path.join(self.data, "roms/gba", os.path.basename(path)), "rb") as f:
            self.assertEqual(f.read(), content)
        self.assertEqual(seen[-1], 1.0)
        self.assertEqual(len(self.on_console()), 1)
        self.assertTrue(os.path.exists(path))
        self.assertEqual(self.console.status()["games"], {"gba": [os.path.basename(path)]})

    def test_never_overwrites_unless_asked(self):
        self.console.put(self.file("a.gba", b"old"), "gba")
        path = self.file("a.gba", b"new" * 500_000)
        with self.assertRaisesRegex(console.ConsoleError, "exists"):
            self.console.put(path, "gba")
        with open(self.data + "/roms/gba/a.gba", "rb") as f:
            self.assertEqual(f.read(), b"old")
        self.console.put(path, "gba", replace=True)
        self.assertEqual(os.path.getsize(self.data + "/roms/gba/a.gba"), 1_500_000)

    def test_damaged_or_cut_short_leaves_nothing(self):
        good = {"op": "put", "system": "gba", "name": "a.gba", "size": 4, "sha256": hashlib.sha256(b"game").hexdigest()}
        self.assertEqual(self.raw(good, b"gaXe")["error"], "damaged")
        self.assertEqual(self.raw(good, b"ga")["error"], "interrupted")
        self.assertEqual(self.on_console(), [])

    def test_receiver_refuses(self):
        good = {"op": "put", "system": "gba", "name": "a.gba", "size": 4, "sha256": "0"}
        for change, error in (({"name": "../a.gba"}, "bad-name"), ({"name": "/etc/a.gba"}, "bad-name"),
                              ({"name": ".a.gba"}, "bad-name"), ({"name": "a\n.gba"}, "bad-name"), ({"name": "a.sh"}, "bad-name"),
                              ({"name": 5}, "bad-name"), ({"system": "../x"}, "unknown-system"), ({"system": ["gba"]}, "bad-request"),
                              ({"size": -1}, "bad-request"), ({"size": True}, "bad-request"), ({"size": 1 << 60}, "no-space"),
                              ({"op": "shell"}, "bad-request")):
            self.assertEqual(self.raw({**good, **change})["error"], error, change)
        for line in (b"", b"[]", b"\xff\xfe", b"not json"):
            self.assertEqual(self.raw(line)["error"], "bad-request")
        self.assertEqual(self.on_console(), [])

    def test_cover(self):
        picture = b"\x89PNG\r\n\x1a\n" + os.urandom(300_000)
        with self.assertRaisesRegex(console.ConsoleError, "no-game"):
            self.console.put_cover("gba", "a.b (Europe).gba", picture)
        self.console.put(self.file("a.b (Europe).gba"), "gba")
        with self.assertRaisesRegex(console.ConsoleError, "damaged"):
            self.console.put_cover("gba", "a.b (Europe).gba", b"<html>")
        self.console.put_cover("gba", "a.b (Europe).gba", picture)
        with self.assertRaisesRegex(console.ConsoleError, "exists"):
            self.console.put_cover("gba", "a.b (Europe).gba", picture)
        self.assertEqual(self.on_console(), ["config/es-de/downloaded_media/gba/covers/a.b (Europe).png", "roms/gba/a.b (Europe).gba"])
        self.assertEqual(self.console.status()["covers"], {"gba": ["a.b (Europe)"]})
        with self.assertRaisesRegex(console.ConsoleError, "bad-name"):
            self.console.put_cover("gba", "../a.gba", picture)

    def test_offline(self):
        self.console.command = ["false"]
        with self.assertRaisesRegex(console.ConsoleError, "offline"):
            self.console.status()


class Refresh(Case):
    def process(self, name):
        path = self.file(name, b"#!/bin/sh\nwhile :; do sleep .1; done\n")
        os.chmod(path, 0o755)
        process = subprocess.Popen([path])
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        time.sleep(.1)
        return process

    def test_refresh(self):
        flag = os.environ["PISTACHIO_FLAG"]
        self.assertEqual(self.console.refresh(), "not-running")
        self.assertFalse(os.path.exists(flag))
        frontend, game = self.process("es-de"), self.process("retroarch")
        self.assertEqual(self.console.refresh(), "after-game")
        self.assertIsNone(frontend.poll())
        self.assertTrue(os.path.exists(flag))
        game.kill()
        game.wait()
        self.assertEqual(self.console.refresh(), "reloaded")
        frontend.wait(3)

    def test_session_starts_the_list_again(self):
        """Only the loop of the session script: the rest of it belongs on the console."""
        with open(os.path.join(HERE, "../../../configs/session/pistachio-session")) as f:
            loop = re.search(r"^keep_running\(\) \{.*?^\}", f.read(), re.S | re.M)[0]
        count = self.pc + "/count"
        script = loop + '\nREFRESH_FLAG=%s/flag\nrun() { echo x >> %s; [ "$(wc -l < %s)" -ge 7 ] || touch "$REFRESH_FLAG"; }\nkeep_running run\nexit 9' % (self.pc, count, count)
        self.assertEqual(subprocess.run(["sh", "-c", script], timeout=10).returncode, 0)
        with open(count) as f:
            self.assertEqual(len(f.readlines()), 7)


class Pairing(Case):
    """A stand-in for ssh asks for the password the way ssh does, then runs the command with a private home."""

    def setUp(self):
        super().setUp()
        self.home, path = self.data + "/home", os.environ["PATH"]
        os.makedirs(self.home + "/.ssh")
        with open(self.home + "/.ssh/authorized_keys", "w") as f:
            f.write("ssh-ed25519 AAAA other-key")  # no newline at the end, as some editors leave it
        ssh = self.file("bin/ssh", ('#!/bin/sh\n[ "$("$SSH_ASKPASS")" = "good pass\\word" ] || { echo "x: Permission denied (password)." >&2; exit 255; }\n'
                                    'for last; do :; done\nHOME="%s" exec sh -c "$last"\n' % self.home).encode())
        os.chmod(ssh, 0o755)
        os.environ["PATH"] = os.path.dirname(ssh) + ":" + path
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        self.receiver, console.RECEIVER = console.RECEIVER, os.path.abspath(RECEIVER)
        self.addCleanup(setattr, console, "RECEIVER", self.receiver)
        self.console.command = None

    def test_pairing_adds_one_limited_key(self):
        self.assertFalse(self.console.paired)
        with self.assertRaisesRegex(console.ConsoleError, "denied"):
            self.console.pair("10.0.0.7", "player", "wrong")
        for _ in range(2):
            self.console.pair("10.0.0.7", "player", "good pass\\word")
        with open(self.home + "/.ssh/authorized_keys") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "ssh-ed25519 AAAA other-key")
        self.assertRegex(lines[1], r'^restrict,command="/.*/pistachio-receive" ssh-ed25519 \S+ pistachio-drop$')
        again = console.Console(folder=self.console.folder)
        self.assertEqual((again.address, again.user, again.paired), ("10.0.0.7", "player", True))
        for name in os.listdir(self.console.folder):
            with open(os.path.join(self.console.folder, name)) as f:
                self.assertNotIn("good pass", f.read())
        self.assertEqual(os.stat(self.console.folder + "/key").st_mode & 0o77, 0)

    def test_old_console_and_bad_address(self):
        console.RECEIVER = "/nonexistent"
        with self.assertRaisesRegex(console.ConsoleError, "outdated"):
            self.console.pair("10.0.0.7", "player", "good pass\\word")
        with self.assertRaises(console.ConsoleError):
            self.console.pair("-oProxyCommand=x", "player", "good pass\\word")


class Agreement(unittest.TestCase):
    def test_same_systems_on_both_sides(self):
        with open(RECEIVER) as f:
            theirs = eval(re.search(r"^SYSTEMS = (\{.*?^\})", f.read(), re.S | re.M)[1])
        ours = {s: e + (["bin"] if s in console.SHARED_BIN else []) for s, (_, e) in console.SYSTEMS.items()}
        self.assertEqual(ours, theirs)


unittest.main()
