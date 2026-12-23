# Metaculus forecasting bot

This fork of the [official Metaculus template](https://github.com/Metaculus/metac-bot-template) starts in **read-only mode**. Running the default command or the GitHub **Test Bot** workflow checks the setup without using model credits or submitting forecasts. The separate Mac preview can generate a practice forecast on the device.

## Try it on a Mac

If the project already has a `.venv` folder, double-click **Preview.command** in Finder. The preview reads one public [Metaculus Cup example](https://www.metaculus.com/questions/46932/) and prints a probability and explanation. It uses the question background without live news. It ignores API keys, has no cloud fallback, and never posts a result.

For a fresh checkout, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run `uv sync --locked --no-dev --python 3.12` in this directory. The preview also needs macOS 26 or newer, Apple Intelligence enabled, and the Swift command line tools. The read-only check works without Apple Intelligence.

| To do this | Run in the project directory |
| --- | --- |
| Check practice questions and any configured Metaculus token | `.venv/bin/python main.py` |
| Preview the example with the on-device model | `./Preview.command` |
| Try a different public binary question | `.venv/bin/python preview.py --post 46082` |
| Run offline tests | `.venv/bin/python -m unittest -v test_setup` |

The number after `--post` is the post ID in a Metaculus question URL. The local model may decline some topics. Closed examples are demonstrations only.

## Connect the bot to GitHub

1. Sign in to a regular Metaculus account. Under [My Forecasting Bots](https://www.metaculus.com/accounts/settings/bots/), select **Create Bot**. The first bot is the primary bot.
2. In the fork, go to **Settings → Secrets and variables → Actions → New repository secret**. Save the bot token as `METACULUS_TOKEN`. Keep keys out of code, chat, issues and screenshots.
3. Complete the required first section of the [participation form](https://forms.gle/aQdYMq9Pisrf1v7d8) before participating. The same form takes applications for sponsored OpenRouter credits when applications are open. If approved, save the issued key as `OPENROUTER_API_KEY`. Neither the preview nor the setup check requires an OpenRouter key.
4. Keep the scheduled workflows disabled. When the manual **Test Bot** workflow is available on this fork, run it on `main`. It checks the bot token and loads open questions in the [Bot Testing Area](https://www.metaculus.com/tournament/bot-testing-area/). Only the bot token is passed to the account check. The workflow has no model keys or publication step.

Local authentication is optional. Use a private, untracked `.env` with only the keys you need. Do not commit it. The local preview does not need this file.

## Before live use

Both Python entry points require an explicit `--allow-model-usage` flag for external model or search requests. These requests may consume credits even when publication is off. Publication also requires `--publish`. The default target is the testing area. The main script supports `--mode tournament` for the seasonal event plus MiniBench, and `--mode metaculus_cup` for the Cup.

The included forecasting workflows lack those flags. They cannot publish or call paid models from this version. Enabling a schedule alone will not start forecasting. Review funding, current tournament IDs, applicable rules, model selection and posting permissions before changing a workflow. The locked template targets Fall 2026. After a published run, switch to your bot account on Metaculus to view forecasts and private comments.

[Current bot maker guide](https://www.metaculus.com/notebooks/38928/bot-tournament-resources-page/) · [Original video](https://www.loom.com/share/fc3c1a643b984a15b510647d8f760685) · [Upstream documentation](https://github.com/Metaculus/metac-bot-template/blob/main/README.md) · [Optional integrations](integrations/README.md)
