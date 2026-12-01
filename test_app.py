import os
import unittest
from unittest.mock import patch

import app as translation_app


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.ok = status_code < 400

    def json(self):
        return self.payload


class TranslationRouteTests(unittest.TestCase):
    def setUp(self):
        translation_app.app.config["TESTING"] = True
        self.client = translation_app.app.test_client()

    @patch("app.requests.post")
    def test_translation_is_sent_to_libretranslate(self, post):
        post.return_value = FakeResponse({"translatedText": "Hola"})

        with patch.dict(os.environ, {"LIBRETRANSLATE_API_KEY": "test-key"}):
            response = self.client.post(
                "/api/translate",
                json={"text": "Hello", "source": "en", "target": "es"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"translatedText": "Hola"})
        self.assertEqual(post.call_args.kwargs["json"]["q"], "Hello")
        self.assertEqual(post.call_args.kwargs["json"]["source"], "en")
        self.assertEqual(post.call_args.kwargs["json"]["target"], "es")
        self.assertEqual(post.call_args.kwargs["json"]["format"], "text")
        self.assertEqual(post.call_args.kwargs["json"]["api_key"], "test-key")

    def test_empty_text_is_rejected_without_calling_api(self):
        with patch("app.requests.post") as post:
            response = self.client.post(
                "/api/translate",
                json={"text": "  ", "source": "en", "target": "es"},
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Enter some text", response.get_json()["error"])
        post.assert_not_called()

    @patch("app.requests.get")
    def test_languages_are_read_from_configured_server(self, get):
        get.return_value = FakeResponse([
            {"code": "en", "name": "English", "targets": ["ta"]},
            {"code": "ta", "name": "Tamil", "targets": ["en"]},
        ])

        response = self.client.get("/api/languages")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["languages"][1]["code"], "ta")
        get.assert_called_once()

    @patch("app.requests.post")
    def test_server_specific_language_code_is_forwarded_to_api(self, post):
        post.return_value = FakeResponse({"error": "Unsupported language pair."}, status_code=400)

        response = self.client.post(
            "/api/translate",
            json={"text": "வணக்கம்", "source": "ta", "target": "en"},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(post.call_args.kwargs["json"]["source"], "ta")
        self.assertIn("does not support this language", response.get_json()["error"])

    @patch("app.requests.post")
    def test_missing_api_key_has_actionable_error(self, post):
        post.return_value = FakeResponse(
            {"error": "Visit https://portal.libretranslate.com to get an API key"},
            status_code=400,
        )

        with patch.dict(os.environ, {"LIBRETRANSLATE_API_KEY": ""}):
            response = self.client.post(
                "/api/translate",
                json={"text": "hi", "source": "en", "target": "ja"},
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("LIBRETRANSLATE_API_KEY", response.get_json()["error"])

    @patch("app.requests.post")
    def test_invalid_api_key_has_actionable_error(self, post):
        post.return_value = FakeResponse({"error": "Invalid API key"}, status_code=403)

        with patch.dict(os.environ, {"LIBRETRANSLATE_API_KEY": "invalid-test-key"}):
            response = self.client.post(
                "/api/translate",
                json={"text": "hi", "source": "en", "target": "ja"},
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("rejected the configured API key", response.get_json()["error"])

    @patch("app.requests.post", side_effect=translation_app.requests.Timeout)
    def test_timeout_returns_clear_error(self, post):
        response = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source": "en", "target": "es"},
        )

        self.assertEqual(response.status_code, 504)
        self.assertIn("too long", response.get_json()["error"])
        post.assert_called_once()


if __name__ == "__main__":
    unittest.main()
