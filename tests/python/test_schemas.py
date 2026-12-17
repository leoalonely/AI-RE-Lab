from __future__ import annotations
import json
from pathlib import Path
import unittest

from ai_re_lab.util import ROOT


class SchemaDocumentTests(unittest.TestCase):
    def test_all_schema_documents_are_json_schema(self):
        schemas = list((ROOT / "schemas").glob("*.json"))
        self.assertGreaterEqual(len(schemas), 6)
        for schema in schemas:
            data = json.loads(schema.read_text(encoding="utf-8"))
            self.assertEqual(data["$schema"], "https://json-schema.org/draft/2020-12/schema", schema.name)
            self.assertEqual(data["type"], "object", schema.name)


if __name__ == "__main__":
    unittest.main()
