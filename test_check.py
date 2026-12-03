import unittest
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check import main, raster_references, version_status


class VersionTests(unittest.TestCase):
    def test_fixed_release_boundaries(self):
        cases = {
            "5.2": 1,
            "5.2.19": 1,
            "5.2.20": 0,
            "6.0.9": 1,
            "6.0.11": 0,
            "6.0.12": 0,
            "6.1.3": 1,
            "6.1.4": 0,
        }
        for version, status in cases.items():
            with self.subTest(version=version):
                self.assertEqual(version_status(version)[0], status)

    def test_unclassified_versions(self):
        for version in ("4.2.30", "6.2.0", "6.1.4rc1", "5.2.19+vendor", ">=5.2.20", ""):
            with self.subTest(version=version):
                self.assertEqual(version_status(version)[0], 2)

    @patch("check.print", create=True)
    def test_installed_version_and_override(self, _print):
        with patch("check.metadata.version", return_value="6.1.3") as read_version:
            self.assertEqual(main([]), 1)
            self.assertEqual(main(["--django-version", "6.1.4"]), 0)
            read_version.assert_called_once_with("Django")

    @patch("check.print", create=True)
    def test_missing_django(self, _print):
        with patch("check.metadata.version", side_effect=metadata.PackageNotFoundError("Django")):
            self.assertEqual(main([]), 2)


class RasterReferenceTests(unittest.TestCase):
    def test_source_review_reports_references_and_incomplete_files(self):
        with TemporaryDirectory() as temp_dir:
            project = Path(temp_dir)
            (project / "models.py").write_text(
                "from django.contrib.gis.db.models import RasterField as Raster\n"
                "field = models.RasterField()\n"
                "# RasterField in a comment\n"
                "text = 'RasterField in a string'\n",
                encoding="utf-8",
            )
            (project / "incomplete.py").write_text("class", encoding="utf-8")
            (project / ".venv").mkdir()
            (project / ".venv" / "models.py").write_text("RasterField()", encoding="utf-8")
            references, unreadable = raster_references(project)

        self.assertEqual(references, ["models.py:1", "models.py:2"])
        self.assertEqual(len(unreadable), 1)
        self.assertIn("incomplete.py", unreadable[0])
