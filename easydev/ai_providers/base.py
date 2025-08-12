"""Базовый класс для AI провайдеров."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class AIResponse:
    """Ответ от ИИ-модели."""

    content: str
    usage: Optional[Dict[str, Any]] = None
    model: Optional[str] = None
    finish_reason: Optional[str] = None


@dataclass
class AIMessage:
    """Сообщение для ИИ."""

    role: str  # "system", "user", "assistant"
    content: str


class BaseAIProvider(ABC):
    """Базовый класс для всех AI провайдеров."""

    def __init__(self, config: Dict[str, Any], role: Optional[str] = None):
        """Инициализация провайдера.

        Args:
            config: Конфигурация провайдера
            role: Роль для специализированного поведения (autocomplete, refactor, review, etc.)
        """
        self.config = config
        self.name = config.get("name", "unknown")
        self.model_name = config.get("model_name")
        self.role = role
        self.parameters = config.get("parameters", {})
        
        # Определяем системный промпт на основе роли
        roles = config.get("roles", {})
        if role and roles and role in roles:
            self.system_prompt = roles[role]
        else:
            self.system_prompt = config.get("system_prompt")

    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> AIResponse:
        """Генерация текста по промпту.

        Args:
            prompt: Текстовый промпт
            **kwargs: Дополнительные параметры

        Returns:
            Ответ от ИИ
        """
        pass

    @abstractmethod
    def chat(self, messages: List[AIMessage], **kwargs) -> AIResponse:
        """Чат с ИИ используя список сообщений.

        Args:
            messages: Список сообщений
            **kwargs: Дополнительные параметры

        Returns:
            Ответ от ИИ
        """
        pass

    def generate_code(
        self, prompt: str, language: Optional[str] = None, **kwargs
    ) -> AIResponse:
        """Генерация кода.

        Args:
            prompt: Описание задачи
            language: Язык программирования
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с сгенерированным кодом
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("generate_code", prompt=prompt, language=language)
        return self.generate_text(full_prompt, **kwargs)

    def refactor_code(self, code: str, prompt: str, **kwargs) -> AIResponse:
        """Рефакторинг кода.

        Args:
            code: Исходный код
            prompt: Инструкции по рефакторингу
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с рефакторингом
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("refactor_code", code=code, instructions=prompt)
        return self.generate_text(full_prompt, **kwargs)

    def debug_code(
        self, code: str, error_log: Optional[str] = None, **kwargs
    ) -> AIResponse:
        """Отладка кода.

        Args:
            code: Код с ошибкой
            error_log: Лог ошибки
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с решением проблемы
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("debug_code", code=code, error_log=error_log)
        return self.generate_text(full_prompt, **kwargs)

    def explain_code(self, code: str, **kwargs) -> AIResponse:
        """Объяснение кода.

        Args:
            code: Код для объяснения
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с объяснением
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("explain_code", code=code)
        return self.generate_text(full_prompt, **kwargs)

    def generate_documentation(
        self, code: str, language: Optional[str] = None, **kwargs
    ) -> AIResponse:
        """Генерация документации для кода.

        Args:
            code: Код для документирования
            language: Язык программирования
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с документацией
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("generate_documentation", code=code, language=language)
        return self.generate_text(full_prompt, **kwargs)

    def generate_tests(
        self, code: str, framework: Optional[str] = None, **kwargs
    ) -> AIResponse:
        """Генерация тестов для кода.

        Args:
            code: Код для тестирования
            framework: Фреймворк тестирования
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с тестами
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("generate_tests", code=code, framework=framework)
        return self.generate_text(full_prompt, **kwargs)

    def review_code(
        self, code: str, guidelines: Optional[str] = None, **kwargs
    ) -> AIResponse:
        """Ревью кода.

        Args:
            code: Код для ревью
            guidelines: Рекомендации/стандарты кодирования
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с результатами ревью
        """
        from ..prompts import get_method_prompt
        
        full_prompt = get_method_prompt("review_code", code=code, guidelines=guidelines)
        return self.generate_text(full_prompt, **kwargs)

    def _prepare_messages(self, user_message: str) -> List[AIMessage]:
        """Подготовка сообщений с учетом системного промпта.

        Args:
            user_message: Сообщение пользователя

        Returns:
            Список сообщений для отправки в ИИ
        """
        messages = []

        # Добавляем системный промпт если он есть
        if self.system_prompt:
            messages.append(AIMessage(role="system", content=self.system_prompt))

        # Добавляем сообщение пользователя
        messages.append(AIMessage(role="user", content=user_message))

        return messages

    @abstractmethod
    def test_connection(self) -> bool:
        """Тестирование соединения с ИИ.

        Returns:
            True если соединение успешно, False иначе
        """
        pass
