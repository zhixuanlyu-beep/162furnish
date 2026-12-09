"""Contract checks for the F/G/H offline field-measurement records."""

from html.parser import HTMLParser
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from r04_fgh_records import SCHEMES, outputs


class FieldKeyParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys = []

    def handle_starttag(self, tag, attrs):
        if tag in {"input", "textarea", "select"}:
            attributes = dict(attrs)
            if "data-key" in attributes:
                self.keys.append(attributes["data-key"])


class FghFieldRecordsTest(unittest.TestCase):
    def setUp(self):
        self.generated = outputs([{"id": scheme} for scheme in SCHEMES])

    def test_each_scheme_has_a_complete_record_with_unique_fields(self):
        for scheme in SCHEMES:
            path = f"docs/R04-{scheme}复尺记录.html"
            with self.subTest(scheme=scheme):
                content = self.generated[path]
                parser = FieldKeyParser()
                parser.feed(content)
                self.assertEqual(len(parser.keys), len(set(parser.keys)))
                self.assertGreater(len(parser.keys), 80)
                for key in ("washer-envelope", "west-bath-trial", "east-bath-entry",
                            "balcony-a-trial", "laundry-compare", "gas-property",
                            "gate-gas", "open-conflicts"):
                    self.assertIn(key, parser.keys)
                self.assertIn(f'../drawings/r04-{scheme.lower()}-full.svg', content)
                self.assertIn(f'../drawings/r04-{scheme.lower()}-kitchen.svg', content)
                self.assertIn(f'../drawings/r04-{scheme.lower()}-laundry.svg', content)
                self.assertIn("R04-F-G-H方案对比册.html", content)
                self.assertIn("../tables/r04-fgh-dimensions.csv", content)
                self.assertIn("待现场复尺", content)
                self.assertNotIn("现场实测：通过", content)

    def test_generator_rejects_missing_and_duplicate_schemes(self):
        with self.assertRaises(ValueError):
            outputs([{}])
        with self.assertRaises(ValueError):
            outputs([{"id": "F"}, {"scheme": "f"}])


if __name__ == "__main__":
    unittest.main()
