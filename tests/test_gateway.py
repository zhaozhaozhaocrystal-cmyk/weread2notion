import unittest
from unittest.mock import Mock, patch

from weread2notion.cli import WEREAD_SKILL_VERSION, WeReadGatewayClient


class WeReadGatewayClientUpgradeInfoTests(unittest.TestCase):
    def setUp(self):
        self.client = WeReadGatewayClient("test-api-key")
        self.response = Mock()
        self.response.raise_for_status.return_value = None

    @patch("weread2notion.cli.requests.Session")
    def test_upgrade_info_does_not_retry_successful_request(self, session_class):
        session = session_class.return_value
        session.post.return_value = self.response
        self.response.json.return_value = {
            "errcode": 0,
            "data": {"items": []},
            "upgrade_info": {"message": "A newer Skill version is available"},
        }
        client = WeReadGatewayClient("test-api-key")

        with self.assertLogs(level="WARNING") as captured:
            result = client.request("/test/endpoint")

        self.assertEqual(result["errcode"], 0)
        session.post.assert_called_once()
        self.assertIn("当前请求已正常处理", captured.output[0])
        self.assertIn("A newer Skill version is available", captured.output[0])
        payload = session.post.call_args.kwargs["json"]
        self.assertEqual(payload["skill_version"], WEREAD_SKILL_VERSION)

    @patch("weread2notion.cli.requests.Session")
    def test_successful_request_without_upgrade_info_is_unchanged(self, session_class):
        session = session_class.return_value
        session.post.return_value = self.response
        self.response.json.return_value = {"errcode": 0, "data": {"items": [1]}}
        client = WeReadGatewayClient("test-api-key")

        result = client.request("/test/endpoint")

        self.assertEqual(result, {"errcode": 0, "data": {"items": [1]}})
        session.post.assert_called_once()

    @patch("retrying.time.sleep", return_value=None)
    @patch("weread2notion.cli.requests.Session")
    def test_nonzero_errcode_still_raises(self, session_class, _sleep):
        session = session_class.return_value
        session.post.return_value = self.response
        self.response.json.return_value = {
            "errcode": 123,
            "errmsg": "request failed",
            "upgrade_info": {"message": "upgrade available"},
        }
        client = WeReadGatewayClient("test-api-key")

        with self.assertRaisesRegex(Exception, "errcode=123"):
            client.request("/test/endpoint")

        self.assertEqual(session.post.call_count, 3)


if __name__ == "__main__":
    unittest.main()
