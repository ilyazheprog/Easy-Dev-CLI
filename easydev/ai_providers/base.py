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

    def __init__(self, config: Dict[str, Any]):
        """Инициализация провайдера.

        Args:
            config: Конфигурация провайдера
        """
        self.config = config
        self.name = config.get("name", "unknown")
        self.model_name = config.get("model_name")
        self.system_prompt = config.get("system_prompt")
        self.parameters = config.get("parameters", {})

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
        if language:
            full_prompt = f"Напиши код на {language}:\n{prompt}"
        else:
            full_prompt = f"Напиши код:\n{prompt}"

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
        full_prompt = f"""Рефактор следующего кода согласно инструкции: {prompt}

Исходный код:
```
{code}
```

Предоставь только рефакторинг кода без дополнительных объяснений."""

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
        prompt_parts = ["Найди и исправь ошибки в следующем коде:"]
        prompt_parts.append(f"\nКод:\n```\n{code}\n```")

        if error_log:
            prompt_parts.append(f"\nЛог ошибки:\n```\n{error_log}\n```")

        prompt_parts.append("\nПредоставь исправленный код и объяснение проблемы.")

        return self.generate_text("\n".join(prompt_parts), **kwargs)

    def explain_code(self, code: str, **kwargs) -> AIResponse:
        """Объяснение кода.

        Args:
            code: Код для объяснения
            **kwargs: Дополнительные параметры

        Returns:
            Ответ с объяснением
        """
        prompt = f"""Объясни следующий код:

```
{code}
```

Предоставь подробное объяснение того, что делает этот код."""

        return self.generate_text(prompt, **kwargs)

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
        if language:
            prompt = f"Создай документацию для следующего {language} кода в соответствующем формате (docstring для Python, JSDoc для JavaScript и т.д.):"
        else:
            prompt = "Создай документацию для следующего кода:"

        prompt += f"\n\n```\n{code}\n```"

        return self.generate_text(prompt, **kwargs)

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
        if framework:
            prompt = f"Создай юнит-тесты для следующего кода используя {framework}:"
        else:
            prompt = "Создай юнит-тесты для следующего кода:"

        prompt += f"\n\n```\n{code}\n```"

        return self.generate_text(prompt, **kwargs)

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
        prompt_parts = ["Проведи ревью следующего кода:"]
        prompt_parts.append(f"\n```\n{code}\n```")

        if guidelines:
            prompt_parts.append(f"\nРуководства/стандарты:\n{guidelines}")

        prompt_parts.append(
            "\nПредоставь конструктивную критику и предложения по улучшению."
        )

        return self.generate_text("\n".join(prompt_parts), **kwargs)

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
