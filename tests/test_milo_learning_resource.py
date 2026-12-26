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
        self.tags = []
        self.aria_refs = []
        self.aria_labels = []
        self.event_attrs = []
        self.links = []
        self._link = None
        self.svg_attrs = []
        self.svg_text_ids = {}
        self._svg_text_id = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(tag)
        if tag == "title" and self.get_starttag_text() is not None:
            self.svg_titles += 1
        if tag == "desc":
            self.svg_descs += 1
        for ref_attr in ("aria-labelledby", "aria-describedby"):
            if ref_attr in attrs:
                self.aria_refs.extend(attrs[ref_attr].split())
        if "aria-label" in attrs:
            self.aria_labels.append(attrs["aria-label"])
        self.event_attrs.extend(name for name in attrs if name.startswith("on"))
        if tag == "a":
            self._link = [attrs.get("href", ""), ""]
        if tag == "svg":
            self.svg_attrs.append(attrs)
        if tag in {"title", "desc"} and "id" in attrs:
            self._svg_text_id = attrs["id"]
            self.svg_text_ids[self._svg_text_id] = ""

    def handle_data(self, data):
        if self._link is not None:
            self._link[1] += data
        if self._svg_text_id is not None:
            self.svg_text_ids[self._svg_text_id] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._link is not None:
            self.links.append(tuple(self._link))
            self._link = None
        if tag in {"title", "desc"}:
            self._svg_text_id = None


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
        self.assertIn(b"/Subject", self.pdf)
        self.assertIn(b"/Creator (Already Here LLC Learning Lab)", self.pdf)
        self.assertIn(b"/Author (Already Here LLC Learning Lab)", self.pdf)
        self.assertIn(b"Milo and the Message Map", self.pdf)
        self.assertIn(b"Free Classroom Edition", self.pdf)

    def _accessible_parser(self):
        parser = SemanticHTMLParser()
        parser.feed(self.accessible)
        return parser

    def test_aria_references_resolve_to_existing_ids(self):
        parser = self._accessible_parser()
        self.assertTrue(parser.aria_refs, "accessible edition should label its sections")
        for ref in parser.aria_refs:
            self.assertIn(ref, parser.ids, f"aria reference {ref!r} has no target element")
        for label in parser.aria_labels:
            self.assertTrue(label.strip(), "aria-label must not be empty")

    def test_no_script_form_iframe_or_tracking_markup(self):
        parser = self._accessible_parser()
        for forbidden in ("script", "form", "iframe", "object", "embed", "input"):
            self.assertNotIn(forbidden, parser.tags)
        self.assertEqual(parser.event_attrs, [], "no inline event handlers")
        combined = (self.landing + "\n" + self.accessible).lower()
        for tracker in (
            "googletagmanager", "google-analytics", "gtag(", "fbq(",
            "connect.facebook.net", "hotjar", "umami", "plausible",
            "javascript:", "<script", "<form", "<iframe",
        ):
            self.assertNotIn(tracker, combined)

    def test_link_text_is_descriptive_and_unambiguous(self):
        parser = self._accessible_parser()
        landing_links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", self.landing)
        links = [(href, text) for text, href in landing_links] + parser.links
        self.assertGreaterEqual(len(links), 5)
        vague = {"click here", "here", "link", "this", "read more", "download", "more", "website"}
        by_text = {}
        for href, text in links:
            normalized = " ".join(text.split()).strip().lower()
            self.assertGreaterEqual(len(normalized), 12, f"link text too vague: {text!r}")
            self.assertNotIn(normalized, vague)
            if normalized in by_text:
                self.assertEqual(by_text[normalized], href, "same link text must not go to different places")
            by_text[normalized] = href
        self.assertIn("the already here llc main website", by_text)

    def test_landing_has_single_bold_cta_and_no_at_a_glance_clutter(self):
        bold_links = re.findall(r"\*\*\[([^\]]+)\]\(([^)]+)\)\*\*", self.landing)
        self.assertEqual(len(bold_links), 1, "landing keeps exactly one bold call to action")
        self.assertIn("Download the free PDF", bold_links[0][0])
        self.assertNotIn("at a glance", self.landing.lower())

    def test_heading_order_landing_and_accessible(self):
        landing_levels = [len(m.group(1)) for m in re.finditer(r"^(#{1,6})\s", self.landing, re.MULTILINE)]
        self.assertTrue(landing_levels)
        self.assertNotIn(1, landing_levels, "layout provides the sole H1")
        self.assertEqual(landing_levels[0], 2)
        for a, b in zip(landing_levels, landing_levels[1:]):
            self.assertLessEqual(b - a, 1, "landing headings must not skip levels")
        parser = self._accessible_parser()
        levels = [int(h[1]) for h in parser.headings]
        self.assertEqual(levels[0], 2)
        for a, b in zip(levels, levels[1:]):
            self.assertLessEqual(b - a, 1, "accessible headings must not skip levels")

    def test_svg_title_and_desc_ids_are_referenced(self):
        parser = self._accessible_parser()
        self.assertEqual(len(parser.svg_attrs), 1)
        svg = parser.svg_attrs[0]
        self.assertEqual(svg.get("role"), "img")
        self.assertEqual(svg.get("focusable"), "false", "labelled SVG must not add a keyboard stop")
        referenced = svg.get("aria-labelledby", "").split()
        self.assertEqual(set(referenced), {"map-title", "map-desc"})
        for ref in referenced:
            self.assertIn(ref, parser.svg_text_ids)
            self.assertTrue(parser.svg_text_ids[ref].strip(), f"{ref} must have text")

    def test_svg_colors_are_known_and_contrast_safe(self):
        colors = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}", self.accessible)}
        approved = {"#12737a", "#fdeaa7", "#e5f4ef", "#102a43"}
        self.assertLessEqual(colors, approved, "new SVG colors need a contrast check before approval")

        def luminance(hex_color):
            channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        def ratio(foreground, background):
            light, dark = sorted((luminance(foreground), luminance(background)), reverse=True)
            return (light + 0.05) / (dark + 0.05)

        # SVG label text on both node fills; route/stroke color on white and both fills.
        for foreground, background in (
            ("#102a43", "#fdeaa7"), ("#102a43", "#e5f4ef"),
            ("#12737a", "#ffffff"), ("#12737a", "#fdeaa7"), ("#12737a", "#e5f4ef"),
        ):
            self.assertGreaterEqual(ratio(foreground, background), 4.5, f"{foreground} on {background}")


if __name__ == "__main__":
    unittest.main()
