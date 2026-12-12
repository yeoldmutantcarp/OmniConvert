import json
import tempfile
import unittest
from pathlib import Path

from app import ALL_FORMATS, FORMAT_GROUPS, convert_data, convert_with_engine, extension, safe_filename


class ConversionDataTests(unittest.TestCase):
    def convert_text(self, source_text, src_ext, dst_ext):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / ("source." + src_ext)
            output = root / ("output." + dst_ext)
            source.write_text(source_text, encoding="utf-8")
            handled = convert_data(source, output, src_ext, dst_ext)
            self.assertTrue(handled, f"{src_ext} -> {dst_ext} was not handled")
            self.assertTrue(output.is_file())
            return output.read_text(encoding="utf-8")

    def test_format_catalogue_count(self):
        self.assertEqual(len(FORMAT_GROUPS), 11)
        self.assertEqual(len(ALL_FORMATS), 354)

    def test_json_to_yaml(self):
        result = self.convert_text('{"name":"OmniConvert","enabled":true}', "json", "yaml")
        self.assertIn("name: OmniConvert", result)
        self.assertIn("enabled: true", result)

    def test_yaml_to_json(self):
        result = self.convert_text("name: OmniConvert\nenabled: true\n", "yaml", "json")
        self.assertEqual(json.loads(result), {"name": "OmniConvert", "enabled": True})

    def test_csv_to_json(self):
        result = self.convert_text("name,count\nalpha,2\nbeta,3\n", "csv", "json")
        self.assertEqual(json.loads(result), [{"name": "alpha", "count": "2"}, {"name": "beta", "count": "3"}])

    def test_csv_quoted_values(self):
        result = self.convert_text('name,note\nalpha,"one, two"\nbeta,"a ""quote"""\n', "csv", "json")
        parsed = json.loads(result)
        self.assertEqual(parsed[0]["note"], "one, two")
        self.assertEqual(parsed[1]["note"], 'a "quote"')

    def test_json_to_csv(self):
        result = self.convert_text('[{"name":"alpha","count":2},{"name":"beta","count":3}]', "json", "csv")
        self.assertIn("name,count", result.splitlines()[0])
        self.assertEqual(len(result.splitlines()), 3)

    def test_jsonl_to_json(self):
        result = self.convert_text('{"name":"alpha"}\n{"name":"beta"}\n', "jsonl", "json")
        self.assertEqual(json.loads(result), [{"name": "alpha"}, {"name": "beta"}])

    def test_ndjson_to_json(self):
        result = self.convert_text('{"ok":true}\n{"ok":false}\n', "ndjson", "json")
        self.assertEqual(json.loads(result), [{"ok": True}, {"ok": False}])

    def test_xml_to_json_plain_text_and_repeated_nodes(self):
        result = self.convert_text("<items><item>A</item><item>B</item></items>", "xml", "json")
        parsed = json.loads(result)
        self.assertEqual(parsed["items"]["item"], ["A", "B"])

    def test_xml_attributes_and_text(self):
        result = self.convert_text('<item id="7">hello</item>', "xml", "json")
        self.assertEqual(json.loads(result), {"item": {"@id": "7", "#text": "hello"}})

    def test_html_to_text_removes_markup(self):
        result = self.convert_text("<html><style>.x{}</style><body><h1>Hello</h1></body></html>", "html", "txt")
        self.assertIn("Hello", result)
        self.assertNotIn("<h1>", result)
        self.assertNotIn(".x", result)

    def test_same_extension_copies_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.txt"
            output = root / "copy.txt"
            source.write_text("keep this text", encoding="utf-8")
            self.assertTrue(convert_data(source, output, "txt", "txt"))
            self.assertEqual(output.read_text(encoding="utf-8"), "keep this text")

    def test_same_extension_copies_binary_without_external_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.png"
            output_dir = root / "out"
            output_dir.mkdir()
            payload = b"not-decoded-binary-data"
            source.write_bytes(payload)
            result = convert_with_engine(source, output_dir, "png", "png")
            self.assertEqual(result.read_bytes(), payload)

    def test_filename_and_extension_helpers(self):
        self.assertEqual(safe_filename("../../some file.txt"), "some file.txt")
        self.assertEqual(safe_filename("C:\\Users\\Example\\photo.png"), "photo.png")
        self.assertEqual(extension("PICTURE.PNG"), "png")


if __name__ == "__main__":
    unittest.main()
