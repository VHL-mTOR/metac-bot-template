"""One private binary forecast using the Mac's on-device model. No service keys required."""
import argparse
import asyncio
import json
import logging
import os
import subprocess
import tempfile
from pathlib import Path
import requests

# This preview never needs credentials, including keys set in a local .env file.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
for name in ("METACULUS_TOKEN", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"):
    os.environ.pop(name, None)

logging.getLogger("forecasting_tools.helpers.metaculus_client").setLevel(logging.ERROR)
from main import BinaryQuestion, FallTemplateBot2026, ReasonedPrediction
from practice import BASE


class LocalPreview(FallTemplateBot2026):
    executable: Path
    rationale: str

    @classmethod
    def _llm_config_defaults(cls):
        return {"researcher": "no_research"}

    async def _binary_prompt_to_forecast(self, question, prompt):
        # Keep the template's question and prompt, replacing both remote model calls.
        output = subprocess.run(
            [self.executable], input=prompt, text=True, stdout=subprocess.PIPE,
            check=True, timeout=120,
        )
        result = json.loads(output.stdout)
        pct = result["percent"]
        if type(pct) is not int or not 1 <= pct <= 99:
            raise ValueError("The local probability is out of range.")
        self.rationale = result["explanation"]
        return ReasonedPrediction(prediction_value=pct / 100, reasoning=self.rationale)


async def preview(post_id: int):
    print("Private practice  ·  Apple on-device model  ·  No submissions", flush=True)
    # Public, unauthenticated GET. Do not include crowd forecasts in the prompt.
    response = requests.get(f"{BASE}/posts/{post_id}/", params={"with_cp": "false"}, timeout=30)
    response.raise_for_status()
    post = response.json()
    if (post.get("question") or {}).get("type") != "binary":
        raise SystemExit("Choose a standalone binary Metaculus question.")
    if post.get("status") != "open":
        print("This example has closed. The run is a demonstration only.")
    question = BinaryQuestion.from_metaculus_api_json(post)
    print(f"\n{question.question_text}\n{question.page_url}\n", flush=True)
    bot = LocalPreview(
        enable_summarize_research=False,
        publish_reports_to_metaculus=False,
        extra_metadata_in_explanation=True,
    )
    with tempfile.TemporaryDirectory() as directory:
        bot.executable = Path(directory) / "preview"
        source = Path(__file__).with_suffix(".swift")
        subprocess.run(["/usr/bin/swiftc", "-parse-as-library", source, "-o", bot.executable],
                       check=True, timeout=180)
        report = await bot.forecast_question(question)
    print(f"Estimated chance of Yes   {report.prediction:.0%}\n")
    print(bot.rationale)
    print("\nPractice only. Uses question background without live news. Nothing was submitted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--post", type=int, default=46932, help="Public binary Metaculus post ID")
    args = parser.parse_args()
    logging.getLogger("forecasting_tools").setLevel(logging.CRITICAL)
    try:
        asyncio.run(preview(args.post))
    except requests.RequestException:
        raise SystemExit("Could not load this public post. Check the post ID and connection.") from None
    except (ExceptionGroup, subprocess.SubprocessError):
        raise SystemExit("No local forecast was produced. No online model was used.") from None
