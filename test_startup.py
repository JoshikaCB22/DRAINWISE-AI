import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import dashboard


class NativeStartup(unittest.TestCase):
    @patch("dashboard.subprocess.run")
    @patch("dashboard.shutil.which", return_value="npm")
    @patch("dashboard.prepare_data")
    def test_build_then_reuse(self, data, which, run):
        with TemporaryDirectory() as folder:
            old = Path.cwd()
            try:
                os.chdir(folder)
                Path("node_modules/esbuild").mkdir(parents=True)
                Path("data").mkdir()
                Path("events.csv").write_text("storm,start,end\n")

                def build(command, check):
                    if "features.py" in command:
                        sqlite3.connect("data/features.sqlite").close()

                run.side_effect = build
                dashboard.prepare()
                data.assert_called_once()
                commands = [c.args[0][1:] for c in run.call_args_list]
                self.assertEqual(commands[-2:], [["history.py"], ["features.py","--events","events.csv"]])
                run.reset_mock()
                dashboard.prepare()
                run.assert_called_once_with(["npm","run","build"],check=True)
            finally:
                os.chdir(old)

    def test_input_changes_including_preserved_timestamps(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            data = root/"data"
            data.mkdir()
            (root/"events.csv").write_text("storm,start,end\ntest,2021-01-01,2021-01-01\n")
            paths = [root/name for name in ("reports.csv","cover.bin","features.py")]
            paths += [data/name for name in ("Velachery.geojson","Velachery.terrain.geojson",
                      "Velachery.drainage.geojson","channel-source.json","review.json",
                      "rain_2021-01-01_2021-01-01.csv","event_archive.sqlite")]
            for path in paths:
                path.write_bytes(b"before")
            paths.append(root/"events.csv")
            db = sqlite3.connect(data/"features.sqlite")
            self.assertTrue(dashboard.needs_refresh(root))
            db.execute("CREATE TABLE build_info(fingerprint TEXT)")
            db.execute("INSERT INTO build_info VALUES (?)",(dashboard.fingerprint(root),))
            db.commit()
            db.close()
            for path in paths:
                with self.subTest(path=path.name):
                    original = path.read_bytes()
                    path.write_bytes(original.replace(b"before",b"edited").replace(b"test",b"next"))
                    os.utime(path,(1,1))
                    self.assertTrue(dashboard.needs_refresh(root))
                    path.write_bytes(original)
                    self.assertFalse(dashboard.needs_refresh(root))
            (data/"review.json").unlink()
            self.assertTrue(dashboard.needs_refresh(root))
