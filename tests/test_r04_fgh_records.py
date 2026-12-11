"""Contract checks for the H offline field-measurement record."""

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
                self.assertIn("R04-H方案册.html", content)
                self.assertIn("../tables/r04-h-dimensions.csv", content)
                self.assertIn("待现场复尺", content)
                self.assertNotIn("现场实测：通过", content)

    def test_generator_rejects_missing_and_duplicate_schemes(self):
        with self.assertRaises(ValueError):
            outputs([{}])
        with self.assertRaises(ValueError):
            outputs([{"id": "H"}, {"scheme": "h"}])

    def test_h_record_keeps_legacy_fields_and_adds_east_bath_checks(self):
        content = self.generated["docs/R04-H复尺记录.html"]
        parser = FieldKeyParser()
        parser.feed(content)
        for key in ("washer-envelope", "west-bath-size", "west-bath-entry",
                    "west-bath-door", "west-bath-services", "west-bath-trial",
                    "balcony-a-use", "balcony-a-door", "balcony-a-size",
                    "balcony-a-services", "balcony-a-trial"):
            self.assertIn(key, parser.keys)
        for key in ("washer-width", "washer-depth", "east-bath-position",
                    "east-bath-door-sweep", "east-bath-open", "east-bath-route",
                    "east-bath-depth-turn", "east-bath-handles", "east-bath-maintenance"):
            self.assertIn(key, parser.keys)
        for text in ("600 × 720 mm", "机门朝西", "东卫东南侧",
                     "D11 → D09 → E01 → D08", "东卫洗衣机落位与搬入小图",
                     "H 东卫当前落位与搬入", "旧版草稿字段",
                     "连续净宽图面结果为 950 mm", "1190 × 700 mm",
                     "../drawings/r04-h-study.svg", "靠门工位起身收椅", "650 mm 连续试走",
                     "比 600 mm 机身宽度多 25 mm"):
            self.assertIn(text, content)
        for key in ("west-utility-size", "west-utility-bays", "study-d03-clear", "study-dual-tucked",
                    "study-storage-gap", "study-former-services", "dining-sideboard", "east-passage-clear"):
            self.assertIn(key, parser.keys)

    def test_retired_scheme_records_are_not_generated_or_linked(self):
        content = self.generated["docs/R04-H复尺记录.html"]
        for scheme in ("F", "G"):
            with self.assertRaises(ValueError):
                outputs([{"id": scheme}])
        self.assertNotIn("r04-f-original.svg", content)
        self.assertNotIn("方案对照", content)


if __name__ == "__main__":
    unittest.main()
