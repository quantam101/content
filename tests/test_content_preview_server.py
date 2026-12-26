import unittest
from pathlib import Path

from scripts.serve_content_site import ContentPrefixHandler


class ContentPreviewServerTests(unittest.TestCase):
    def translated(self, path):
        handler = object.__new__(ContentPrefixHandler)
        handler.directory = str(Path("/srv/example"))
        return Path(handler.translate_path(path)).as_posix()

    def test_content_prefixed_routes_strip_production_mount(self):
        self.assertEqual(self.translated("/content/learning/"), "/srv/example/learning")
        self.assertEqual(self.translated("/content/assets/file.pdf"), "/srv/example/assets/file.pdf")

    def test_root_routes_remain_available(self):
        self.assertEqual(self.translated("/learning/"), "/srv/example/learning")


if __name__ == "__main__":
    unittest.main()
