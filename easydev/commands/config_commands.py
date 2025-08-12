"""Команды для управления конфигурацией ИИ."""

import click
from pathlib import Path
from typing import Optional
from ..config_manager import ConfigManager, AIModelConfig
from ..prompts import get_role_prompt, list_available_roles
from ..ai_providers.openai import OpenAIProvider


@click.group()
def config_group():
    """Управление конфигурацией ИИ-моделей."""
    pass


@config_group.command("add-ai")
@click.argument("name")
@click.option(
    "--type",
    "ai_type",
    required=True,
    type=click.Choice(["api-based", "local-ollama", "local-llama-cpp"]),
    help="Тип ИИ-модели",
)
@click.option("--url", help="URL API для api-based моделей")
@click.option("--base-url", help="Базовый URL для локальных моделей")
@click.option("--api-key-env", help="Имя переменной окружения с API ключом")
@click.option("--api-key", help="API ключ напрямую (не рекомендуется для продакшна)")
@click.option("--model-name", help="Имя модели для локальных провайдеров")
@click.option("--description", help="Описание модели")
@click.option("--system-prompt", help="Системный промпт для настройки поведения ИИ")
@click.option("--temperature", type=float, help="Параметр temperature")
@click.option("--max-tokens", type=int, help="Максимальное количество токенов")
@click.option("--top-p", type=float, help="Параметр top_p")
def add_ai(
    name: str,
    ai_type: str,
    url: Optional[str],
    base_url: Optional[str],
    api_key_env: Optional[str],
    api_key: Optional[str],
    model_name: Optional[str],
    description: Optional[str],
    system_prompt: Optional[str],
    temperature: Optional[float],
    max_tokens: Optional[int],
    top_p: Optional[float],
):
    """Добавление новой ИИ-модели."""

    # Валидация параметров
    if ai_type == "api-based" and not url:
        click.echo("Ошибка: для api-based моделей требуется параметр --url", err=True)
        return

    if ai_type in ["local-ollama", "local-llama-cpp"] and not base_url:
        click.echo(
            f"Ошибка: для {ai_type} моделей требуется параметр --base-url", err=True
        )
        return

    # Предупреждение о безопасности при использовании прямого API ключа
    if api_key:
        click.echo(
            "⚠️  Предупреждение: хранение API ключа в конфигурации небезопасно для продакшна!"
        )
        click.echo("   Рекомендуется использовать --api-key-env вместо --api-key")

    # Создание параметров
    parameters = {}
    if temperature is not None:
        parameters["temperature"] = temperature
    if max_tokens is not None:
        parameters["max_tokens"] = max_tokens
    if top_p is not None:
        parameters["top_p"] = top_p

    # Создание конфигурации модели
    model_config = AIModelConfig(
        name=name,
        type=ai_type,
        url=url,
        base_url=base_url,
        api_key_env=api_key_env,
        api_key=api_key,
        model_name=model_name,
        description=description,
        system_prompt=system_prompt,
        parameters=parameters if parameters else None,
    )

    # Добавление в конфигурацию
    config_manager = ConfigManager()
    if config_manager.add_ai_model(model_config):
        click.echo(f"✅ ИИ-модель '{name}' успешно добавлена")
    else:
        click.echo(f"❌ Ошибка: ИИ-модель с именем '{name}' уже существует", err=True)


@config_group.command("remove-ai")
@click.argument("name")
def remove_ai(name: str):
    """Удаление ИИ-модели."""
    config_manager = ConfigManager()
    if config_manager.remove_ai_model(name):
        click.echo(f"✅ ИИ-модель '{name}' успешно удалена")
    else:
        click.echo(f"❌ Ошибка: ИИ-модель '{name}' не найдена", err=True)


@config_group.command("list-ai")
def list_ai():
    """Список всех ИИ-моделей."""
    config_manager = ConfigManager()
    models = config_manager.list_ai_models()
    default_ai = config_manager.config.default_ai

    if not models:
        click.echo("Нет зарегистрированных ИИ-моделей")
        return

    click.echo("Зарегистрированные ИИ-модели:")
    click.echo("=" * 50)

    for model in models:
        default_mark = " (по умолчанию)" if model.name == default_ai else ""
        click.echo(f"📌 {model.name}{default_mark}")
        click.echo(f"   Тип: {model.type}")

        if model.url:
            click.echo(f"   URL: {model.url}")
        if model.base_url:
            click.echo(f"   Base URL: {model.base_url}")
        if model.model_name:
            click.echo(f"   Модель: {model.model_name}")
        if model.api_key_env:
            click.echo(f"   API ключ: ${model.api_key_env}")
        elif model.api_key:
            # Показываем только первые и последние символы ключа для безопасности
            masked_key = (
                model.api_key[:8] + "*" * (len(model.api_key) - 16) + model.api_key[-8:]
                if len(model.api_key) > 16
                else "*" * len(model.api_key)
            )
            click.echo(f"   API ключ: {masked_key} (прямое хранение)")
        if model.description:
            click.echo(f"   Описание: {model.description}")
        if model.system_prompt:
            # Показываем только первые 100 символов системного промпта для компактности
            prompt_preview = (
                model.system_prompt[:100] + "..."
                if len(model.system_prompt) > 100
                else model.system_prompt
            )
            click.echo(f"   Системный промпт: {prompt_preview}")
        if model.parameters:
            click.echo(f"   Параметры: {model.parameters}")

        click.echo()


@config_group.command("set-default")
@click.argument("name")
def set_default_ai(name: str):
    """Установка ИИ-модели по умолчанию."""
    config_manager = ConfigManager()
    if config_manager.set_default_ai(name):
        click.echo(f"✅ ИИ-модель '{name}' установлена по умолчанию")
    else:
        click.echo(f"❌ Ошибка: ИИ-модель '{name}' не найдена", err=True)


@config_group.command("test-ai")
@click.argument("name", required=False)
def test_ai(name: Optional[str]):
    """Тестирование соединения с ИИ-моделью."""
    config_manager = ConfigManager()

    if name:
        model_config = config_manager.get_ai_model(name)
        if not model_config:
            click.echo(f"❌ Ошибка: ИИ-модель '{name}' не найдена", err=True)
            return
    else:
        model_config = config_manager.get_default_ai()
        if not model_config:
            click.echo("❌ Ошибка: не установлена ИИ-модель по умолчанию", err=True)
            return
        name = model_config.name

    try:
        # Пока поддерживаем только OpenAI
        if model_config.type == "api-based":
            api_key = config_manager.get_api_key(model_config)
            if not api_key:
                click.echo(
                    f"❌ Ошибка: API ключ не найден. Укажите --api-key или --api-key-env при добавлении модели",
                    err=True,
                )
                return

            provider = OpenAIProvider(model_config.__dict__, api_key)

            click.echo(f"🔄 Тестирование соединения с '{name}'...")

            if provider.test_connection():
                click.echo(f"✅ Соединение с '{name}' успешно!")
            else:
                click.echo(f"❌ Ошибка соединения с '{name}'", err=True)
        else:
            click.echo(
                f"⚠️  Тестирование для типа '{model_config.type}' пока не поддерживается"
            )

    except Exception as e:
        click.echo(f"❌ Ошибка тестирования: {e}", err=True)


@config_group.command()
@click.argument("model_name")
@click.argument("role")
@click.argument("prompt", required=False)
@click.option("--preset", is_flag=True, help="Использовать предустановленный промпт")
def set_role(model_name: str, role: str, prompt: Optional[str], preset: bool):
    """Установка промпта для специализированной роли ИИ.
    
    Роли позволяют настроить поведение ИИ для разных типов задач:
    - autocomplete: Автодополнение кода
    - refactor: Рефакторинг кода
    - review: Код-ревью
    - debug: Отладка и поиск ошибок
    - test: Генерация тестов
    - document: Создание документации
    - explain: Объяснение кода
    - optimize: Оптимизация производительности
    - security: Анализ безопасности
    
    Примеры:
        easy-dev-cli config set-role gpt-4 autocomplete --preset
        easy-dev-cli config set-role gpt-4 refactor "Ты специалист по рефакторингу..."
    """
    config_manager = ConfigManager()
    
    try:
        # Если используется предустановленный промпт
        if preset:
            preset_prompt = get_role_prompt(role)
            if not preset_prompt:
                available_roles = ", ".join(list_available_roles())
                raise click.ClickException(
                    f"Предустановленная роль '{role}' не найдена. "
                    f"Доступные роли: {available_roles}"
                )
            final_prompt = preset_prompt
            click.echo(f"📋 Использую предустановленный промпт для роли '{role}'")
        else:
            if not prompt:
                raise click.ClickException("Укажите промпт или используйте --preset для предустановленного")
            final_prompt = prompt
        
        success = config_manager.set_role_prompt(model_name, role, final_prompt)
        if success:
            click.echo(f"✅ Роль '{role}' для модели '{model_name}' установлена")
        else:
            raise click.ClickException(f"ИИ-модель '{model_name}' не найдена")
    except Exception as e:
        raise click.ClickException(f"Ошибка установки роли: {e}")


@config_group.command()
@click.argument("model_name")
@click.argument("role")
def remove_role(model_name: str, role: str):
    """Удаление промпта роли ИИ.
    
    Примеры:
        easy-dev-cli config remove-role gpt-4 autocomplete
        easy-dev-cli config remove-role claude refactor
    """
    config_manager = ConfigManager()
    
    try:
        success = config_manager.remove_role_prompt(model_name, role)
        if success:
            click.echo(f"✅ Роль '{role}' для модели '{model_name}' удалена")
        else:
            raise click.ClickException(f"Роль '{role}' для модели '{model_name}' не найдена")
    except Exception as e:
        raise click.ClickException(f"Ошибка удаления роли: {e}")


@config_group.command()
@click.argument("model_name", required=False)
def list_roles(model_name: Optional[str]):
    """Список ролей ИИ.
    
    Примеры:
        easy-dev-cli config list-roles
        easy-dev-cli config list-roles gpt-4
    """
    config_manager = ConfigManager()
    
    try:
        if model_name:
            # Показать роли конкретной модели
            model = config_manager.get_ai_model(model_name)
            if not model:
                raise click.ClickException(f"ИИ-модель '{model_name}' не найдена")
            
            click.echo(f"🤖 Роли для модели '{model_name}':")
            if model.roles:
                for role, prompt in model.roles.items():
                    click.echo(f"  📋 {role}: {prompt[:80]}{'...' if len(prompt) > 80 else ''}")
            else:
                click.echo("  Роли не настроены")
        else:
            # Показать роли всех моделей
            models = config_manager.list_ai_models()
            if not models:
                click.echo("❌ ИИ-модели не настроены")
                return
            
            for model in models:
                click.echo(f"\n🤖 Модель: {model.name}")
                if model.roles:
                    for role, prompt in model.roles.items():
                        click.echo(f"  📋 {role}: {prompt[:80]}{'...' if len(prompt) > 80 else ''}")
                else:
                    click.echo("  Роли не настроены")
    except Exception as e:
        raise click.ClickException(f"Ошибка отображения ролей: {e}")


@config_group.command()
def list_preset_roles():
    """Список предустановленных ролей ИИ.
    
    Показывает все доступные предустановленные роли с их описаниями.
    """
    try:
        from ..prompts import DEFAULT_ROLES
        
        click.echo("🤖 Предустановленные роли ИИ:\n")
        
        for role, prompt in DEFAULT_ROLES.items():
            # Извлекаем первую строку описания
            first_line = prompt.split('\n')[0] if prompt else "Без описания"
            click.echo(f"📋 {role}")
            click.echo(f"   {first_line}")
            click.echo()
        
        click.echo("💡 Используйте 'easy-dev-cli config set-role <модель> <роль> --preset' для установки")
        
    except Exception as e:
        raise click.ClickException(f"Ошибка отображения предустановленных ролей: {e}")


@config_group.command()
@click.argument("model_name")
@click.option("--roles", multiple=True, help="Роли для установки (по умолчанию все основные)")
def setup_roles(model_name: str, roles: tuple):
    """Быстрая установка предустановленных ролей для модели.
    
    Устанавливает основные роли разработки или указанные роли.
    
    Примеры:
        easy-dev-cli config setup-roles gpt-4
        easy-dev-cli config setup-roles gpt-4 --roles autocomplete --roles refactor
    """
    config_manager = ConfigManager()
    
    try:
        # Проверяем существование модели
        model = config_manager.get_ai_model(model_name)
        if not model:
            raise click.ClickException(f"ИИ-модель '{model_name}' не найдена")
        
        # Определяем роли для установки
        if roles:
            roles_to_setup = list(roles)
        else:
            # Основные роли разработки
            roles_to_setup = ["autocomplete", "refactor", "review", "debug", "test", "document", "explain"]
        
        click.echo(f"🚀 Настройка ролей для модели '{model_name}'...")
        
        installed_count = 0
        failed_roles = []
        
        for role in roles_to_setup:
            preset_prompt = get_role_prompt(role)
            if preset_prompt:
                success = config_manager.set_role_prompt(model_name, role, preset_prompt)
                if success:
                    click.echo(f"  ✅ {role}")
                    installed_count += 1
                else:
                    failed_roles.append(role)
                    click.echo(f"  ❌ {role} (ошибка установки)")
            else:
                failed_roles.append(role)
                click.echo(f"  ❌ {role} (роль не найдена)")
        
        # Итоговый отчет
        click.echo(f"\n📊 Результат:")
        click.echo(f"✅ Установлено ролей: {installed_count}")
        if failed_roles:
            click.echo(f"❌ Неудачных установок: {len(failed_roles)} ({', '.join(failed_roles)})")
        
        if installed_count > 0:
            click.echo(f"\n🎉 Модель '{model_name}' готова к работе!")
            
    except Exception as e:
        raise click.ClickException(f"Ошибка настройки ролей: {e}")


@config_group.command("init")
@click.option("--project-dir", help="Директория проекта (по умолчанию текущая)")
@click.option(
    "--global",
    "use_global",
    is_flag=True,
    help="Инициализировать глобальную конфигурацию",
)
def init_config(project_dir: Optional[str], use_global: bool):
    """Инициализация конфигурации проекта или глобальной конфигурации."""

    if use_global:
        # Инициализация глобальной конфигурации
        config_manager = ConfigManager(prefer_project=False)
        config_manager.switch_to_global()

        # Загрузка для создания файла если не существует
        config_manager.load_config()

        click.echo(
            f"✅ Глобальная конфигурация инициализирована: {config_manager.global_config_file}"
        )
    else:
        # Инициализация проектной конфигурации
        config_manager = ConfigManager()
        config_file = config_manager.init_project_config(project_dir)

        click.echo(f"✅ Проектная конфигурация инициализирована: {config_file}")

        # Показать информацию о конфигурации
        info = config_manager.get_config_info()
        if info["global_config_file"] and Path(info["global_config_file"]).exists():
            click.echo("📋 Настройки AI моделей скопированы из глобальной конфигурации")


@config_group.command("info")
def config_info():
    """Информация о текущей конфигурации."""
    config_manager = ConfigManager()
    info = config_manager.get_config_info()

    click.echo("📋 Информация о конфигурации:")
    click.echo("=" * 50)

    click.echo(f"Активная конфигурация: {info['active_config_file']}")
    click.echo(
        f"Тип конфигурации: {'Проектная' if info['is_project_config'] else 'Глобальная'}"
    )

    if info["global_config_file"]:
        exists = "✅" if Path(info["global_config_file"]).exists() else "❌"
        click.echo(f"Глобальная конфигурация: {exists} {info['global_config_file']}")

    if info["project_config_file"]:
        exists = "✅" if Path(info["project_config_file"]).exists() else "❌"
        click.echo(f"Проектная конфигурация: {exists} {info['project_config_file']}")
    else:
        click.echo("Проектная конфигурация: ❌ Не найдена")

    click.echo(
        f"Приоритет проектной конфигурации: {'Да' if info['prefer_project'] else 'Нет'}"
    )


@config_group.command("switch")
@click.option(
    "--global",
    "use_global",
    is_flag=True,
    help="Переключиться на глобальную конфигурацию",
)
@click.option(
    "--project",
    "use_project",
    is_flag=True,
    help="Переключиться на проектную конфигурацию",
)
@click.option("--project-dir", help="Директория проекта для поиска конфигурации")
def switch_config(use_global: bool, use_project: bool, project_dir: Optional[str]):
    """Переключение между глобальной и проектной конфигурацией."""

    if use_global and use_project:
        click.echo(
            "❌ Ошибка: нельзя указать одновременно --global и --project", err=True
        )
        return

    if not use_global and not use_project:
        click.echo("❌ Ошибка: укажите --global или --project", err=True)
        return

    config_manager = ConfigManager()

    if use_global:
        config_manager.switch_to_global()
        click.echo(
            f"✅ Переключено на глобальную конфигурацию: {config_manager.global_config_file}"
        )

    elif use_project:
        if config_manager.switch_to_project(project_dir):
            click.echo(
                f"✅ Переключено на проектную конфигурацию: {config_manager.config_file}"
            )
        else:
            click.echo("❌ Ошибка: проектная конфигурация не найдена", err=True)
            click.echo(
                "💡 Используйте 'easy-dev-cli config init' для создания проектной конфигурации"
            )


@config_group.command("set-system-prompt")
@click.argument("name")
@click.option("--prompt", help="Системный промпт")
@click.option("--file", "prompt_file", help="Файл с системным промптом")
@click.option("--clear", is_flag=True, help="Очистить системный промпт")
def set_system_prompt(
    name: str, prompt: Optional[str], prompt_file: Optional[str], clear: bool
):
    """Установка или изменение системного промпта для ИИ-модели."""

    config_manager = ConfigManager()
    model_config = config_manager.get_ai_model(name)

    if not model_config:
        click.echo(f"❌ Ошибка: ИИ-модель '{name}' не найдена", err=True)
        return

    if clear:
        # Очистка системного промпта
        model_config.system_prompt = None
        click.echo(f"✅ Системный промпт для модели '{name}' очищен")
    elif prompt_file:
        # Чтение промпта из файла
        try:
            with open(prompt_file, "r", encoding="utf-8") as f:
                file_prompt = f.read().strip()
            model_config.system_prompt = file_prompt
            click.echo(
                f"✅ Системный промпт для модели '{name}' загружен из файла {prompt_file}"
            )
        except FileNotFoundError:
            click.echo(f"❌ Ошибка: файл {prompt_file} не найден", err=True)
            return
        except Exception as e:
            click.echo(f"❌ Ошибка чтения файла: {e}", err=True)
            return
    elif prompt:
        # Установка промпта из параметра
        model_config.system_prompt = prompt
        click.echo(f"✅ Системный промпт для модели '{name}' установлен")
    else:
        click.echo("❌ Ошибка: укажите --prompt, --file или --clear", err=True)
        return

    # Сохранение изменений
    config_manager.save_config()


@config_group.command("show-system-prompt")
@click.argument("name")
def show_system_prompt(name: str):
    """Показать системный промпт ИИ-модели."""

    config_manager = ConfigManager()
    model_config = config_manager.get_ai_model(name)

    if not model_config:
        click.echo(f"❌ Ошибка: ИИ-модель '{name}' не найдена", err=True)
        return

    if model_config.system_prompt:
        click.echo(f"📋 Системный промпт для модели '{name}':")
        click.echo("=" * 50)
        click.echo(model_config.system_prompt)
        click.echo("=" * 50)
    else:
        click.echo(f"ℹ️  У модели '{name}' нет системного промпта")
