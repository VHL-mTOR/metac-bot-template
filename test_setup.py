"""Offline checks for the default command, credential handling and posting gates."""
import contextlib
import io
import os
import runpy
import sys
import unittest
from unittest.mock import patch, Mock

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
import practice
from forecasting_tools import ForecastBot, GeneralLlm


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.capture = io.StringIO()
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(self.capture))
        stack.enter_context(contextlib.redirect_stderr(self.capture))
        stack.enter_context(patch.dict(os.environ, {
            "METACULUS_TOKEN": "example-bot-credential",
            "OPENROUTER_API_KEY": "example-model-credential",
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
        }))
        self.get = stack.enter_context(patch("practice.requests.get"))
        self.get.return_value.status_code = 200
        self.get.return_value.json.return_value = {"id": 42, "is_bot": True}
        self.model = stack.enter_context(patch.object(GeneralLlm, "invoke"))
        self.forecast = stack.enter_context(patch.object(ForecastBot, "forecast_on_tournament"))
        self.post = stack.enter_context(patch("requests.post"))

    def tearDown(self):
        self.model.assert_not_called()
        self.forecast.assert_not_called()
        self.post.assert_not_called()
        for secret in ("example-bot-credential", "example-model-credential"):
            self.assertNotIn(secret, self.capture.getvalue())

    def cli(self, *args, script="main"):
        with patch.object(sys, "argv", [script, *args]), self.assertRaises(SystemExit) as stop:
            runpy.run_module(script, run_name="__main__")
        return stop.exception.code

    def test_manual_check_only_validates_token(self):
        with patch.object(practice, "practice_questions", return_value=[Mock(question_type="binary", id_of_post=1)]):
            self.assertEqual(self.cli("--mode", "test_questions"), 0)
        self.get.assert_called_once()
        self.assertEqual(self.get.call_args.args[0], "https://www.metaculus.com/api/users/me/")
        self.assertFalse(self.get.call_args.kwargs["allow_redirects"])
        self.assertIn("accepted the token", self.capture.getvalue())

    def test_no_credentials_sent_for_public_questions(self):
        self.get.return_value.json.return_value = {"results": []}
        with self.assertRaises(SystemExit):
            practice.practice_questions()
        self.assertNotIn("headers", self.get.call_args.kwargs)
        self.assertEqual(self.get.call_args.kwargs["params"]["tournaments"], "bot-testing-area")

    def test_missing_github_secret_fails(self):
        os.environ["METACULUS_TOKEN"] = "REPLACE_ME"
        with self.assertRaises(SystemExit):
            practice.verify_token()
        self.get.assert_not_called()

    def test_bad_token_and_human_account_fail(self):
        for status, is_bot in [(403, True), (200, False)]:
            self.get.return_value.status_code = status
            self.get.return_value.json.return_value = {"id": 42, "is_bot": is_bot}
            with self.assertRaises(SystemExit):
                practice.verify_token()

    def test_schedules_and_posting_blocked(self):
        os.environ["GITHUB_EVENT_NAME"] = "schedule"
        for args in [(), ("--mode", "tournament"), ("--mode", "metaculus_cup"), ("--publish",)]:
            self.assertNotEqual(self.cli(*args), 0)
        self.assertNotEqual(self.cli(script="main_with_no_framework"), 0)
        self.get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
