**English** · [Русский](README.ru.md)

# Easy Dev CLI

[![CI](https://github.com/ilyazheprog/Easy-Dev-CLI/actions/workflows/ci.yml/badge.svg)](https://github.com/ilyazheprog/Easy-Dev-CLI/actions/workflows/ci.yml)

An experimental Python command-line tool for working on one file at a time. Ask for an explanation, stream a proposed change or generate tests and inspect them before saving. Prompts can include selected files. Terminal messages are in Russian.

## Try it offline

From a clean checkout with Python 3.12 and uv, explore the commands and run the regression tests. No API key is needed for these steps.

```sh
git clone https://github.com/ilyazheprog/Easy-Dev-CLI.git
cd Easy-Dev-CLI
uv sync --frozen --no-dev
uv run --frozen --no-dev easy-dev-cli code --help
uv run --frozen --no-dev python -m unittest discover -s tests -p 'check_*.py'
```

## Configure one project

Activate the environment in your shell. On Linux and macOS, run `. .venv/bin/activate`. In PowerShell, run `.venv\Scripts\Activate.ps1`.

Use a trusted project directory. The CLI looks for `.easy-dev/config.json` in the current directory and its parents before using the global settings in your home directory. Check the endpoint before making a request. The provider receives your prompt and any files you select.

```sh
easy-dev-cli config init
easy-dev-cli config add-ai example --type api-based --url https://example.invalid/v1/chat/completions --model-name model-id --api-key-env EASY_DEV_API_KEY
easy-dev-cli config set-default example
easy-dev-cli config list-ai
```

Replace the example URL and model ID with values from a provider that supports the OpenAI Chat Completions format. Set `EASY_DEV_API_KEY` privately in your shell. Keep secrets and customer data out of prompts and files. Model calls may incur charges.

## Work on a sample file

```sh
easy-dev-cli code code "Write a Python function that normalizes whitespace" --lang python --output normalize.py
easy-dev-cli code explain normalize.py
easy-dev-cli code test normalize.py --framework unittest --output test_normalize.py
easy-dev-cli code refactor normalize.py "Add type annotations" --output proposed.py
```

The first `code` selects the command group. The second selects generation. Confirm the save before using the generated file. Choose a new output path for refactoring, since omitting it can overwrite the input. Review generated code before running it.

## Implementation

- [Commands](easydev/commands/code_commands.py) handle generation, refactoring, review, debugging, explanations, tests and documentation.
- [Provider](easydev/ai_providers/openai.py) supports streamed and non-streamed API responses. The interactive shell and native local model adapters are unfinished.
- [Tests](tests/check_cli.py) simulate streaming and check the files written by both commands. The tests also check configuration isolation.

[MIT license](LICENSE) · [Russian usage guide](docs/quick_start.md)
