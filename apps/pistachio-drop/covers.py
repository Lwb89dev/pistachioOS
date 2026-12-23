"""Find box art by file name and console, in the libretro-thumbnails archive on GitHub.

The list of covers of a console is downloaded and searched on this computer, so names of files are never
sent anywhere. GitHub sees only which picture is then downloaded.
"""
import difflib
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

LIST = "https://api.github.com/repos/libretro-thumbnails/%s/git/trees/master:Named_Boxarts"
PICTURE = "https://raw.githubusercontent.com/libretro-thumbnails/%s/master/Named_Boxarts/%s"
ARCHIVES = {
    "nes": "Nintendo_-_Nintendo_Entertainment_System",
    "snes": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "gb": "Nintendo_-_Game_Boy",
    "gbc": "Nintendo_-_Game_Boy_Color",
    "gba": "Nintendo_-_Game_Boy_Advance",
    "megadrive": "Sega_-_Mega_Drive_-_Genesis",
    "mastersystem": "Sega_-_Master_System_-_Mark_III",
    "gamegear": "Sega_-_Game_Gear",
}
MONTH = 30 * 24 * 3600
PNG = b"\x89PNG\r\n\x1a\n"
NOT_RETAIL = re.compile(r"\b(proto|demo|beta|sample|kiosk|promo|pirate|hack|aftermarket|unl|program|test)", re.I)
REGIONS = ["europe", "world", "italy", "usa", "japan"]
ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}


class CoversOffline(Exception):
    pass


def fetch(url, limit):
    try:
        with urllib.request.urlopen(url, timeout=20) as reply:
            data = reply.read(limit + 1)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return b""  # one missing picture must not stop the others
        raise CoversOffline(str(error))
    except (OSError, ValueError) as error:
        raise CoversOffline(str(error))
    if len(data) > limit:
        raise CoversOffline("too large")
    return data


def words(name):
    """The title as plain words: no tags, accents, punctuation or articles, and II written as 2."""
    title = re.split(r"\s*[(\[]", name.replace("_", " "), maxsplit=1)[0]
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    found = re.findall(r"[a-z0-9]+", re.sub(r"['`.]", "", title))
    return tuple(ROMAN.get(w, w) for w in found if w not in ("the", "and"))


def tags(name):
    inside = " ".join(re.findall(r"[(\[]([^)\]]*)", name)).lower()
    return set(re.findall(r"[a-z0-9]+", inside))


def unreleased(cover):
    return bool(NOT_RETAIL.search(" ".join(tags(cover))))


def match(name, covers):
    """The cover for a game name (without extension), or None: no picture is better than a wrong one."""
    titles = {}
    for cover in covers:
        titles.setdefault(words(cover), []).append(cover)
    titles.pop((), None)
    found = None
    # Some dumps start with a catalogue number: "0123 - Name".
    for wanted in dict.fromkeys((words(name), words(re.sub(r"^\d{3,4}\s*[-_.]\s*", "", name)))):
        found = found or _title(wanted, titles)
    if not found:
        return None
    mine = tags(name)

    def fit(cover):
        theirs = tags(cover)
        region = next((i for i, r in enumerate(REGIONS) if r in theirs), len(REGIONS))
        return -len(mine & theirs), unreleased(cover), region, len(theirs), cover
    return min(titles[found], key=fit)


def _title(wanted, titles):
    key = "".join(wanted)
    if len(key) < 2:
        return None
    joined = {}
    for title in titles:
        joined.setdefault("".join(title), title)
    if key in joined:
        return joined[key]
    if len(key) < 5:
        return None
    # A shortened name is fine when only one released game starts that way, and it is not a numbered sequel.
    longer = [t for t, names in titles.items() if t[:len(wanted)] == wanted
              and not all(unreleased(n) for n in names)]
    if longer:
        return longer[0] if len(longer) == 1 and not longer[0][len(wanted)].isdigit() else None
    # Small spelling differences, never in the numbers.
    digits = re.findall(r"\d+", key)
    same = [k for k in joined if re.findall(r"\d+", k) == digits]
    close = difflib.get_close_matches(key, same, n=2, cutoff=.92)
    return joined[close[0]] if len(close) == 1 else None


class Covers:
    def __init__(self, folder, fetch=fetch):
        self.folder, self.fetch, self.lists = folder, fetch, {}

    def names(self, system):
        if system in self.lists:
            return self.lists[system]
        path, saved = os.path.join(self.folder, "covers-%s.json" % system), None
        try:
            with open(path) as f:
                saved = json.load(f)
            fresh = time.time() - os.path.getmtime(path) < MONTH
        except (OSError, ValueError):
            fresh = False
        if not (saved and fresh):
            try:
                tree = json.loads(self.fetch(LIST % ARCHIVES[system], 32 << 20))["tree"]
                saved = [e["path"][:-4] for e in tree if e["path"].endswith(".png")]
                os.makedirs(self.folder, mode=0o700, exist_ok=True)
                with open(path + ".new", "w") as f:
                    json.dump(saved, f)
                os.replace(path + ".new", path)
            except (CoversOffline, ValueError, KeyError, TypeError):
                if not saved:  # an old list still beats none
                    raise CoversOffline("no list")
        self.lists[system] = saved
        return saved

    def find(self, system, name):
        """PNG data, or None when there is no cover we are sure about."""
        cover = match(name, self.names(system))
        if not cover:
            return None
        data = self._picture(system, cover + ".png")
        if len(data) < 300 and data.strip().endswith(b".png"):  # a link in the archive: the text names the real picture
            data = self._picture(system, os.path.basename(data.decode(errors="replace").strip()))
        return data if data.startswith(PNG) else None

    def _picture(self, system, file):
        return self.fetch(PICTURE % (ARCHIVES[system], urllib.parse.quote(file)), 10 << 20)
