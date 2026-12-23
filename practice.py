"""Read-only access to the public Bot Testing Area and an optional token check."""
import os
from collections import Counter

import requests
from forecasting_tools import DataOrganizer, MetaculusClient, MetaculusQuestion

from bot_helpers import _is_real_env

BASE = "https://www.metaculus.com/api"
AREA = "bot-testing-area"


def practice_questions() -> list[MetaculusQuestion]:
    # Fetch only public questions. No account credentials, forecasts or crowd estimates.
    response = requests.get(
        f"{BASE}/posts/",
        params={"tournaments": AREA, "statuses": "open", "limit": 100, "with_cp": "false"},
        timeout=30,
    )
    response.raise_for_status()
    questions = []
    for post in response.json()["results"]:
        if post["status"] != "open" or post["projects"]["default_project"]["slug"] != AREA:
            continue
        if "group_of_questions" in post:
            questions.extend(MetaculusClient._unpack_group_question(post))
        elif post.get("question"):
            questions.append(DataOrganizer.get_question_from_post_json(post))
    if not questions:
        raise SystemExit("No open practice questions were found. Try again later.")
    return questions


def verify_token() -> None:
    if not _is_real_env("METACULUS_TOKEN"):
        message = "METACULUS_TOKEN is missing. Only public access was checked."
        if os.getenv("GITHUB_ACTIONS") == "true":
            raise SystemExit(message)
        print(message)
        return
    # Never log response bodies or account details, even for an invalid key.
    try:
        token = os.environ["METACULUS_TOKEN"].strip()
        response = requests.get(
            f"{BASE}/users/me/",
            headers={"Authorization": f"Token {token}"},
            allow_redirects=False,
            timeout=20,
        )
        if response.status_code != 200 or not response.json().get("id"):
            raise SystemExit(f"Metaculus account check failed (HTTP {response.status_code}). Check the bot token.")
        if response.json().get("is_bot") is False:
            raise SystemExit("This token identifies a human account. Use the forecasting bot's token.")
    except (requests.RequestException, ValueError, AttributeError):
        raise SystemExit("Could not verify the bot token. Check its format and the connection.") from None
    print("Metaculus accepted the token.")


def check_setup() -> None:
    print("Read-only check · No model calls or submissions")
    questions = practice_questions()
    counts = Counter(q.question_type for q in questions)
    print(f"Loaded {len(questions)} practice questions across {len({q.id_of_post for q in questions})} posts.")
    print(", ".join(f"{count} {kind}" for kind, count in sorted(counts.items())))
    verify_token()
    if os.getenv("GITHUB_ACTIONS") == "true":
        print("Read-only setup check passed. No forecasts submitted.")
    elif _is_real_env("OPENROUTER_API_KEY"):
        print("OpenRouter key present but unused.")
    else:
        print("No OpenRouter key. Local preview works without one.")
