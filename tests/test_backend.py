import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / "apps/micorid-store/backend.py"
spec = importlib.util.spec_from_file_location("backend", path)
backend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)


class FlatpakTests(unittest.TestCase):
    def test_rows_preserve_source_and_state(self):
        with patch.object(backend, "command", return_value="org.example.App\tExample\tDescription\n"):
            rows = backend.flat_rows(["list"], {"org.example.App"}, {"org.example.App"})
        self.assertEqual(rows[0]["source"], "Flatpak")
        self.assertTrue(rows[0]["installed"])
        self.assertTrue(rows[0]["update"])

    def test_empty_search_does_not_query_remote(self):
        with patch.object(backend, "command", return_value="") as command:
            self.assertEqual(backend.flat_data("search", ""), [])
        self.assertEqual(command.call_count, 1)

    def test_updates_use_user_installation(self):
        calls = []
        def run(*args):
            calls.append(args)
            if "--updates" in args:
                return "org.example.App\tExample\tAn app\n"
            return "org.example.App\n"
        with patch.object(backend, "command", side_effect=run):
            rows = backend.flat_data("updates", "")
        self.assertTrue(rows[0]["update"])
        self.assertTrue(all("--user" in args for args in calls))


if __name__ == "__main__":
    unittest.main()
