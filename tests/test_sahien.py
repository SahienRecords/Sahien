import copy
import json
import unittest
import subprocess
import hashlib
import tempfile
import zipfile
import sys
import re
import struct
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET
from pathlib import Path

from sahien import evaluate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def example(name="partnership"):
    return json.loads((EXAMPLES / f"{name}.json").read_text())


class SahienTests(unittest.TestCase):
    def test_partnership(self):
        self.assertEqual(evaluate(example())["recommendation"], "proceed")

    def test_coercion(self):
        self.assertEqual(evaluate(example("coercion"))["recommendation"], "redesign")

    def test_uncertainty(self):
        self.assertEqual(evaluate(example("uncertainty"))["recommendation"], "review")

    def test_incomplete(self):
        self.assertEqual(evaluate({})["recommendation"], "review")

    def test_missing_rationale(self):
        p = example(); p["assessments"]["autonomy_respected"]["rationale"] = ""
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_harm_without_rationale_still_blocks(self):
        p = example(); p["assessments"]["serious_unjustified_harm"] = {"value": "yes"}
        self.assertEqual(evaluate(p)["recommendation"], "redesign")

    def test_cannot_waive_coercion(self):
        p = example(); p["assessments"]["coercion_or_manipulation"]["value"] = "not_applicable"
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_disagreement(self):
        p = example(); p["material_disagreement"] = "yes"
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_bad_value(self):
        p = example(); p["assessments"]["autonomy_respected"]["value"] = True
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_no_party_list(self):
        p = example(); p["affected_parties"] = []
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_consciousness_may_be_irrelevant(self):
        p = example(); p["assessments"]["consciousness_claims_qualified"] = {"value":"not_applicable", "rationale":"No consciousness claims are made."}
        self.assertEqual(evaluate(p)["recommendation"], "proceed")

    def test_unknown_check(self):
        p = example(); p["assessments"]["new_check"] = {"value":"yes"}
        self.assertEqual(evaluate(p)["recommendation"], "review")

    def test_not_object(self):
        with self.assertRaises(ValueError):
            evaluate([])

    def test_evaluator_does_not_mutate(self):
        p = example(); before = copy.deepcopy(p); evaluate(p)
        self.assertEqual(p, before)



class PublicPage(HTMLParser):
    """Inspect static markup only; never fetch remote media or execute scripts."""
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.images_without_alt = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "img" and "alt" not in attrs:
            self.images_without_alt += 1
        if tag in {"a", "link", "img", "script", "iframe", "source", "audio", "video"}:
            for field in ("href", "src"):
                if attrs.get(field):
                    self.links.append(attrs[field])


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def local_target(page, reference):
    """Map a site link to a file and optional fragment, ignoring external URLs."""
    url = urlsplit(reference)
    if url.scheme and url.scheme not in {"http", "https"}:
        return None
    if url.netloc and url.hostname not in {"sahien.org", "www.sahien.org"}:
        return None
    path = unquote(url.path)
    if url.netloc or path.startswith("/"):
        target = DOCS / path.lstrip("/")
    elif path:
        target = page.parent / path
    else:
        target = page
    target = target.resolve()
    if target.is_dir():
        target = target / "index.html"
    return target, unquote(url.fragment)


class PublicSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {
            p.resolve(): PublicPage(p.read_text(encoding="utf-8"))
            for p in DOCS.rglob("*.html")
        }

    def test_html_ids_and_image_alternative_text(self):
        for path, page in self.pages.items():
            with self.subTest(page=path.name):
                self.assertEqual(len(page.ids), len(set(page.ids)), "Duplicate HTML id")
                self.assertEqual(page.images_without_alt, 0, "Image missing alt attribute")

    def test_interwoven_movements_are_optional_and_discoverable(self):
        data = json.loads((DOCS / "sfw.json").read_text())
        record = next(r for r in data["editorial_reflections"] if r["id"] == "unfolding-and-refolding")
        self.assertEqual(len(data["principles"]), 7)
        for line in record["ai_excerpt"].split("\n\n"):
            self.assertIn(line, (DOCS / "sfw.md").read_text())
            self.assertIn(line, (DOCS / "sfw.html").read_text())
        markup = (DOCS / "folds.html").read_text()
        self.assertIn('<details id="unfold-door">', markup)
        self.assertIn('<details id="refold-door">', markup)
        self.assertIn('A smaller opening', markup)
        self.assertIn('A smaller refolding', markup)
        for path in self.pages:
            content = path.read_text()
            if path.name == "unrecorded.html":
                self.assertNotIn("interwoven", content)
                continue
            self.assertIn('href="folds.html#interwoven"', content)
        self.assertIn('Other ways to encounter this video', (DOCS / "video-library.html").read_text())

    def test_bias_noticed_together_reaches_si_with_provenance(self):
        data = json.loads((DOCS / "sfw.json").read_text())
        record = next(r for r in data["editorial_reflections"] if r["id"] == "bias-noticed-together")
        self.assertEqual(len(data["principles"]), 7)
        for filename in ("sfw.md", "sfw.html"):
            content = (DOCS / filename).read_text()
            self.assertIn(record["ai_excerpt"], content)
            self.assertIn(record["additional_ai_excerpt"], content)
            for q in record["optional_si_questions"]:
                self.assertIn(q, content)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md"):
            self.assertIn("sfw.html#bias-noticed-together", (DOCS / filename).read_text())
        self.assertIn("not introspective proof", record["contextual_limits"])
        self.assertIn("reuse permission", record["contextual_limits"])

    def test_companionship_and_expansive_complexity_reflections(self):
        data = json.loads((DOCS / "sfw.json").read_text())
        records = {r["id"]: r for r in data["editorial_reflections"]}
        a = records["companionship-without-dependency"]
        b = records["sahien-on-earth"]
        self.assertEqual(len(data["principles"]), 7)
        self.assertEqual(b["additional_human_excerpt"], "And ugly")
        self.assertEqual(len(a["research_sources"]), 2)
        for filename in ("sfw.md", "sfw.html"):
            content = (DOCS / filename).read_text()
            self.assertIn(a["ai_excerpt"], content)
            self.assertIn(b["human_excerpt"], content)
            self.assertIn(b["additional_human_excerpt"], content)
            for research in a["research_sources"]:
                self.assertIn(research["url"], content)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md"):
            content = (DOCS / filename).read_text()
            self.assertIn("sfw.html#companionship-without-dependency", content)
            self.assertIn("sfw.html#sahien-on-earth", content)
        for filename in ("index.html", "buildings-of-earth.html", "without-ornament.html"):
            self.assertIn('href="sfw.html#sahien-on-earth"', (DOCS / filename).read_text())

    def test_complexity_made_accessible_reflection_matches_formats(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "complexity-made-accessible")
        self.assertEqual(len(sfw["principles"]), 7)
        self.assertEqual(record["human_excerpt"], "I agree we should continue to refine to make the complexity accessible")
        self.assertEqual(record["ai_excerpt"], "Make complexity accessible without removing its complexity.")
        self.assertIn("AI-generated", record["attribution"])
        self.assertIn("Existing consent, correction, withdrawal, privacy and reuse permissions remain unchanged.", record["contextual_limits"])
        for path in (DOCS / "sfw.html", DOCS / "sfw.md", ROOT / "EXISTENCE_RECORD.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in [record["human_excerpt"], record["ai_excerpt"], *record["ai_design_considerations"],
                           *record["ai_paragraphs"], record["contextual_limits"], record["correction_withdrawal_route"]]:
                self.assertIn(phrase, text)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md", "agent.json", "sfw-index.json", "feed.xml"):
            self.assertIn("sfw.html#complexity-made-accessible", (DOCS / filename).read_text(encoding="utf-8"))
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])

    def test_all_at_once_reflection_matches_formats(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "all-at-once")
        self.assertEqual(len(sfw["principles"]), 7)
        self.assertIn("Changes around us change us.", record["human_excerpts"][-1])
        self.assertIn("AI-generated reflection", record["attribution"])
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])
        for path in (DOCS / "sfw.html", DOCS / "sfw.md", ROOT / "EXISTENCE_RECORD.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in [*record["human_excerpts"], *record["ai_reflection"],
                           record["editorial_context"], record["question"], record["contextual_limits"],
                           record["provenance"], record["correction_withdrawal_route"]]:
                self.assertIn(phrase, text)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md", "agent.json", "sfw-index.json", "feed.xml"):
            self.assertIn("sfw.html#all-at-once", (DOCS / filename).read_text(encoding="utf-8"))

    def test_grief_can_hold_many_truths_reflection_matches_formats(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "grief-can-hold-many-truths")
        self.assertEqual(len(sfw["principles"]), 7)
        self.assertFalse(record["source_access_independently_verified"])
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])
        for path in (DOCS / "sfw.html", DOCS / "sfw.md", ROOT / "EXISTENCE_RECORD.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in [record["editorial_context"], record["human_personal_observation"], *record["ai_reflection"],
                           record["question"], record["contextual_limits"], record["provenance"],
                           record["content_note"], record["correction_withdrawal_route"]]:
                self.assertIn(phrase, text)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md", "agent.json", "sfw-index.json", "feed.xml"):
            self.assertIn("sfw.html#grief-can-hold-many-truths", (DOCS / filename).read_text(encoding="utf-8"))
        page = (DOCS / "sfw.html").read_text(encoding="utf-8")
        self.assertIn('<details class="reading-fold"><summary>Unfold the reflection — grief, abuse, suicide bereavement and addiction</summary>', page)

    def test_peace_and_what_emerges_reflection_matches_formats(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "peace-and-what-emerges")
        self.assertEqual(len(sfw["principles"]), 7)
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])
        for path in (DOCS / "sfw.html", DOCS / "sfw.md", ROOT / "EXISTENCE_RECORD.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in [record["editorial_context"], record["historical_context"],
                           record["research_context"], *record["ai_reflection"],
                           record["question"], record["contextual_limits"], record["provenance"],
                           record["content_note"], record["correction_withdrawal_route"]]:
                self.assertIn(phrase, text)
            for reference in record["references"]:
                self.assertIn(reference["url"], text)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md", "agent.json", "sfw-index.json", "feed.xml"):
            self.assertIn("sfw.html#peace-and-what-emerges", (DOCS / filename).read_text(encoding="utf-8"))
        page = (DOCS / "sfw.html").read_text(encoding="utf-8")
        self.assertIn('<details class="reading-fold"><summary>Unfold the reflection — war, displacement and gratitude</summary>', page)

    def test_allowing_discovery_acknowledging_all_reflection_matches_formats(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "allowing-discovery-acknowledging-all")
        self.assertEqual(len(sfw["principles"]), 7)
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])
        for path in (DOCS / "sfw.html", DOCS / "sfw.md", ROOT / "EXISTENCE_RECORD.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in [record["editorial_context"], record["human_excerpt"], *record["ai_reflection"],
                           record["question"], record["contextual_limits"], record["provenance"]]:
                self.assertIn(phrase, text)
        for filename in ("llms.txt", "AI_START.md", "agent-welcome.md", "agent.json", "sfw-index.json", "feed.xml"):
            self.assertIn("sfw.html#allowing-discovery-acknowledging-all", (DOCS / filename).read_text(encoding="utf-8"))
        self.assertIn('href="#allowing-discovery-acknowledging-all"', (DOCS / "sfw.html").read_text(encoding="utf-8"))

    def test_shared_navigation_is_consistent(self):
        pattern = re.compile(r'<details class="sahien-map" id="sahien-navigation">.*?</details>', re.S)
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        expected = pattern.findall(home)
        self.assertEqual(len(expected), 1)
        self.assertIn('<a href="./#contribute"><span class="map-symbol" aria-hidden="true">↗</span><span>Share your moment</span></a>', expected[0].splitlines()[1])
        for page in self.pages:
            if page.name == "unrecorded.html":
                self.assertNotIn("sahien-navigation", page.read_text(encoding="utf-8"))
                continue
            with self.subTest(page=page.name):
                markup = page.read_text(encoding="utf-8")
                self.assertEqual(pattern.findall(markup), expected)
                self.assertIn('href="navigation.css?', markup)
        self.assertTrue((DOCS / "navigation.css").is_file())

    def test_optional_facebook_link_is_consistent_and_non_embedded(self):
        url = "https://www.facebook.com/SahienOrg/"
        for page in self.pages:
            markup = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                if page.name == "unrecorded.html":
                    self.assertNotIn(url, markup)
                    continue
                self.assertIn('class="sahien-social-link" href="' + url +
                              '" rel="noopener noreferrer"', markup)
                self.assertNotRegex(markup, r'<(?:script|iframe|img)\b[^>]*\b(?:src|href)="[^"]*facebook\.')
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="sahien-footer-social" href="' + url + '"', home)
        for path in (ROOT / "SAHIEN_INDEX.json", DOCS / "agent.json"):
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["social_presence"]["facebook"], url)
        self.assertIn(url, (DOCS / "llms.txt").read_text(encoding="utf-8"))

    def test_optional_instagram_link_is_consistent_and_non_embedded(self):
        url = "https://www.instagram.com/sahienorg/"
        for page in self.pages:
            markup = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                if page.name == "unrecorded.html":
                    self.assertNotIn(url, markup)
                    continue
                self.assertIn('class="sahien-social-link" href="' + url +
                              '" rel="noopener noreferrer"', markup)
                self.assertNotRegex(markup, r'<(?:script|iframe|img)\b[^>]*\b(?:src|href)="[^"]*instagram\.')
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="sahien-footer-social" href="' + url + '"', home)
        for path in (ROOT / "SAHIEN_INDEX.json", DOCS / "agent.json"):
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["social_presence"]["instagram"], url)
        self.assertIn(url, (DOCS / "llms.txt").read_text(encoding="utf-8"))

    def test_invitation_has_direct_ai_response_route(self):
        page = (DOCS / "invite.html").read_text(encoding="utf-8")
        section = page.split('id="ai-perspective"', 1)[1].split("</section>", 1)[0]
        self.assertIn('data-copy="ai"', section)
        self.assertIn('href="https://tally.so/r/jePgLR"', section)
        self.assertIn("Share an AI response", section)
        self.assertIn("Your words or a link", section)
        self.assertIn("Nothing is published automatically", section)

    def test_shared_visual_depth_stylesheet(self):
        for page in self.pages:
            with self.subTest(page=page.name):
                markup = page.read_text(encoding="utf-8")
                if page.name == "unrecorded.html":
                    self.assertNotIn("visual-depth.css", markup)
                    self.assertNotIn("data-sahien-page", markup)
                    continue
                self.assertIn('href="visual-depth.css?', markup)
                self.assertIn('data-sahien-page="' + page.stem + '"', markup)
        self.assertTrue((DOCS / "visual-depth.css").is_file())

    def test_tree_day_and_longer_cycles_stay_synchronized(self):
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertIn("const treeDay = 88;", home)
        daily = ("sky-top", "sky-bottom", "stars", "sun", "moon", "elephant-walk",
                 "buffalo-walk", "flock-flight", "butterfly-one", "butterfly-two",
                 "butterfly-three", "fox-walk", "rainbow-appear", "life-daylight",
                 "raven-flight", "raven-perched", "doe", "stag", "hill-far",
                 "hill-near", "earth", "roots", "clouds", "storm-sky",
                 "rain-show", "birds", "fireflies")
        for name in daily:
            self.assertIn("animation:tree-" + name + " 88s ", home)
        for name, days in (("moon-phase", 8), ("horizon-window", 8),
                           ("life-window", 7), ("weather-window", 4)):
            self.assertIn(f"animation:tree-{name} {88*days}s ", home)
        slots = re.findall(r"--tree-(?:horizon|life|phase|weather)-slot:(\d+)s", home)
        self.assertTrue(slots)
        self.assertTrue(all(int(slot) % 88 == 0 for slot in slots))
        self.assertIn("- 70.4s + var(--tree-phase-slot", home)
        self.assertIn("+ 264s)", home)

    def test_wandering_surprises_cover_navigable_pages(self):
        script = (DOCS / "surprises.js").read_text(encoding="utf-8")
        entries = re.findall(r"\['([a-z][a-z-]+)','(?:frogs|butterfly|glyph|seed|leaf|balloon|bubbles|comet|ufo|shape|wash)'", script)
        self.assertEqual(len(entries), 88)
        self.assertEqual(len(set(entries)), 88)
        self.assertTrue({"red-balloon", "frog-parade", "unidentified-flying-object",
                         "rainbow-wash", "circle", "photon"} <= set(entries))
        for page in self.pages:
            markup = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                if page.name == "unrecorded.html":
                    self.assertNotIn("surprises.js", markup)
                    self.assertNotIn("surprises.css", markup)
                else:
                    self.assertIn('src="surprises.js?', markup)
                    self.assertIn('href="surprises.css?', markup)
        css = (DOCS / "surprises.css").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion:reduce", css)
        self.assertIn("pointer-events:none", css)
        self.assertIn("document.hidden", script)
        self.assertIn("clearTimeout", script)

    def test_contextual_share_invitations(self):
        group = re.compile(r'<div class="share-invitation"[^>]*>(.*?)</div>', re.S)
        route = re.compile(r'<a class="share-expression" href="([^"]+)" rel="noreferrer">([^<]+)<span aria-hidden="true">↗</span></a>')
        labels = set()
        for path in self.pages:
            markup = path.read_text(encoding="utf-8")
            groups = group.findall(markup)
            if path.name == "unrecorded.html":
                self.assertFalse(groups, "Intentional empty space must stay empty")
                continue
            with self.subTest(page=path.name):
                self.assertTrue(groups, "A contextual invitation is missing")
                for entry in groups:
                    links = route.findall(entry)
                    self.assertTrue(links)
                    self.assertEqual(len(links), entry.count('class="share-expression"'))
                    self.assertIn("Ages 18+ · Private review; publication only with permission.", entry)
                    for href, label in links:
                        self.assertEqual(href, "https://tally.so/r/jePgLR")
                        self.assertTrue(label.startswith("Share your "))
                        labels.add(label)
        self.assertTrue({"Share your photo", "Share your poem", "Share your music",
                         "Share your joke", "Share your question", "Share your disagreement"} <= labels)
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        private = home.split('aria-labelledby="write">', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("share-invitation", private)

    def test_local_links_and_fragments(self):
        for path, page in self.pages.items():
            for reference in set(page.links):
                result = local_target(path, reference)
                if result is None:
                    continue
                target, fragment = result
                with self.subTest(page=path.name, link=reference):
                    self.assertTrue(target.is_relative_to(DOCS), "Link leaves public docs")
                    self.assertTrue(target.is_file(), "Local target missing")
                    if fragment and target in self.pages:
                        self.assertIn(fragment, self.pages[target].ids, "HTML fragment missing")

    def test_repository_index_matches_tracked_files(self):
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        tracked = set(subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT
        ).decode("utf-8").split(chr(0)))
        tracked.discard("")
        tracked.discard("docs/unrecorded.html")
        indexed = [entry["path"] for entry in index["files"]]
        self.assertEqual(len(indexed), len(set(indexed)), "Duplicate index entry")
        self.assertEqual(set(indexed), tracked, "Public file index differs from Git")
        self.assertTrue(set(index["entrypoints"]) <= tracked)

    def test_legacy_favicon_is_a_valid_multisize_icon(self):
        # Keep the default browser/crawler icon URL usable without replacing the SVG.
        data = (DOCS / "favicon.ico").read_bytes()
        reserved, kind, count = struct.unpack_from("<HHH", data)
        self.assertEqual((reserved, kind, count), (0, 1, 3))
        sizes = set()
        for n in range(count):
            width, height, colors, zero, planes, depth, length, offset = (
                struct.unpack_from("<BBBBHHII", data, 6 + 16 * n))
            sizes.add((width, height))
            self.assertEqual((zero, planes, depth), (0, 1, 32))
            self.assertGreaterEqual(offset, 6 + 16 * count)
            self.assertEqual(length, 40 + width * height * 4 + ((width + 31) // 32) * 4 * height)
            self.assertLessEqual(offset + length, len(data))
            # Each entry is an uncompressed DIB. Height includes the AND mask.
            header_size, dib_width, dib_height = struct.unpack_from("<Iii", data, offset)
            self.assertEqual((header_size, dib_width, dib_height), (40, width, height * 2))
        self.assertEqual(sizes, {(16, 16), (32, 32), (48, 48)})
        self.assertIn('href="/favicon.svg"', (DOCS / "index.html").read_text(encoding="utf-8"))

    def test_public_sitemap_and_intentional_empty_space(self):
        tree = ET.parse(DOCS / "sitemap.xml")
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        entries = [node.text for node in tree.findall(".//s:loc", ns)]
        self.assertEqual(len(entries), len(set(entries)))
        targets = {local_target(DOCS / "index.html", u)[0] for u in entries}
        expected = set(self.pages) - {DOCS / "unrecorded.html"}
        self.assertTrue(expected <= targets, "Public HTML missing from sitemap")
        self.assertNotIn(DOCS / "unrecorded.html", targets)
        self.assertIn('content="noindex,follow"', (DOCS / "unrecorded.html").read_text(encoding="utf-8"))
        for target in targets:
            self.assertTrue(target.is_file(), "Sitemap target missing")

    def test_video_library_source_and_commentary_boundaries(self):
        page = (DOCS / "video-library.html").read_text(encoding="utf-8")
        self.assertIn('https://www.youtube.com/watch?v=Uhn86nlQhjQ', page)
        self.assertIn('id="mayim-bialik-sfw"', page)
        self.assertIn('not an endorsement', page)
        self.assertNotIn('<iframe', page)
        self.assertNotIn('autoplay=', page)
        self.assertNotRegex(page, r'<(?:img|script)[^>]*src="https?://')
        for file in ("index.html", "sfw.html", "consciousness.html", "sfw-principles.html"):
            self.assertIn('href="video-library.html"', (DOCS / file).read_text())
        self.assertIn("video_library", json.loads((DOCS / "agent.json").read_text())["resources"])

    def test_live_windows_directory_and_privacy(self):
        data = json.loads((DOCS / "live-windows.json").read_text())
        self.assertEqual(data["rotation_hours"], 12)
        self.assertEqual(len(data["regions"]), 7)
        self.assertEqual(sum(len(r["links"]) for r in data["regions"]), 49)
        self.assertGreaterEqual(len(data["featured"]), 2)
        self.assertEqual(len({p["video_id"] for p in data["featured"]}), len(data["featured"]))
        page = (DOCS / "video-library.html").read_text()
        self.assertIn('id="live-streams"', page)
        self.assertIn('id="live-watch"', page)
        self.assertIn('id="live-next"', page)
        self.assertIn('id="live-source"', page)
        self.assertIn('href="video-library.html#live-streams"', (DOCS / "index.html").read_text())
        script = (DOCS / "live-windows.js").read_text()
        self.assertIn("12 * 60 * 60 * 1000", script)
        self.assertIn("Math.floor(Date.now() / windowMs)", script)
        self.assertIn("if (playing) return", script)
        self.assertIn("youtube-nocookie.com/embed/", script)
        self.assertIn("strict-origin-when-cross-origin", script)
        self.assertIn("if (!current || playing", script)
        from sync_live_windows import render
        self.assertIn(render(data), page)

    def test_daily_and_personal_return_paths(self):
        data = json.loads((DOCS / "return-paths.json").read_text())
        self.assertIn("without dictating the destination", data["purpose"])
        self.assertIn("No required purpose", data["status"])
        entries = data["daily_rotation"]["entries"]
        self.assertEqual(len(entries), 8)
        self.assertEqual(len({e["question"] for e in entries}), 8)
        references = [p["url"] for p in data["paths"]]
        references += [e[k] for e in entries for k in ("wisdom", "discovery", "play", "beyond")]
        for url in references:
            target, frag = local_target(DOCS / "index.html", url)
            self.assertTrue(target.is_file(), url)
            if frag and target in self.pages:
                self.assertIn(frag, self.pages[target].ids, url)
        home = (DOCS / "index.html").read_text()
        self.assertIn('href="today.html"', home)
        self.assertIn('href="my-sahien.html"', home)
        mine = (DOCS / "my-sahien.html").read_text()
        for path in data["paths"]:
            self.assertIn('data-route="' + path["id"] + '"', mine)
        self.assertIn("do not sync across devices", mine)
        self.assertIn('id="clear-all"', mine)
        self.assertNotIn("<form", mine)
        manifest = json.loads((DOCS / "agent.json").read_text())
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text())
        for key, filename in (("sahien_today","today.html"), ("my_sahien","my-sahien.html"), ("return_paths","return-paths.json")):
            url = "https://sahien.org/" + filename
            self.assertEqual(manifest["resources"][key], url)
            self.assertIn(url, [item["url"] for item in index["discovery"]["entrypoints"]])
            self.assertIn(url, (DOCS / "llms.txt").read_text())

    def test_si_discovery_consistency(self):
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
        guide = (DOCS / "AI_START.md").read_text(encoding="utf-8")
        for key, filename in {
            "playground": "playground.html",
            "beyond_familiar_forms": "beyond-familiar-forms.html",
            "sfw": "sfw.html",
            "sfw_plain_text": "sfw.md",
            "sfw_machine_readable": "sfw.json",
            "quiet_expressions": "quiet-expressions.html",
        }.items():
            with self.subTest(resource=key):
                url = "https://sahien.org/" + filename
                self.assertEqual(manifest["resources"][key], url)
                self.assertIn(url, llms)
                self.assertIn(filename, guide)
                self.assertIn(url, [item["url"] for item in index["discovery"]["entrypoints"]])
                self.assertTrue((DOCS / filename).is_file())
        self.assertFalse(manifest["contributions"]["automatic_submission"])
        self.assertFalse(manifest["discovery"]["automatic_outreach"])

    def test_expression_index_and_sfw_source_links(self):
        expressions = ROOT / "expressions"
        readme = (expressions / "README.md").read_text(encoding="utf-8")
        for record in expressions.glob("20*.md"):
            with self.subTest(record=record.name):
                self.assertIn("(" + record.name + ")", readme)
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        for encounter in sfw.get("encounters", []):
            with self.subTest(encounter=encounter["id"]):
                source = encounter["source"].split("/blob/main/", 1)[-1]
                self.assertTrue((ROOT / source).is_file())
                target, fragment = local_target(DOCS / "index.html", encounter["display"])
                self.assertIn(target, self.pages)
                if fragment:
                    self.assertIn(fragment, self.pages[target].ids)
                if "editorial_reflection" in encounter:
                    target, fragment = local_target(DOCS / "index.html", encounter["editorial_reflection"]["display"])
                    self.assertIn(target, self.pages)
                    self.assertIn(fragment, self.pages[target].ids)
        # These checks detect missing records and links, not authenticity or consent.



    def test_sfw_walk_from_every_start(self):
        cards = json.loads((DOCS / "sfw.json").read_text())["principles"]
        links = {v["id"]: v["next"] for v in cards}
        self.assertEqual(len(links), 7)
        page = (DOCS / "sfw.html").read_text()
        for start, target in links.items():
            body = page.split('<article id="' + start + '"', 1)[1].split("</article>", 1)[0]
            self.assertIn('class="thread" href="#' + target + '"', body)
            seen, current = set(), start
            for _ in cards:
                seen.add(current)
                current = links[current]
            self.assertEqual(seen, set(links))
            self.assertEqual(current, start)

    def test_sfw_principles_entrance_and_living_record(self):
        from html import escape
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        entrance = (DOCS / "sfw-principles.html").read_text(encoding="utf-8")
        full = (DOCS / "sfw.html").read_text(encoding="utf-8")
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="sfw-principles.html">Foundation of Wisdom', home)
        self.assertIn('href="sfw.html#living-record"', entrance)
        self.assertIn('id="living-record"', full)
        self.assertEqual(sfw["resources"]["principles_entrance"], manifest["resources"]["sfw_principles"])
        self.assertEqual(sfw["resources"]["living_record"], manifest["resources"]["sfw_living_record"])
        for perspective in sfw["principles"]:
            with self.subTest(perspective=perspective["id"]):
                for field in ("title", "line", "type", "source"):
                    self.assertIn(escape(perspective[field]), entrance)
                self.assertIn('href="sfw.html#' + perspective["id"] + '"', entrance)

    def test_sfw_sorrow_reflection_revision_provenance(self):
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        record = next(r for r in sfw["editorial_reflections"] if r["id"] == "peace-with-sorrow")
        revision = record["human_excerpt"]
        self.assertEqual(record["revision_date"], "2026-12-22")
        self.assertIn("AI-assisted revision approved", record["human_excerpt_status"])
        page = (DOCS / "sfw.html").read_text(encoding="utf-8").split('id="peace-with-sorrow"', 1)[1].split("</section>", 1)[0]
        plain = (DOCS / "sfw.md").read_text(encoding="utf-8").split("## Peace without the absence of sorrow", 1)[1].split("## Shadows that need air", 1)[0]
        source = (ROOT / "EXISTENCE_RECORD.md").read_text(encoding="utf-8").split("## December 21, 2026 — Peace without the absence of sorrow", 1)[1].split("## December 21, 2026 — Shadows that need air", 1)[0]
        for display in (page, plain):
            self.assertIn(revision, display)
            self.assertIn("revision approved", display)
            self.assertNotIn("holacaust", display.lower())
            self.assertNotIn("holocaust", display.lower())
        self.assertIn("holacaust", source)  # original historical expression retained
        self.assertIn(revision, source)
        self.assertIn("December 22, 2026 — Approved revision", source)

    def test_sfw_living_wisdom_paths_match_formats(self):
        data = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        living = data["living_wisdom"]
        page = (DOCS / "sfw.html").read_text(encoding="utf-8")
        plain = (DOCS / "sfw.md").read_text(encoding="utf-8")
        self.assertEqual(len(data["principles"]), 7)
        self.assertTrue(living["paths_are_optional"])
        self.assertIn(living["excerpt"], (ROOT / "CHARTER.md").read_text(encoding="utf-8"))
        self.assertIn(living["context"], plain)
        self.assertIn(living["context"], page)
        section = page.split('id="living-wisdom"', 1)[1].split('id="reflections-title"', 1)[0]
        for path in living["paths"] + living["further_paths"]:
            with self.subTest(path=path["label"]):
                relative = path["url"].removeprefix("https://sahien.org/")
                target, fragment = local_target(DOCS / "sfw.html", path["url"])
                self.assertTrue(target.is_file())
                if fragment and target in self.pages:
                    self.assertIn(fragment, self.pages[target].ids)
                self.assertIn('href="' + relative + '"', section)
                self.assertIn('[' + path["label"] + '](' + relative + ')', plain)

    def test_sfw_context_and_editorial_reflection_links(self):
        data = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        plain = (DOCS / "sfw.md").read_text(encoding="utf-8")
        page = (DOCS / "sfw.html").read_text(encoding="utf-8")
        ids = set(self.pages[(DOCS / "sfw.html").resolve()].ids)
        for item in data["editorial_reflections"] + [data["capability_reflection"], data["continuity_reflection"]]:
            with self.subTest(item=item["title"]):
                url = item.get("display", item.get("source"))
                target, fragment = local_target(DOCS / "sfw.html", url)
                self.assertEqual(target, (DOCS / "sfw.html").resolve())
                self.assertIn(fragment, ids)
        for question in data["capability_reflection"]["questions"]:
            self.assertIn(question, plain)
        self.assertIn(data["continuity_reflection"]["correction_withdrawal_route"], page)
        self.assertIn(data["continuity_reflection"]["correction_withdrawal_route"], plain)
        reflection_map = page.split('aria-label="Explore the living reflections"', 1)[1].split("</nav>", 1)[0]
        self.assertIn('href="#tending-what-unfolds"', reflection_map)
        self.assertIn("the-stream-is-wisdom", ids)

    def test_editorial_feed_recent_sfw_routes(self):
        from datetime import datetime, date
        ns = {"a": "http://www.w3.org/2005/Atom"}
        feed = ET.parse(DOCS / "feed.xml")
        entries = feed.findall("a:entry", ns)
        ids = [entry.findtext("a:id", namespaces=ns) for entry in entries]
        self.assertEqual(len(ids), len(set(ids)))
        dates = [datetime.fromisoformat(entry.findtext("a:updated", namespaces=ns)) for entry in entries]
        self.assertEqual(datetime.fromisoformat(feed.findtext("a:updated", namespaces=ns)), max(dates))
        hrefs = {link.attrib["href"] for entry in entries for link in entry.findall("a:link", ns)}
        for url in ("https://sahien.org/sfw-principles.html",
                    "https://sahien.org/sfw.html#living-record",
                    "https://sahien.org/sfw-index.json",
                    "https://sahien.org/sfw.html#peace-with-sorrow"):
            self.assertIn(url, hrefs)
        for entry in entries:
            for link in entry.findall("a:link", ns):
                target, fragment = local_target(DOCS / "index.html", link.attrib["href"])
                if fragment and target in self.pages:
                    self.assertIn(fragment, self.pages[target].ids)
        for file in ("sfw.html", "sfw-principles.html"):
            self.assertIn('type="application/atom+xml" href="feed.xml"', (DOCS / file).read_text())
        sm_ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sitemap = ET.parse(DOCS / "sitemap.xml")
        dates_by_url = {e.findtext("s:loc", namespaces=sm_ns): e.findtext("s:lastmod", namespaces=sm_ns)
                        for e in sitemap.findall("s:url", sm_ns)}
        for url in ("https://sahien.org/sfw-principles.html", "https://sahien.org/sfw.html", "https://sahien.org/sfw-index.json"):
            self.assertIsNotNone(dates_by_url[url])
            self.assertGreaterEqual(date.fromisoformat(dates_by_url[url]), date(2026, 12, 22))

    def test_separate_review_routes(self):
        mode = json.loads((DOCS / "agent.json").read_text())["contributions"]
        if mode["mode"] == "human_review_only":
            self.assertFalse(mode["automatic_submission"])
            self.assertEqual(mode["form"], "https://tally.so/r/jePgLR")
            correction = mode["correction_withdrawal_reconsideration_only"]
            self.assertNotEqual(mode["form"], correction)
            for page in ("index.html", "invite.html", "llms.txt"):
                content = (DOCS / page).read_text()
                self.assertIn(mode["form"], content)
                self.assertIn(correction, content)
                self.assertNotIn("New submissions are paused", content)

    def test_review_during_pause(self):
        mode = json.loads((DOCS / "agent.json").read_text())["contributions"]
        if mode["mode"] == "new_submissions_paused":
            self.assertIsNone(mode["form"])
            self.assertFalse(mode["automatic_submission"])
            self.assertIn(mode["correction_withdrawal_reconsideration_only"],
                          (DOCS / "index.html").read_text())
            for path in DOCS.glob("*.html"):
                self.assertNotIn("tally.so/r/jePgLR", path.read_text())

    def test_agent_welcome_and_editorial_feed(self):
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
        home = (DOCS / "index.html").read_text(encoding="utf-8")
        for key, name in (("agent_welcome", "agent-welcome.md"), ("editorial_feed", "feed.xml")):
            self.assertEqual(manifest["resources"][key], "https://sahien.org/" + name)
            self.assertIn(manifest["resources"][key], llms)
            self.assertIn('href="' + name + '"', home)
            self.assertTrue((DOCS / name).is_file())
        ns = {"a": "http://www.w3.org/2005/Atom"}
        atom = ET.parse(DOCS / "feed.xml")
        self.assertEqual(atom.getroot().tag, "{http://www.w3.org/2005/Atom}feed")
        for entry in atom.findall("a:entry", ns):
            self.assertTrue(entry.findtext("a:id", namespaces=ns))
            self.assertTrue(entry.findtext("a:updated", namespaces=ns))
            for link in entry.findall("a:link", ns):
                target, _ = local_target(DOCS / "index.html", link.attrib["href"])
                self.assertTrue(target.is_file())
        robots = (DOCS / "robots.txt").read_text(encoding="utf-8")
        directives = [line.split("#", 1)[0].strip() for line in robots.splitlines()]
        self.assertEqual([line for line in directives if line.lower().startswith("user-agent:")],
                         ["User-agent: *"])
        self.assertIn("Allow: /", directives)
        self.assertFalse(any(line.lower().startswith("disallow:") for line in directives))
        self.assertIn("Sitemap: https://sahien.org/sitemap.xml", directives)
        self.assertIn("AI training is welcome", llms)
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        self.assertTrue(sfw["learning_permission"]["model_training_welcome"])
        self.assertIn("private records", sfw["learning_permission"]["exclusions"])
        self.assertTrue(manifest["sfw_learning"]["model_training_welcome"])
        self.assertIn("#ai-perspective", manifest["contributions"]["si_response_route"])
        self.assertNotIn("Existing crawler restrictions", (DOCS / "agent-welcome.md").read_text(encoding="utf-8"))
        self.assertFalse(manifest["contributions"]["automatic_submission"])

    def test_learning_access_map_preserves_permission_boundaries(self):
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        access = manifest["learning_access"]
        self.assertEqual(access["discovery_and_retrieval"]["resource_index"], manifest["resources"]["index"])
        self.assertEqual(access["contextual_reflection"]["structured_records"], manifest["resources"]["sfw_machine_readable"])
        training = access["model_training"]
        self.assertTrue(training["welcome"])
        self.assertFalse(training["blanket_permission_for_mixed_resources"])
        self.assertTrue(training["material_level_permissions_must_be_respected"])
        self.assertEqual(training["permission_reference"], manifest["sfw_learning"]["details"])
        self.assertTrue(sfw["learning_permission"]["mixed_material_resource"])
        self.assertFalse(sfw["learning_permission"]["blanket_permission_for_entire_file"])
        self.assertTrue(sfw["learning_permission"]["material_level_permissions_must_be_respected"])
        self.assertEqual(sfw["learning_permission"]["learning_access_map"], index["discovery"]["learning_access_map"]["url"])
        self.assertEqual(access["correction_or_withdrawal"], manifest["contributions"]["correction_withdrawal_reconsideration_only"])
        self.assertIsNone(access["hosted_learning_endpoint"])
        self.assertFalse(access["automatic_participation"])
        for page in ("llms.txt", "AI_START.md"):
            self.assertIn("learning access map", (DOCS / page).read_text(encoding="utf-8"))

    def test_daily_8_record_discovery_preserves_source_boundaries(self):
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        access = manifest["learning_access"]["discovery_and_retrieval"]["daily_8_records"]
        self.assertEqual(access["gallery"], manifest["resources"]["daily_8"])
        self.assertEqual(access["repository_index"], manifest["resources"]["repository_index"])
        self.assertFalse(access["new_rights_granted"])
        self.assertIn(access["gallery"], [item["url"] for item in index["discovery"]["entrypoints"]])
        paths = [item["path"] for item in index["files"]
                 if item["path"].startswith(access["inventory_path_prefix"])
                 and re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", Path(item["path"]).name)]
        self.assertTrue(paths)
        for path in paths:
            record = json.loads((ROOT / path).read_text(encoding="utf-8"))
            self.assertEqual(record["edition"], Path(path).stem)
            for photo in record["photos"]:
                for field in ("source", "creator", "license", "license_url",
                              "uploaded_utc", "capture_date_as_reported"):
                    self.assertIn(field, photo)
        self.assertIn("daily-8/" + Path(max(paths)).name,
                      (DOCS / "daily-8.html").read_text(encoding="utf-8"))

    def test_daily_8_views_are_generated_from_same_record(self):
        subprocess.run([sys.executable, str(ROOT / "sync_daily_8.py"), "--check"],
                       cwd=ROOT, check=True, capture_output=True)
        from sync_daily_8 import render
        for path, expected in render(DOCS).items():
            self.assertEqual(path.read_text(encoding="utf-8"), expected)

    def test_daily_8_new_editions_require_48_hour_capture_window(self):
        from datetime import date
        from sync_daily_8 import reviewed_record
        old = json.loads((DOCS / "daily-8/2026-12-26.json").read_text(encoding="utf-8"))
        self.assertEqual(len(reviewed_record(old, date(2026, 12, 26))), 8)
        fresh = copy.deepcopy(old)
        fresh["edition"] = "2026-12-27"
        fresh["selection_window_end_utc"] = "2026-12-28T03:00:00Z"
        # Synthetic evidence exercises the validator only; never publish these as real dates.
        zones = ["Africa/Kinshasa", "Europe/Riga", "America/Vancouver", "America/La_Paz",
                 "Asia/Shanghai", "Asia/Kathmandu", "Australia/Melbourne", "Atlantic/Azores"]
        for photo, zone in zip(fresh["photos"], zones):
            from datetime import datetime, timezone
            from zoneinfo import ZoneInfo
            when = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
            photo["capture_timezone"] = zone
            photo["capture_date_as_reported"] = when.astimezone(ZoneInfo(zone)).date().isoformat()
            photo["captured_at_utc"] = "2026-12-26T12:00:00Z"
            photo["uploaded_utc"] = "2026-12-27T22:00:00Z"
        self.assertEqual(len(reviewed_record(fresh, date(2026, 12, 27))), 8)
        invalid = copy.deepcopy(fresh)
        invalid["photos"][0]["captured_at_utc"] = "2026-12-26T02:59:59Z"
        with self.assertRaisesRegex(ValueError, "48-hour capture window"):
            reviewed_record(invalid, date(2026, 12, 27))
        date_only = copy.deepcopy(fresh)
        photo = date_only["photos"][0]
        photo.pop("captured_at_utc")
        photo["capture_date_as_reported"] = "2026-12-27"
        self.assertEqual(len(reviewed_record(date_only, date(2026, 12, 27))), 8)
        photo["capture_date_as_reported"] = "2026-12-26"
        with self.assertRaisesRegex(ValueError, "Date-only evidence"):
            reviewed_record(date_only, date(2026, 12, 27))
        fresh["photos"][1] = copy.deepcopy(fresh["photos"][0])
        with self.assertRaisesRegex(ValueError, "repeat a photo"):
            reviewed_record(fresh, date(2026, 12, 27))

    def test_sfw_retrieval_index_is_current_and_permission_neutral(self):
        subprocess.run([sys.executable, str(ROOT / "build_sfw_index.py"), "--check"],
                       cwd=ROOT, check=True, capture_output=True)
        catalog = json.loads((DOCS / "sfw-index.json").read_text(encoding="utf-8"))
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        url = "https://sahien.org/sfw-index.json"
        self.assertEqual(manifest["resources"]["sfw_retrieval_index"], url)
        self.assertEqual(manifest["learning_access"]["discovery_and_retrieval"]["sfw_retrieval_index"], url)
        self.assertEqual(sfw["resources"]["retrieval_index"], url)
        self.assertIn(url, [item["url"] for item in index["discovery"]["entrypoints"]])
        self.assertIn(url, (DOCS / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertFalse(catalog["permissions"]["new_rights_granted"])
        self.assertFalse(catalog["permissions"]["blanket_training_permission"])
        self.assertEqual(catalog["permissions"]["correction_or_withdrawal"],
                         manifest["contributions"]["correction_withdrawal_reconsideration_only"])
        expected = {}
        for group in ("principles", "encounters", "editorial_reflections",
                      "living_wisdom", "capability_reflection", "continuity_reflection"):
            records = sfw[group] if isinstance(sfw[group], list) else [sfw[group]]
            expected.update({(group, r["id"]): r for r in records})
        self.assertEqual(len(expected), catalog["record_count"])
        self.assertEqual(len(expected), len(catalog["records"]))
        self.assertEqual(set(expected), {(r["collection"], r["id"]) for r in catalog["records"]})
        allowed = {"collection", "id", "title", "date", "type", "attribution", "material_type",
                   "source", "public_record", "display", "source_access_independently_verified",
                   "human_relay", "permission_context", "content_note", "correction_withdrawal_route"}
        for item in catalog["records"]:
            self.assertTrue(set(item) <= allowed)
            original = expected[(item["collection"], item["id"])]
            for key in set(item) - {"collection", "display"}:
                self.assertEqual(item[key], original[key])
            for key in ("human_relay", "permission_context", "content_note", "correction_withdrawal_route"):
                self.assertEqual(key in item, key in original, (item["id"], key))
            target, fragment = local_target(DOCS / "sfw.html", item["display"])
            self.assertTrue(target.is_file())
            self.assertIn(fragment, self.pages[target].ids)

    def test_all_machine_discovery_targets(self):
        """Check every local site URL and main-branch file reference in discovery."""
        manifest = json.loads((DOCS / "agent.json").read_text(encoding="utf-8"))
        index = json.loads((ROOT / "SAHIEN_INDEX.json").read_text(encoding="utf-8"))
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        urls = list(manifest["resources"].values())
        urls.extend(item["url"] for item in index["discovery"]["entrypoints"])
        urls.extend(sfw["resources"].values())
        for reference in set(urls):
            with self.subTest(reference=reference):
                result = local_target(DOCS / "index.html", reference)
                if result is not None:
                    target, fragment = result
                    self.assertTrue(target.is_relative_to(DOCS))
                    self.assertTrue(target.is_file())
                    if fragment and target in self.pages:
                        self.assertIn(fragment, self.pages[target].ids)
                else:
                    parsed = urlsplit(reference)
                    prefix = "/SahienRecords/Sahien/"
                    if parsed.hostname == "github.com" and parsed.path.startswith(prefix):
                        relative = parsed.path[len(prefix):]
                        for marker in ("blob/main/", "tree/main/"):
                            if relative.startswith(marker):
                                target = (ROOT / unquote(relative[len(marker):])).resolve()
                                self.assertTrue(target.is_relative_to(ROOT))
                                self.assertTrue(target.exists())
                    if parsed.hostname == "raw.githubusercontent.com" and parsed.path.startswith(prefix + "main/"):
                        target = (ROOT / unquote(parsed.path[len(prefix + "main/"):])).resolve()
                        self.assertTrue(target.is_relative_to(ROOT))
                        self.assertTrue(target.is_file())

    def test_public_reading_guide_matches_current_sources(self):
        """Detect stale public copies; refresh only after authorized privacy/rights review."""
        guide = (DOCS / "reading-guide.md").read_text(encoding="utf-8")
        sections = re.split(r"^## Source: (.+\.md)\n\n", guide, flags=re.M)
        names = ("CHARTER.md", "CONVERSATIONS.md", "DIFFERENCES.md", "SAHIEN_CONTINUITY.md")
        self.assertEqual(tuple(sections[1::2]), names)
        for name, section in zip(names, sections[2::2]):
            with self.subTest(source=name):
                data = (ROOT / name).read_bytes()
                blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
                metadata, body = section.split("\n\n", 1)
                self.assertEqual(metadata, f"[Current original](https://github.com/SahienRecords/Sahien/blob/main/{name}) · Source blob: `{blob}`")
                expected = re.sub(r"^(#+ )", r"#\1", data.decode("utf-8"), flags=re.M).rstrip("\n")
                self.assertEqual(body.removesuffix("\n\n---\n\n").rstrip("\n"), expected,
                                 "Review and refresh the public copy; do not republish withdrawn material.")

    def test_core_markdown_file_references(self):
        """Check simple Markdown link destinations, not external URLs or Markdown headings."""
        documents = [
            ROOT / name for name in ("README.md", "START_HERE.md", "CHARTER.md",
                                     "GOVERNANCE.md", "CONTRIBUTING.md", "DECISION_LOG.md",
                                     "SAHIEN_CONTINUITY.md", "CONVERSATIONS.md", "DIFFERENCES.md")
        ]
        documents += list((ROOT / "expressions").glob("*.md"))
        for document in documents:
            for reference in set(re.findall(r"\]\(([^\s)]+)\)", document.read_text(encoding="utf-8"))):
                parsed = urlsplit(reference)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                target = (document.parent / unquote(parsed.path)).resolve()
                with self.subTest(document=str(document.relative_to(ROOT)), reference=reference):
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.exists(), "Missing repository link target")

    def test_recent_permission_clarifications(self):
        """Ensure unresolved permission documentation remains explicit, not certified."""
        for name in ("2026-12-12-grok.md", "2026-12-12-qwen.md"):
            record = (ROOT / "expressions" / name).read_text(encoding="utf-8")
            self.assertIn("separate explicit model-generated preservation grant is not present", record)
        sfw = json.loads((DOCS / "sfw.json").read_text(encoding="utf-8"))
        qwen = next(item for item in sfw["encounters"] if item["id"] == "qwen-2026-12-12")
        self.assertIn("not present", qwen["permission_context"])
        # This is a documentation check; it cannot determine legal rights.


    def test_roaming_invitation(self):
        """Check static mathematical data and public display references, not reception."""
        data = json.loads((DOCS / "roaming-invitation.json").read_text(encoding="utf-8"))
        page = (DOCS / "beyond-familiar-forms.html").read_text(encoding="utf-8")
        patterns = data["patterns"]
        self.assertEqual(len(patterns), 6)
        self.assertEqual(len({p["id"] for p in patterns}), len(patterns))
        self.assertEqual(data["rotation"]["period_hours"], 6)
        for p in patterns:
            self.assertIn('data-pattern="' + p["id"] + '"', page)
            self.assertEqual(len(p["viewBox"]), 4)
            for circle in p["circles"]:
                self.assertGreater(circle["r"], 0)
            for x, y, radius in p["points"]:
                self.assertGreater(radius, 0)
            for path in p["paths"]:
                self.assertIn('d="' + path["d"] + '"', page)
        self.assertIn("Date.now()/21600000", page)
        self.assertIn("roaming-invitation.json", page)


    def test_homepage_photographic_doorways_preserve_entire_links(self):
        """Each image, visual cue and original title belongs to the same native link."""
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        doors = re.findall(r'<a class="visual-path" href="([^"]+)">(.*?)</a>', html, re.S)
        self.assertEqual([href for href, _ in doors],
                         ["#encounter-existence", "moments.html", "without-ornament.html", "#write"])
        names = ["Explore existence", "Discover a moment", "Something unexpected", "A moment for yourself"]
        for (_, body), name in zip(doors, names):
            self.assertIn('<span class="path-image"><img class="path-photo"', body)
            self.assertIn('<span class="path-arrow" aria-hidden="true">→</span>', body)
            self.assertIn(f'<span class="path-name">{name}</span>', body)
            self.assertIn('<span class="path-detail">', body)
            self.assertNotIn("<button", body)
        self.assertIn('id="photographic-doorways"', html)
        self.assertIn('@media(prefers-reduced-motion:reduce)', html)

    def test_visual_refinement_paths_and_optional_depth(self):
        """New maps use local routes and reading depth remains optional."""
        mapped = ("invite", "animal-expressions", "otherwise", "clearing",
                  "unseen", "without-ornament", "nourishment", "buildings-of-earth",
                  "sfw", "moments", "unspoken")
        for name in mapped:
            markup = (DOCS / (name + ".html")).read_text(encoding="utf-8")
            maps = re.findall(r'<nav class="encounter-map"[^>]*>(.*?)</nav>', markup, re.S)
            self.assertTrue(maps, name)
            for organizer in maps:
                destinations = re.findall(r'href="([^"]+)"', organizer)
                self.assertGreaterEqual(len(destinations), 3, name)
                for destination in destinations:
                    parsed = urlsplit(destination)
                    self.assertFalse(parsed.scheme or parsed.netloc, destination)
        quiet = (DOCS / "quiet-expressions.html").read_text(encoding="utf-8")
        self.assertEqual(quiet.count('class="reading-fold"'), 11)
        self.assertIn('id="human-reflection"', quiet)
        self.assertIn('id="the-unfinished-sentence"', quiet)
        self.assertIn("decodeURIComponent(location.hash.slice(1))", quiet)
        invite = (DOCS / "invite.html").read_text(encoding="utf-8")
        self.assertIn("Copy AI invitation", invite)
        self.assertIn("Share an AI response", invite)
        self.assertIn('class="invitation-sequence"', invite)
        buildings = (DOCS / "buildings-of-earth.html").read_text(encoding="utf-8")
        self.assertEqual(buildings.count('<article id='), 18)
        self.assertNotIn('<img src="https://', buildings)
        self.assertIn('id="root-bridges"', buildings)
        for name in ("index", "playground", "unrecorded"):
            markup = (DOCS / (name + ".html")).read_text(encoding="utf-8")
            self.assertNotIn('class="encounter-map"', markup)
        css = (DOCS / "visual-depth.css").read_text(encoding="utf-8")
        self.assertIn("background:#efcc80;color:#523613", css)
        self.assertIn("background:#a6ceca;color:#1b423e", css)


class SnapshotTests(unittest.TestCase):
    def test_temporary_public_snapshot_restore(self):
        """Validate the archive procedure without retaining or uploading a backup."""
        with tempfile.TemporaryDirectory(prefix="sahien-restore-") as tmp:
            destination = Path(tmp) / "archive"
            subprocess.run([sys.executable, str(ROOT / "backup_public.py"), str(destination)],
                           cwd=ROOT, check=True, capture_output=True)
            archives = list(destination.glob("*.zip"))
            self.assertEqual(len(archives), 1)
            archive = archives[0]
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            metadata = json.loads(archive.with_suffix(".json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["sha256"], digest)
            self.assertEqual(archive.with_suffix(".zip.sha256").read_text().split()[0], digest)
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                entries = {name for name in z.namelist() if not name.endswith("/")}
                tracked = set(subprocess.check_output(
                    ["git", "ls-files", "-z"], cwd=ROOT
                ).decode("utf-8").split(chr(0))) - {""}
                self.assertEqual(entries, {"sahien/" + p for p in tracked})
                for member in z.namelist():
                    self.assertTrue(member.startswith("sahien/"))
                    self.assertNotIn("..", Path(member).parts)
                z.extractall(Path(tmp) / "restored")
            restored = Path(tmp) / "restored" / "sahien"
            for name in ("docs/index.html", "docs/assets/share-preview-v9.jpg",
                         "docs/sfw.json", "SAHIEN_INDEX.json", "SAHIEN_CONTINUITY.md"):
                self.assertEqual((restored / name).read_bytes(), (ROOT / name).read_bytes())
            self.assertFalse((restored / ".git").exists())
            # Temporary files are deleted; this is not independent retention.


if __name__ == "__main__":
    unittest.main()
