import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parents[1]
LANDING = ROOT / "learning" / "index.md"
ACCESSIBLE = ROOT / "learning" / "milo-and-the-message-map-accessible.html"
PDF = ROOT / "assets" / "learning" / "milo-and-the-message-map.pdf"


class SemanticHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.headings = []
        self.svg_titles = 0
        self.svg_descs = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in {"h1", "h2", "h3"}:
            self.headings.append(tag)
        if tag == "title" and self.get_starttag_text() is not None:
            self.svg_titles += 1
        if tag == "desc":
            self.svg_descs += 1


class MiloLearningResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.landing = LANDING.read_text(encoding="utf-8")
        cls.accessible = ACCESSIBLE.read_text(encoding="utf-8")
        cls.pdf = PDF.read_bytes()

    def test_landing_page_is_private_direct_link_resource_with_real_byline(self):
        self.assertIn("noindex: true", self.landing)
        self.assertIn("sitemap: false", self.landing)
        self.assertIn("privacy_resource: true", self.landing)
        self.assertIn("**By Already Here LLC Learning Lab**", self.landing)
        self.assertIn("Version 1.0", self.landing)
        self.assertIn("Published December 24, 2026", self.landing)

    def test_landing_page_links_pdf_and_accessible_alternative(self):
        self.assertIn("assets/learning/milo-and-the-message-map.pdf", self.landing)
        self.assertIn("learning/milo-and-the-message-map-accessible/", self.landing)
        self.assertIn("screen readers", self.landing)
        self.assertIn("keyboard-only", self.landing)

    def test_landing_page_states_audience_time_cost_goal_and_privacy_posture(self):
        for expected in (
            "children ages 7–10",
            "10–15 minutes",
            "**Cost:** free",
            "trace a message route",
            "no child account, child sign-up, child payment",
        ):
            self.assertIn(expected, self.landing)
        self.assertNotRegex(self.landing, r"^Already Here LLC\s*\|", "publisher line must not become a Markdown table")

    def test_accessible_edition_has_unique_ids_and_heading_structure(self):
        parser = SemanticHTMLParser()
        parser.feed(self.accessible)
        self.assertEqual(len(parser.ids), len(set(parser.ids)), "HTML IDs must be unique")
        self.assertNotIn("h1", parser.headings, "layout provides the sole H1")
        self.assertEqual(parser.headings[0], "h2")
        levels=[int(h[1]) for h in parser.headings]
        for a,b in zip(levels,levels[1:]): self.assertLessEqual(b-a,1)
        self.assertIn("<figure>", self.accessible)
        self.assertNotIn('<figure role="img"', self.accessible)
        self.assertIn('<svg role="img"', self.accessible)
        self.assertIn("Choose the best meaning", self.accessible)
        self.assertNotIn("Circle the best meaning", self.accessible)
        self.assertIn("h2", parser.headings)
        self.assertIn("h3", parser.headings)
        self.assertGreaterEqual(parser.svg_titles, 1)
        self.assertGreaterEqual(parser.svg_descs, 1)
        self.assertNotIn('height="auto"', self.accessible, "SVG height must use valid CSS rather than an invalid length attribute")

    def test_accessible_edition_contains_complete_story_activity_key_and_rights(self):
        for expected in (
            "Milo wanted to send a paper message",
            "The backup path",
            "paper-only activity",
            "arrange four labeled objects",
            "raised-line materials or verbally describe",
            "Adult facilitator and answer key",
            "Learning goal",
            "Suggested activity (10–15 minutes)",
            "Answer key",
            "No child account, sign-up form, personal-information submission, payment",
            "Commercial reuse, resale, republication, adaptation",
        ):
            self.assertIn(expected, self.accessible)

    def test_learning_resources_do_not_include_placeholder_or_tracking_language(self):
        combined = self.landing + "\n" + self.accessible
        self.assertNotRegex(combined, re.compile(r"lorem|TODO|TBD|placeholder", re.IGNORECASE))
        self.assertNotIn("Google Analytics", combined)
        self.assertNotIn("gtag(", combined)

    def test_pdf_is_four_pages_with_english_language_metadata(self):
        self.assertTrue(self.pdf.startswith(b"%PDF-"), "Milo PDF must be a valid PDF file")
        self.assertIn(b"/Type /Pages", self.pdf)
        self.assertIn(b"/Count 4", self.pdf)
        self.assertIn(b"/Lang (en\\055US)", self.pdf)
        self.assertIn(b"/Title", self.pdf)
        self.assertIn(b"/Author", self.pdf)
        self.assertIn(b"/Keywords", self.pdf)


if __name__ == "__main__":
    unittest.main()
