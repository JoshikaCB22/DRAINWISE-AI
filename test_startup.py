import unittest
from unittest.mock import patch
import dashboard


class NativeStartup(unittest.TestCase):
    @patch("dashboard.subprocess.run")
    @patch("dashboard.shutil.which", return_value="npm")
    @patch("dashboard.prepare_data")
    def test_missing_features_built_after_layers(self, data, which, run):
        with patch("dashboard.Path.exists", return_value=False):
            dashboard.prepare()
        data.assert_called_once()
        commands = [c.args[0][1:] for c in run.call_args_list]
        self.assertEqual(commands[-2:], [["history.py"], ["features.py","--events","events.csv"]])

    @patch("dashboard.subprocess.run")
    @patch("dashboard.shutil.which", return_value="npm")
    @patch("dashboard.prepare_data")
    def test_preserve_existing_features(self, data, which, run):
        with patch("dashboard.Path.exists", return_value=True), patch("dashboard.Path.glob", return_value=[]):
            dashboard.prepare()
        run.assert_called_once_with(["npm","run","build"],check=True)
