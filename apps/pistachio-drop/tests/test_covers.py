import json
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import covers  # noqa: E402

LIST = ["Hero Quest (Europe) (En,Fr)", "Hero Quest (USA)", "Hero Quest (Japan) (Demo)", "Hero Quest II - The Return (USA)", "Star Pilot Advance (USA)",
        "Star Pilot - Zero (Japan) (Proto)", "Legend of Bread, The - Crumbs _ Butter (Europe)", "Pok\u00e9 Caf\u00e9 (Japan)", "Race 2 (USA)",
        "Test Track (USA)", "Moon Base Alpha (USA)", "Moon Base Beta (USA)", "1942 (Japan, USA)"]


class Match(unittest.TestCase):
    def test_names(self):
        for name, wanted in {
            "Hero Quest (USA)": "Hero Quest (USA)", "hero_quest": "Hero Quest (Europe) (En,Fr)", "HeroQuest [!]": "Hero Quest (Europe) (En,Fr)",
            "Hero Quest 2": "Hero Quest II - The Return (USA)", "star_pilot": "Star Pilot Advance (USA)",
            "The Legend of Bread - Crumbs & Butter": "Legend of Bread, The - Crumbs _ Butter (Europe)", "Poke Cafe": "Pok\u00e9 Caf\u00e9 (Japan)",
            "0042 - Hero Quest (USA)": "Hero Quest (USA)", "Legend of Bred, The - Crumbs and Butter": "Legend of Bread, The - Crumbs _ Butter (Europe)",
            "1942": "1942 (Japan, USA)", "Test Track": "Test Track (USA)", "Test Tra": None,
            "Hero Quest 3": None, "Race": None, "Race 3": None, "Moon Base": None, "Something Else": None, "(USA)": None, "": None, "!!!": None,
        }.items():
            self.assertEqual(covers.match(name, LIST), wanted, name)


class Download(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder, self.asked, self.online = temp.name + "/state", [], True
        self.pictures = {"Hero%20Quest%20%28USA%29.png": covers.PNG + b"usa", "Race%202%20%28USA%29.png": b"Hero Quest (USA).png",
                         "1942%20%28Japan%2C%20USA%29.png": b"<html>"}

    def fetch(self, url, _limit):
        self.asked.append(url)
        if not self.online:
            raise covers.CoversOffline("x")
        if url.startswith("https://api.github.com/"):
            return json.dumps({"tree": [{"path": n + ".png"} for n in LIST] + [{"path": "README.md"}]}).encode()
        return self.pictures[url.rpartition("/")[2]]

    def find(self, name):
        return covers.Covers(self.folder, self.fetch).find("gba", name)

    def test_picture_and_saved_list(self):
        self.assertEqual(self.find("Hero Quest (USA)"), covers.PNG + b"usa")
        self.assertEqual(len(self.asked), 2)
        self.assertIsNone(self.find("My Secret Homebrew"))
        self.assertEqual(len(self.asked), 2, "an unknown name must cause no request")
        self.assertEqual(self.find("Race 2"), covers.PNG + b"usa")  # a link inside the archive
        self.assertIsNone(self.find("1942"))  # not a picture

    def test_offline(self):
        self.online = False
        with self.assertRaises(covers.CoversOffline):
            self.find("Hero Quest")
        self.online = True
        self.find("Hero Quest (USA)")
        old = time.time() - 2 * covers.MONTH
        os.utime(self.folder + "/covers-gba.json", (old, old))
        self.online = False
        self.assertIsNone(self.find("Unknown Thing"), "an old list still works")


unittest.main()
