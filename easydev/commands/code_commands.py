"""Команды для работы с кодом."""

import click
import os
import time
from typing import Optional, List
from ..config_manager import ConfigManager
from ..ai_providers.openai import OpenAIProvider
from ..utils.file_utils import (
    read_file_content,
    write_file_content,
    extract_code_from_response,
)
from ..utils.code_context import CodeContext, create_completion_prompt
from ..utils.file_watcher import LiveCodeAssistant
from ..utils.response_utils import (
    is_response_incomplete,
    create_continuation_prompt,
    merge_continued_response,
)
from ..prompts import get_role_prompt


def get_ai_provider(config_manager: ConfigManager, ai_name: Optional[str] = None, role: Optional[str] = None):
    """Получение провайдера ИИ.

    Args:
        config_manager: Менеджер конфигурации
        ai_name: Имя ИИ-модели (если None, используется модель по умолчанию)
        role: Роль для специализированного поведения (autocomplete, refactor, review, etc.)

    Returns:
        Провайдер ИИ

    Raises:
        click.ClickException: Если ИИ-модель не найдена или не настроена
    """
    if ai_name:
        model_config = config_manager.get_ai_model(ai_name)
        if not model_config:
            raise click.ClickException(f"ИИ-модель '{ai_name}' не найдена")
    else:
        model_config = config_manager.get_default_ai()
        if not model_config:
            raise click.ClickException(
                "Не установлена ИИ-модель по умолчанию. Используйте 'easy-dev-cli config set-default <name>'"
            )

    # Пока поддерживаем только OpenAI
    if model_config.type == "api-based":
        api_key = config_manager.get_api_key(model_config)
        if not api_key:
            raise click.ClickException(
                f"API ключ не найден. Укажите --api-key или --api-key-env при добавлении модели"
            )

        return OpenAIProvider(model_config.__dict__, api_key, role)
    else:
        raise click.ClickException(
            f"Тип ИИ '{model_config.type}' пока не поддерживается"
        )


@click.group()
def code_group():
    """Команды для работы с кодом."""
    pass


@code_group.command()
@click.argument("prompt")
@click.option("--lang", "--language", help="Язык программирования")
@click.option(
    "--context", multiple=True, help="Файлы для использования в качестве контекста"
)
@click.option("--output", help="Файл для сохранения результата")
@click.option("--ai", help="Имя ИИ-модели для использования")
@click.option("--force", is_flag=True, help="Пропустить подтверждения")
@click.option("--no-stream", is_flag=True, help="Отключить потоковый вывод")
@click.option(
    "--auto-continue",
    is_flag=True,
    help="Автоматически продолжать генерацию без вопросов",
)
def code(
    prompt: str,
    lang: Optional[str],
    context: List[str],
    output: Optional[str],
    ai: Optional[str],
    force: bool,
    no_stream: bool,
    auto_continue: bool,
):
    """Генерация кода на основе текстового запроса."""

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai)

        # Подготовка контекста
        context_content = []
        for file_path in context:
            if os.path.exists(file_path):
                try:
                    content = read_file_content(file_path)
                    context_content.append(f"Файл {file_path}:\n```\n{content}\n```")
                except Exception as e:
                    click.echo(f"⚠️  Ошибка чтения файла {file_path}: {e}", err=True)
            else:
                click.echo(f"⚠️  Файл {file_path} не найден", err=True)

        # Формирование полного промпта
        full_prompt = prompt
        if context_content:
            full_prompt = f"Контекст:\n\n{''.join(context_content)}\n\nЗадача: {prompt}"

        click.echo("🤖 Генерирую код...")

        # Генерация кода
        # По умолчанию используем потоковый режим, если не отключен явно
        use_streaming = not no_stream and hasattr(provider, "generate_text_stream")

        if use_streaming:
            # Потоковый режим
            import asyncio
            from rich.console import Console
            from rich.live import Live
            from rich.text import Text

            console = Console()

            async def stream_generation():
                full_content = ""
                text = Text()
                max_attempts = 3  # Максимум попыток продолжения
                attempt = 0

                while attempt < max_attempts:
                    attempt += 1
                    current_prompt = (
                        full_prompt
                        if attempt == 1
                        else create_continuation_prompt(prompt, full_content)
                    )

                    chunk_count = 0
                    with Live(text, console=console, refresh_per_second=10) as live:
                        async for chunk in provider.generate_text_stream(
                            current_prompt
                        ):
                            if attempt == 1:
                                full_content += chunk
                            else:
                                # Для продолжения объединяем контент
                                if chunk_count == 0:
                                    # Первый чанк продолжения
                                    full_content = merge_continued_response(
                                        full_content, chunk
                                    )
                                else:
                                    full_content += chunk

                            chunk_count += 1
                            text = Text(full_content)
                            live.update(text)

                    # Проверяем, полный ли ответ
                    is_incomplete, reason = is_response_incomplete(full_content)

                    if not is_incomplete:
                        break

                    if attempt < max_attempts:
                        click.echo(f"\n⚠️  Ответ кажется неполным ({reason})")

                        # Спрашиваем пользователя или продолжаем автоматически
                        if auto_continue or click.confirm(
                            "🔄 Продолжить генерацию?", default=True
                        ):
                            click.echo("⏳ Продолжаю генерацию...")
                        else:
                            click.echo("⏹️  Генерация остановлена пользователем")
                            break
                    else:
                        click.echo(
                            f"\n⚠️  Достигнут лимит попыток продолжения. Причина неполноты: {reason}"
                        )

                return full_content

            # Запуск потокового режима
            response_content = asyncio.run(stream_generation())

            # Создаем фиктивный ответ для совместимости
            class StreamResponse:
                def __init__(self, content):
                    self.content = content
                    self.usage = None

            response = StreamResponse(response_content)
        else:
            # Обычный режим
            response = provider.generate_code(full_prompt, language=lang)

        if output:
            # Извлечение только кода из ответа
            code_content = extract_code_from_response(response.content)

            if not force:
                # Проверить, существует ли файл
                if os.path.exists(output):
                    click.echo(f"⚠️  Файл {output} уже существует!")
                    if not click.confirm("Перезаписать файл?"):
                        click.echo("❌ Генерация отменена")
                        return

                # Показать превью кода
                click.echo("\n🔍 Превью сгенерированного кода:")
                click.echo("=" * 50)
                preview_lines = code_content.split("\n")[:15]
                for i, line in enumerate(preview_lines, 1):
                    click.echo(f"{i:2d}| {line}")
                if len(code_content.split("\n")) > 15:
                    click.echo("... (и еще строки)")

                click.echo("\n" + "=" * 50)

                # Спросить подтверждение
                if not click.confirm(f"Сохранить код в файл {output}?"):
                    click.echo("❌ Сохранение отменено")
                    click.echo("\n📝 Сгенерированный код:")
                    click.echo("=" * 50)
                    click.echo(response.content)
                    return

            write_file_content(output, code_content)
            click.echo(f"✅ Код сохранен в файл: {output}")
        else:
            click.echo("📝 Сгенерированный код:")
            click.echo("=" * 50)
            click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка генерации кода: {e}")


@code_group.command()
@click.argument("file_path")
@click.argument("prompt")
@click.option("--ai", help="Имя ИИ-модели для использования")
@click.option(
    "--output",
    help="Файл для сохранения результата (по умолчанию перезаписывает исходный)",
)
@click.option("--backup", is_flag=True, help="Создать резервную копию исходного файла")
@click.option("--force", is_flag=True, help="Пропустить подтверждения")
@click.option("--no-stream", is_flag=True, help="Отключить потоковый вывод")
def refactor(
    file_path: str,
    prompt: str,
    ai: Optional[str],
    output: Optional[str],
    backup: bool,
    force: bool,
    no_stream: bool,
):
    """Рефакторинг существующего файла/фрагмента кода."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai, role="refactor")

        # Чтение исходного кода
        original_code = read_file_content(file_path)

        # Создание резервной копии если нужно
        if backup:
            backup_path = f"{file_path}.backup"
            write_file_content(backup_path, original_code)
            click.echo(f"💾 Создана резервная копия: {backup_path}")

        click.echo("🔄 Выполняю рефакторинг...")

        # Рефакторинг с поддержкой потокового режима
        use_streaming = not no_stream and hasattr(provider, "generate_text_stream")

        if use_streaming:
            # Потоковый режим
            import asyncio
            from rich.console import Console
            from rich.live import Live
            from rich.text import Text

            console = Console()

            async def stream_refactoring():
                full_content = ""
                text = Text()

                refactor_prompt = f"Рефактори этот код согласно инструкциям:\n\nИсходный код:\n{original_code}\n\nИнструкции: {prompt}\n\nВерни только рефакторенный код:"

                with Live(text, console=console, refresh_per_second=10) as live:
                    async for chunk in provider.generate_text_stream(refactor_prompt):
                        full_content += chunk
                        text = Text(full_content)
                        live.update(text)

                return full_content

            # Запуск потокового режима
            response_content = asyncio.run(stream_refactoring())

            # Создаем фиктивный ответ для совместимости
            class StreamResponse:
                def __init__(self, content):
                    self.content = content

            response = StreamResponse(response_content)
        else:
            # Обычный режим
            response = provider.refactor_code(original_code, prompt)

        # Извлечение кода из ответа
        refactored_code = extract_code_from_response(response.content)

        # Показать изменения и спросить подтверждение
        output_path = output or file_path

        if backup and output_path == file_path and not force:
            # Показать превью изменений
            click.echo("\n🔍 Превью изменений:")
            click.echo("=" * 50)
            click.echo("Первые 10 строк рефакторинга:")
            preview_lines = refactored_code.split("\n")[:10]
            for i, line in enumerate(preview_lines, 1):
                click.echo(f"{i:2d}| {line}")
            if len(refactored_code.split("\n")) > 10:
                click.echo("... (и еще строки)")

            click.echo("\n" + "=" * 50)

            # Спросить подтверждение
            if click.confirm("Принять изменения и применить рефакторинг?"):
                write_file_content(output_path, refactored_code)
                click.echo(f"✅ Рефакторинг завершен: {output_path}")

                # Спросить об удалении резервной копии
                backup_path = f"{file_path}.backup"
                if click.confirm("Удалить резервную копию?"):
                    try:
                        os.remove(backup_path)
                        click.echo(f"🗑️  Резервная копия удалена: {backup_path}")
                    except OSError as e:
                        click.echo(
                            f"⚠️  Не удалось удалить резервную копию: {e}", err=True
                        )
                else:
                    click.echo(f"💾 Резервная копия сохранена: {backup_path}")
            else:
                # Восстановить из резервной копии
                backup_path = f"{file_path}.backup"
                if os.path.exists(backup_path):
                    os.remove(backup_path)
                    click.echo("❌ Рефакторинг отменен, резервная копия удалена")
                else:
                    click.echo("❌ Рефакторинг отменен")
                return
        elif backup and output_path == file_path and force:
            # Режим force с backup - применить изменения, но сохранить резервную копию
            write_file_content(output_path, refactored_code)
            click.echo(f"✅ Рефакторинг завершен: {output_path}")
            backup_path = f"{file_path}.backup"
            click.echo(f"💾 Резервная копия сохранена: {backup_path}")
        else:
            # Если нет резервной копии или другой выходной файл
            write_file_content(output_path, refactored_code)
            click.echo(f"✅ Рефакторинг завершен: {output_path}")

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка рефакторинга: {e}")


@code_group.command()
@click.argument("file_path")
@click.option("--log", help="Файл с логом ошибки")
@click.option("--ai", help="Имя ИИ-модели для использования")
def debug(file_path: str, log: Optional[str], ai: Optional[str]):
    """Поиск и предложение решений для ошибок в коде."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai, role="debug")

        # Чтение кода
        code = read_file_content(file_path)

        # Чтение лога ошибки если указан
        error_log = None
        if log:
            if os.path.exists(log):
                error_log = read_file_content(log)
            else:
                click.echo(f"⚠️  Файл лога {log} не найден", err=True)

        click.echo("🐛 Анализирую код на наличие ошибок...")

        # Отладка
        response = provider.debug_code(code, error_log)

        click.echo("🔍 Анализ завершен:")
        click.echo("=" * 50)
        click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка отладки: {e}")


@code_group.command()
@click.argument("file_path")
@click.option("--lines", help="Диапазон строк для объяснения (например, 10-20)")
@click.option("--ai", help="Имя ИИ-модели для использования")
def explain(file_path: str, lines: Optional[str], ai: Optional[str]):
    """Объяснение выбранного фрагмента кода или всего файла."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai)

        # Чтение кода
        full_code = read_file_content(file_path)

        # Извлечение нужного фрагмента
        if lines:
            try:
                start, end = map(int, lines.split("-"))
                code_lines = full_code.split("\n")
                selected_lines = code_lines[start - 1 : end]  # -1 так как нумерация с 1
                code = "\n".join(selected_lines)
                click.echo(f"📍 Объясняю строки {start}-{end} из файла {file_path}")
            except ValueError:
                raise click.ClickException(
                    "Неверный формат диапазона строк. Используйте формат: 10-20"
                )
            except IndexError:
                raise click.ClickException(
                    "Указанный диапазон строк выходит за границы файла"
                )
        else:
            code = full_code
            click.echo(f"📖 Объясняю весь файл {file_path}")

        click.echo("🤔 Анализирую код...")

        # Объяснение
        response = provider.explain_code(code)

        click.echo("💡 Объяснение:")
        click.echo("=" * 50)
        click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка объяснения кода: {e}")


@code_group.command()
@click.argument("file_path")
@click.option("--guidelines", help="Файл с руководствами по стилю/архитектуре")
@click.option("--ai", help="Имя ИИ-модели для использования")
def review(file_path: str, guidelines: Optional[str], ai: Optional[str]):
    """Проведение код-ревью с учетом опциональных руководств."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai)

        # Чтение кода
        code = read_file_content(file_path)

        # Чтение руководств если указаны
        guidelines_content = None
        if guidelines:
            if os.path.exists(guidelines):
                guidelines_content = read_file_content(guidelines)
            else:
                click.echo(f"⚠️  Файл руководств {guidelines} не найден", err=True)

        click.echo("👥 Провожу код-ревью...")

        # Ревью
        response = provider.review_code(code, guidelines_content)

        click.echo("📋 Результаты ревью:")
        click.echo("=" * 50)
        click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка код-ревью: {e}")


@code_group.command()
@click.argument("file_path")
@click.option(
    "--function", help="Имя функции для тестирования (по умолчанию весь файл)"
)
@click.option(
    "--framework", help="Фреймворк тестирования (pytest, unittest, jest и т.д.)"
)
@click.option("--output", help="Файл для сохранения тестов")
@click.option("--ai", help="Имя ИИ-модели для использования")
@click.option("--force", is_flag=True, help="Пропустить подтверждения")
@click.option("--no-stream", is_flag=True, help="Отключить потоковый вывод")
def test(
    file_path: str,
    function: Optional[str],
    framework: Optional[str],
    output: Optional[str],
    ai: Optional[str],
    force: bool,
    no_stream: bool,
):
    """Генерация юнит-тестов для указанной функции или файла."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai)

        # Чтение кода
        code = read_file_content(file_path)

        if function:
            click.echo(
                f"🧪 Генерирую тесты для функции '{function}' из файла {file_path}"
            )
        else:
            click.echo(f"🧪 Генерирую тесты для файла {file_path}")

        # Генерация тестов с поддержкой потокового режима
        use_streaming = not no_stream and hasattr(provider, "generate_text_stream")

        if use_streaming:
            # Потоковый режим
            import asyncio
            from rich.console import Console
            from rich.live import Live
            from rich.text import Text

            console = Console()

            async def stream_test_generation():
                full_content = ""
                text = Text()

                # Формируем промпт для генерации тестов
                if function:
                    test_prompt = f"Создай юнит-тесты для функции '{function}' из этого кода:\n\n{code}"
                else:
                    test_prompt = f"Создай юнит-тесты для этого кода:\n\n{code}"

                if framework:
                    test_prompt += f"\n\nИспользуй фреймворк: {framework}"

                with Live(text, console=console, refresh_per_second=10) as live:
                    async for chunk in provider.generate_text_stream(test_prompt):
                        full_content += chunk
                        text = Text(full_content)
                        live.update(text)

                return full_content

            # Запуск потокового режима
            response_content = asyncio.run(stream_test_generation())

            # Создаем фиктивный ответ для совместимости
            class StreamResponse:
                def __init__(self, content):
                    self.content = content

            response = StreamResponse(response_content)
        else:
            # Обычный режим
            response = provider.generate_tests(code, framework)

        if output:
            # Извлечение только кода из ответа
            test_content = extract_code_from_response(response.content)

            # Проверить, существует ли файл
            if os.path.exists(output):
                click.echo(f"⚠️  Файл {output} уже существует!")
                if not click.confirm("Перезаписать файл?"):
                    click.echo("❌ Генерация тестов отменена")
                    return

            # Показать превью тестов
            click.echo("\n🔍 Превью сгенерированных тестов:")
            click.echo("=" * 50)
            preview_lines = test_content.split("\n")[:15]
            for i, line in enumerate(preview_lines, 1):
                click.echo(f"{i:2d}| {line}")
            if len(test_content.split("\n")) > 15:
                click.echo("... (и еще строки)")

            click.echo("\n" + "=" * 50)

            # Спросить подтверждение
            if click.confirm(f"Сохранить тесты в файл {output}?"):
                write_file_content(output, test_content)
                click.echo(f"✅ Тесты сохранены в файл: {output}")
            else:
                click.echo("❌ Сохранение отменено")
                click.echo("\n🧪 Сгенерированные тесты:")
                click.echo("=" * 50)
                click.echo(response.content)
        else:
            click.echo("🧪 Сгенерированные тесты:")
            click.echo("=" * 50)
            click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка генерации тестов: {e}")


@code_group.command()
@click.argument("file_path")
@click.option("--lang", "--language", help="Язык программирования")
@click.option("--output", help="Файл для сохранения документации")
@click.option("--ai", help="Имя ИИ-модели для использования")
def doc(file_path: str, lang: Optional[str], output: Optional[str], ai: Optional[str]):
    """Генерация документации для файла, функции или класса."""

    if not os.path.exists(file_path):
        raise click.ClickException(f"Файл {file_path} не найден")

    config_manager = ConfigManager()

    try:
        provider = get_ai_provider(config_manager, ai)

        # Чтение кода
        code = read_file_content(file_path)

        click.echo(f"📚 Генерирую документацию для файла {file_path}")

        # Генерация документации
        response = provider.generate_documentation(code, lang)

        if output:
            write_file_content(output, response.content)
            click.echo(f"✅ Документация сохранена в файл: {output}")
        else:
            click.echo("📚 Сгенерированная документация:")
            click.echo("=" * 50)
            click.echo(response.content)

        # Информация об использовании токенов
        if response.usage:
            click.echo(f"\n📊 Использовано токенов: {response.usage}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Ошибка генерации документации: {e}")


@code_group.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.argument('line_number', type=int)
@click.option('--column', type=int, default=0, help='Позиция курсора в строке (0-based)')
@click.option('--ai', help='Имя ИИ-модели для использования')
@click.option('--suggestions', type=int, default=3, help='Количество предложений')
@click.option('--no-stream', is_flag=True, help='Отключить потоковый вывод')
def complete(file_path: str, line_number: int, column: int, ai: Optional[str], 
             suggestions: int, no_stream: bool):
    """Умные подсказки кода на основе контекста файла.
    
    Анализирует контекст кода и предлагает умные продолжения.
    
    Примеры:
        easy-dev-cli code complete main.py 42 --column 15
        easy-dev-cli code complete utils.py 120 --suggestions 5
    """
    
    config_manager = ConfigManager()
    
    try:
        # Анализируем контекст кода
        context_analyzer = CodeContext(file_path, line_number, column)
        context = context_analyzer.get_completion_context()
        completion_type = context_analyzer.suggest_completion_type()
        
        click.echo(f"🔍 Анализирую контекст файла {file_path}")
        click.echo(f"📍 Строка {line_number}, позиция {column}")
        click.echo(f"🎯 Тип подсказки: {completion_type}")
        
        # Показываем текущий контекст
        if context['function_context']:
            func = context['function_context']
            click.echo(f"🔧 Внутри функции: {func['name']}()")
        
        if context['class_context']:
            cls = context['class_context']
            click.echo(f"🏗️ Внутри класса: {cls['name']}")
        
        # Получаем ИИ провайдер со специализированной ролью
        provider = get_ai_provider(config_manager, ai, role="autocomplete")
        
        # Создаем промпт для ИИ
        ai_prompt = create_completion_prompt(context)
        
        click.echo("\n🤖 Генерирую умные подсказки...")
        
        # Генерируем подсказки
        use_streaming = not no_stream and hasattr(provider, 'generate_text_stream')
        
        if use_streaming:
            # Потоковый режим
            import asyncio
            from rich.console import Console
            from rich.live import Live
            from rich.text import Text
            
            console = Console()
            
            async def stream_completion():
                full_content = ""
                text = Text()
                
                with Live(text, console=console, refresh_per_second=10) as live:
                    async for chunk in provider.generate_text_stream(ai_prompt):
                        full_content += chunk
                        text = Text(full_content)
                        live.update(text)
                
                return full_content
            
            response_content = asyncio.run(stream_completion())
            
            # Создаем фиктивный ответ
            class StreamResponse:
                def __init__(self, content):
                    self.content = content
            
            response = StreamResponse(response_content)
        else:
            # Обычный режим
            response = provider.generate_text(ai_prompt)
        
        # Обрабатываем ответ
        suggestions_text = response.content.strip()
        
        # Показываем предложения
        click.echo("\n💡 Умные подсказки:")
        click.echo("=" * 50)
        
        # Разбиваем на отдельные предложения если их несколько
        if '\n---\n' in suggestions_text:
            individual_suggestions = suggestions_text.split('\n---\n')[:suggestions]
        else:
            individual_suggestions = [suggestions_text]
        
        for i, suggestion in enumerate(individual_suggestions, 1):
            click.echo(f"\n💡 Предложение {i}:")
            click.echo("-" * 30)
            click.echo(suggestion.strip())
        
        # Показать контекст для отладки (опционально)
        if context.get('incomplete_line'):
            click.echo(f"\n🔧 Незавершенная строка: '{context['incomplete_line']}'")
        
    except Exception as e:
        raise click.ClickException(f"Ошибка генерации подсказок: {e}")


@code_group.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--ai', help='Имя ИИ-модели для использования')
@click.option('--mode', type=click.Choice(['comment', 'separate_file', 'stdout', 'auto']), 
              default='auto', help='Режим отображения подсказок')
@click.option('--manual', is_flag=True, help='Ручной режим (только уведомления)')
@click.option('--cleanup', is_flag=True, help='Удалить все AI подсказки из файла')
def watch(file_path: str, ai: Optional[str], mode: str, manual: bool, cleanup: bool):
    """Отслеживание файла для автоматических подсказок кода.
    
    Мониторит изменения в файле и автоматически предлагает продолжения кода
    на основе контекста. Подсказки могут вставляться как комментарии,
    сохраняться в отдельный файл или выводиться в консоль.
    
    Режимы подсказок:
    - auto: Автоматическая вставка кода (по умолчанию)
    - comment: Вставка как комментарии в файл
    - separate_file: Сохранение в отдельный .md файл
    - stdout: Вывод в консоль
    
    Примеры:
        easy-dev-cli code watch main.py
        easy-dev-cli code watch utils.py --mode separate_file
        easy-dev-cli code watch api.py --manual
        easy-dev-cli code watch file.py --cleanup
    """
    
    config_manager = ConfigManager()
    
    try:
        # Очистка подсказок
        if cleanup:
            assistant = LiveCodeAssistant(None)
            assistant.cleanup_suggestions(file_path)
            return
        
        # Получаем ИИ провайдер
        provider = get_ai_provider(config_manager, ai)
        
        # Создаем помощника
        assistant = LiveCodeAssistant(provider)
        
        # Запускаем отслеживание
        auto_insert = not manual
        success = assistant.start_watching(file_path, auto_insert, mode)
        
        if not success:
            raise click.ClickException("Не удалось запустить отслеживание файла")
        
        if manual:
            click.echo("📋 Ручной режим: будут показываться только уведомления об изменениях")
        else:
            click.echo("🤖 Автоматический режим: подсказки будут генерироваться автоматически")
        
        click.echo("⌨️  Нажмите Ctrl+C для остановки отслеживания")
        
        try:
            # Бесконечный цикл ожидания
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            click.echo("\n👋 Остановка отслеживания...")
            assistant.stop_watching()
            click.echo("✅ Отслеживание завершено")
    
    except KeyboardInterrupt:
        click.echo("\n👋 Отслеживание прервано пользователем")
    except Exception as e:
        raise click.ClickException(f"Ошибка отслеживания файла: {e}")


@code_group.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--preview', is_flag=True, help='Только показать подсказки без применения')
def apply(file_path: str, preview: bool):
    """Применяет AI подсказки из файла к коду.
    
    Находит все AI_SUGGESTION комментарии в файле и применяет их к коду,
    заменяя комментарии на предложенный код.
    
    Примеры:
        easy-dev-cli code apply main.py
        easy-dev-cli code apply utils.py --preview
    """
    try:
        from ..utils.file_watcher import LiveCodeAssistant
        
        # Читаем содержимое файла
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        suggestions_found = []
        new_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Ищем AI подсказки
            if "AI_SUGGESTION:" in line:
                # Извлекаем подсказку
                suggestion_text = line.split("AI_SUGGESTION:")[-1].strip()
                
                # Пропускаем следующую строку с инструкцией
                if i + 1 < len(lines) and "Для применения:" in lines[i + 1]:
                    i += 1  # Пропускаем инструкцию
                
                if suggestion_text:
                    suggestions_found.append({
                        'line': i + 1,
                        'text': suggestion_text,
                        'original_line': lines[i]
                    })
                    
                    if not preview:
                        # Применяем подсказку (заменяем комментарий на код)
                        indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
                        new_lines.append(f"{indent}{suggestion_text}\n")
                    
                i += 1
                continue
            
            # Пропускаем строки с инструкциями применения  
            elif "Для применения:" in line:
                i += 1
                continue
            
            # Обычные строки добавляем как есть
            else:
                if not preview:
                    new_lines.append(lines[i])
                i += 1
        
        if not suggestions_found:
            click.echo("❌ AI подсказки не найдены в файле")
            return
        
        # Показываем найденные подсказки
        click.echo(f"🔍 Найдено подсказок: {len(suggestions_found)}")
        for sugg in suggestions_found:
            click.echo(f"  📍 Строка {sugg['line']}: {sugg['text']}")
        
        if preview:
            click.echo("\n👀 Режим предварительного просмотра - изменения не применены")
            return
        
        # Применяем изменения
        if click.confirm(f"\n✅ Применить {len(suggestions_found)} подсказок?"):
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            
            click.echo(f"🎉 Подсказки применены к файлу {file_path}")
            
            # Очищаем оставшиеся AI комментарии
            assistant = LiveCodeAssistant(None)
            assistant.cleanup_suggestions(file_path)
        else:
            click.echo("❌ Применение отменено")
    
    except Exception as e:
        raise click.ClickException(f"Ошибка применения подсказок: {e}")
