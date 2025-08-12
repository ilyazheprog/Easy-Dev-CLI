"""Модуль для управления конфигурацией ИИ и CLI."""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict


@dataclass
class AIModelConfig:
    """Конфигурация ИИ-модели."""

    name: str
    type: str
    url: Optional[str] = None
    base_url: Optional[str] = None
    api_key_env: Optional[str] = None
    api_key: Optional[str] = None  # Прямое хранение API ключа
    model_name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None  # Системный промпт
    roles: Optional[Dict[str, str]] = None  # Специализированные роли для разных задач
    parameters: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.roles is None:
            self.roles = {}


@dataclass
class CLISettings:
    """Общие настройки CLI."""

    log_level: str = "INFO"
    cache_enabled: bool = True
    cache_dir: Optional[str] = None


@dataclass
class Config:
    """Основная конфигурация приложения."""

    default_ai: Optional[str] = None
    ai_models: List[AIModelConfig] = None
    cli_settings: CLISettings = None

    def __post_init__(self):
        if self.ai_models is None:
            self.ai_models = []
        if self.cli_settings is None:
            self.cli_settings = CLISettings()


class ConfigManager:
    """Менеджер конфигурации для Easy Dev CLI."""

    def __init__(self, config_dir: Optional[str] = None, prefer_project: bool = True):
        """Инициализация менеджера конфигурации.

        Args:
            config_dir: Путь к директории конфигурации. Если None, автоматически определяется
            prefer_project: Если True, приоритет отдается проектной конфигурации
        """
        self.prefer_project = prefer_project

        # Глобальная конфигурация
        self.global_config_dir = Path.home() / ".easy-dev"
        self.global_config_file = self.global_config_dir / "config.json"

        # Проектная конфигурация
        self.project_config_file = self._find_project_config()

        # Определение активной конфигурации
        if config_dir:
            # Явно указанная директория
            self.config_dir = Path(config_dir)
            self.config_file = self.config_dir / "config.json"
        elif self.prefer_project and self.project_config_file:
            # Проектная конфигурация найдена и предпочтительна
            self.config_dir = self.project_config_file.parent
            self.config_file = self.project_config_file
        else:
            # Глобальная конфигурация
            self.config_dir = self.global_config_dir
            self.config_file = self.global_config_file

        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._config: Optional[Config] = None

    def _find_project_config(self) -> Optional[Path]:
        """Поиск проектной конфигурации в текущей директории и выше.

        Returns:
            Путь к файлу проектной конфигурации или None если не найден
        """
        current_path = Path.cwd()

        # Поиск вверх по директориям
        while current_path != current_path.parent:
            config_path = current_path / ".easy-dev" / "config.json"
            if config_path.exists():
                return config_path
            current_path = current_path.parent

        return None

    def load_config(self) -> Config:
        """Загрузка конфигурации из файла."""
        if not self.config_file.exists():
            self._config = Config()
            self.save_config()
            return self._config

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Парсинг AI моделей
            ai_models = []
            for model_data in data.get("ai_models", []):
                ai_models.append(AIModelConfig(**model_data))

            # Парсинг CLI настроек
            cli_settings_data = data.get("cli_settings", {})
            cli_settings = CLISettings(**cli_settings_data)

            self._config = Config(
                default_ai=data.get("default_ai"),
                ai_models=ai_models,
                cli_settings=cli_settings,
            )

        except (json.JSONDecodeError, TypeError, KeyError) as e:
            print(f"Ошибка загрузки конфигурации: {e}")
            self._config = Config()

        return self._config

    def save_config(self) -> None:
        """Сохранение конфигурации в файл."""
        if self._config is None:
            return

        # Конвертация в словарь для JSON
        config_dict = {
            "default_ai": self._config.default_ai,
            "ai_models": [asdict(model) for model in self._config.ai_models],
            "cli_settings": asdict(self._config.cli_settings),
        }

        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)

    @property
    def config(self) -> Config:
        """Получение текущей конфигурации."""
        if self._config is None:
            self._config = self.load_config()
        return self._config

    def add_ai_model(self, model: AIModelConfig) -> bool:
        """Добавление новой ИИ-модели.

        Args:
            model: Конфигурация ИИ-модели

        Returns:
            True если модель добавлена успешно, False если модель с таким именем уже существует
        """
        if self.get_ai_model(model.name) is not None:
            return False

        self.config.ai_models.append(model)
        self.save_config()
        return True

    def remove_ai_model(self, name: str) -> bool:
        """Удаление ИИ-модели.

        Args:
            name: Имя модели для удаления

        Returns:
            True если модель удалена, False если модель не найдена
        """
        for i, model in enumerate(self.config.ai_models):
            if model.name == name:
                self.config.ai_models.pop(i)
                # Если удаляем модель по умолчанию, сбрасываем её
                if self.config.default_ai == name:
                    self.config.default_ai = None
                self.save_config()
                return True
        return False

    def get_ai_model(self, name: str) -> Optional[AIModelConfig]:
        """Получение конфигурации ИИ-модели по имени.

        Args:
            name: Имя модели

        Returns:
            Конфигурация модели или None если не найдена
        """
        for model in self.config.ai_models:
            if model.name == name:
                return model
        return None

    def list_ai_models(self) -> List[AIModelConfig]:
        """Получение списка всех ИИ-моделей."""
        return self.config.ai_models.copy()

    def set_default_ai(self, name: str) -> bool:
        """Установка ИИ-модели по умолчанию.

        Args:
            name: Имя модели

        Returns:
            True если модель установлена как по умолчанию, False если модель не найдена
        """
        if self.get_ai_model(name) is not None:
            self.config.default_ai = name
            self.save_config()
            return True
        return False

    def get_default_ai(self) -> Optional[AIModelConfig]:
        """Получение ИИ-модели по умолчанию."""
        if self.config.default_ai:
            return self.get_ai_model(self.config.default_ai)
        return None

    def get_api_key(self, model_config: AIModelConfig) -> Optional[str]:
        """Получение API ключа из конфигурации модели или переменной окружения.

        Args:
            model_config: Конфигурация ИИ-модели

        Returns:
            Значение API ключа или None если не найден
        """
        # Сначала проверяем прямой ключ в конфигурации
        if model_config.api_key:
            return model_config.api_key

        # Затем проверяем переменную окружения
        if model_config.api_key_env:
            return os.getenv(model_config.api_key_env)

        return None

    def get_role_prompt(self, model_config: AIModelConfig, role: str) -> Optional[str]:
        """Получение промпта для специальной роли.
        
        Args:
            model_config: Конфигурация ИИ-модели
            role: Название роли (autocomplete, refactor, review, etc.)
            
        Returns:
            Промпт для роли или None если роль не найдена
        """
        if model_config.roles and role in model_config.roles:
            return model_config.roles[role]
        return None

    def set_role_prompt(self, model_name: str, role: str, prompt: str) -> bool:
        """Установка промпта для роли.
        
        Args:
            model_name: Имя модели
            role: Название роли
            prompt: Текст промпта
            
        Returns:
            True если промпт установлен успешно, False если модель не найдена
        """
        model = self.get_ai_model(model_name)
        if model is None:
            return False
        
        if model.roles is None:
            model.roles = {}
        
        model.roles[role] = prompt
        self.save_config()
        return True

    def remove_role_prompt(self, model_name: str, role: str) -> bool:
        """Удаление промпта роли.
        
        Args:
            model_name: Имя модели
            role: Название роли
            
        Returns:
            True если промпт удален, False если модель или роль не найдены
        """
        model = self.get_ai_model(model_name)
        if model is None or model.roles is None or role not in model.roles:
            return False
        
        del model.roles[role]
        self.save_config()
        return True

    def init_project_config(self, project_dir: Optional[str] = None) -> str:
        """Инициализация проектной конфигурации.

        Args:
            project_dir: Директория проекта (по умолчанию текущая)

        Returns:
            Путь к созданному файлу конфигурации
        """
        if project_dir is None:
            project_dir = Path.cwd()
        else:
            project_dir = Path(project_dir)

        project_config_dir = project_dir / ".easy-dev"
        project_config_file = project_config_dir / "config.json"

        # Создание директории
        project_config_dir.mkdir(parents=True, exist_ok=True)

        # Создание базовой конфигурации если файл не существует
        if not project_config_file.exists():
            initial_config = Config()

            # Копирование настроек из глобальной конфигурации если она существует
            if self.global_config_file.exists():
                try:
                    global_manager = ConfigManager(
                        config_dir=str(self.global_config_dir), prefer_project=False
                    )
                    global_config = global_manager.load_config()

                    # Копируем только AI модели, CLI настройки остаются локальными
                    initial_config.ai_models = global_config.ai_models.copy()
                    initial_config.default_ai = global_config.default_ai
                except Exception:
                    pass  # Игнорируем ошибки загрузки глобальной конфигурации

            # Сохранение конфигурации
            config_dict = {
                "default_ai": initial_config.default_ai,
                "ai_models": [asdict(model) for model in initial_config.ai_models],
                "cli_settings": asdict(initial_config.cli_settings),
            }

            with open(project_config_file, "w", encoding="utf-8") as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)

        return str(project_config_file)

    def get_config_info(self) -> Dict[str, Any]:
        """Получение информации о текущей конфигурации.

        Returns:
            Словарь с информацией о конфигурации
        """
        return {
            "active_config_file": str(self.config_file),
            "active_config_dir": str(self.config_dir),
            "global_config_file": str(self.global_config_file),
            "project_config_file": (
                str(self.project_config_file) if self.project_config_file else None
            ),
            "is_project_config": self.project_config_file is not None
            and self.config_file == self.project_config_file,
            "prefer_project": self.prefer_project,
        }

    def switch_to_global(self) -> None:
        """Переключение на глобальную конфигурацию."""
        self.config_dir = self.global_config_dir
        self.config_file = self.global_config_file
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._config = None  # Сброс кэша

    def switch_to_project(self, project_dir: Optional[str] = None) -> bool:
        """Переключение на проектную конфигурацию.

        Args:
            project_dir: Директория проекта (по умолчанию текущая)

        Returns:
            True если проектная конфигурация найдена/создана, False иначе
        """
        if project_dir:
            project_config_path = Path(project_dir) / ".easy-dev" / "config.json"
        else:
            project_config_path = self._find_project_config()

        if project_config_path and project_config_path.exists():
            self.config_dir = project_config_path.parent
            self.config_file = project_config_path
            self._config = None  # Сброс кэша
            return True

        return False
