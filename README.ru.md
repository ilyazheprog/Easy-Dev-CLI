[English](README.md) · **Русский**

# Easy Dev CLI

[![CI](https://github.com/ilyazheprog/Easy-Dev-CLI/actions/workflows/ci.yml/badge.svg)](https://github.com/ilyazheprog/Easy-Dev-CLI/actions/workflows/ci.yml)

Экспериментальная утилита на Python для работы с кодом в терминале. Можно попросить модель объяснить файл, предложить правки или написать тесты. Ответ выводится по мере генерации. В запрос можно добавить выбранные файлы.

## Запуск без ключа

Понадобятся Python 3.12 и uv. Справку и тесты можно запустить без обращения к модели.

```sh
git clone https://github.com/ilyazheprog/Easy-Dev-CLI.git
cd Easy-Dev-CLI
uv sync --frozen --no-dev
uv run --frozen --no-dev easy-dev-cli code --help
uv run --frozen --no-dev python -m unittest discover -s tests -p 'check_*.py'
```

## Настройка проекта

Активируйте окружение командой `. .venv/bin/activate` в Linux и macOS или `.venv\Scripts\Activate.ps1` в PowerShell.

Работайте в доверенном каталоге. Утилита ищет `.easy-dev/config.json` в текущем каталоге и выше по дереву, затем обращается к настройкам в домашнем каталоге. Перед запросом проверьте адрес сервера. Провайдер получит текст запроса и содержимое выбранных файлов.

```sh
easy-dev-cli config init
easy-dev-cli config add-ai example --type api-based --url https://example.invalid/v1/chat/completions --model-name model-id --api-key-env EASY_DEV_API_KEY
easy-dev-cli config set-default example
easy-dev-cli config list-ai
```

Подставьте адрес API и идентификатор модели провайдера с поддержкой формата OpenAI Chat Completions. Задайте ключ через переменную окружения `EASY_DEV_API_KEY`. Не включайте в запросы секреты и данные клиентов. Провайдер может брать плату за запросы.

## Пример работы с файлом

```sh
easy-dev-cli code code "Напиши функцию нормализации пробелов" --lang python --output normalize.py
easy-dev-cli code explain normalize.py
easy-dev-cli code test normalize.py --framework unittest --output test_normalize.py
easy-dev-cli code refactor normalize.py "Добавь аннотации типов" --output proposed.py
```

Первое слово `code` выбирает группу команд, второе запускает генерацию. Подтвердите сохранение перед переходом к следующему шагу. Для рефакторинга указывайте новый выходной файл, иначе исходный файл может быть перезаписан. Проверьте код перед запуском.

## Как устроен проект

- [Команды](easydev/commands/code_commands.py) отвечают за генерацию, рефакторинг, ревью, отладку, объяснение кода, тесты и документацию.
- [Провайдер](easydev/ai_providers/openai.py) поддерживает потоковые и обычные ответы. Интерактивный чат и отдельные адаптеры локальных моделей пока в разработке.
- [Тесты](tests/check_cli.py) имитируют потоковый ответ, проверяют запись файлов и изоляцию настроек проекта.

[Лицензия MIT](LICENSE) · [Подробное руководство](docs/quick_start.md)
