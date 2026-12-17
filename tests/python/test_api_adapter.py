from __future__ import annotations
import unittest

from ai_re_lab.api_adapter import OpenAICompatibleAdapter


class ApiAdapterTests(unittest.TestCase):
    def test_request_builder_does_not_call_network_or_include_key(self):
        adapter = OpenAICompatibleAdapter("https://example.invalid/v1", "example-model")
        request = adapter.build_request("test prompt", temperature=0)
        self.assertEqual(request["model"], "example-model")
        self.assertEqual(request["messages"][0]["content"], "test prompt")
        self.assertNotIn("api_key", request)
        self.assertEqual(request["response_format"]["type"], "json_object")


if __name__ == "__main__":
    unittest.main()
