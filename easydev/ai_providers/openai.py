"""OpenAI провайдер для Easy Dev CLI."""

import requests
import json
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, AsyncGenerator
from .base import BaseAIProvider, AIResponse, AIMessage


class OpenAIProvider(BaseAIProvider):
    """Провайдер для OpenAI API."""

    def __init__(self, config: Dict[str, Any], api_key: str, role: Optional[str] = None):
        """Инициализация OpenAI провайдера.

        Args:
            config: Конфигурация провайдера
            api_key: API ключ OpenAI
            role: Роль для специализированного поведения
        """
        super().__init__(config, role)
        self.api_key = api_key
        self.base_url = config.get("url", "https://api.openai.com/v1/chat/completions")
        self.model = config.get("model_name", "gpt-3.5-turbo")

        # Параметры по умолчанию
        self.default_params = {
            "temperature": 0.7,
            "max_tokens": 1500,
            "top_p": 1.0,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0,
        }
        self.default_params.update(self.parameters)

    def _make_request(self, messages: List[Dict[str, str]], **kwargs) -> AIResponse:
        """Выполнение запроса к OpenAI API.

        Args:
            messages: Список сообщений
            **kwargs: Дополнительные параметры

        Returns:
            Ответ от ИИ
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Объединение параметров
        params = self.default_params.copy()
        params.update(kwargs)

        data = {"model": self.model, "messages": messages, **params}

        try:
            response = requests.post(
                self.base_url, headers=headers, json=data, timeout=60
            )
            response.raise_for_status()

            result = response.json()

            return AIResponse(
                content=result["choices"][0]["message"]["content"],
                usage=result.get("usage"),
                model=result.get("model"),
                finish_reason=result["choices"][0].get("finish_reason"),
            )

        except requests.exceptions.RequestException as e:
            raise Exception(f"Ошибка запроса к OpenAI API: {e}")
        except KeyError as e:
            raise Exception(f"Неожиданный формат ответа от OpenAI API: {e}")

    def generate_text(self, prompt: str, **kwargs) -> AIResponse:
        """Генерация текста по промпту.

        Args:
            prompt: Текстовый промпт
            **kwargs: Дополнительные параметры

        Returns:
            Ответ от ИИ
        """
        # Используем базовый метод для подготовки сообщений с системным промптом
        ai_messages = self._prepare_messages(prompt)

        # Конвертируем в формат OpenAI
        messages = [{"role": msg.role, "content": msg.content} for msg in ai_messages]

        return self._make_request(messages, **kwargs)

    def chat(self, messages: List[AIMessage], **kwargs) -> AIResponse:
        """Чат с ИИ используя список сообщений.

        Args:
            messages: Список сообщений
            **kwargs: Дополнительные параметры

        Returns:
            Ответ от ИИ
        """
        formatted_messages = [
            {"role": msg.role, "content": msg.content} for msg in messages
        ]

        return self._make_request(formatted_messages, **kwargs)

    def test_connection(self) -> bool:
        """Тестирование соединения с OpenAI API.

        Returns:
            True если соединение успешно, False иначе
        """
        try:
            response = self.generate_text("Тест соединения", max_tokens=10)
            return response.content is not None
        except Exception:
            return False

    async def generate_text_stream(
        self, prompt: str, **kwargs
    ) -> AsyncGenerator[str, None]:
        """Потоковая генерация текста по промпту.

        Args:
            prompt: Текстовый промпт
            **kwargs: Дополнительные параметры

        Yields:
            Фрагменты ответа от ИИ
        """
        # Используем базовый метод для подготовки сообщений с системным промптом
        ai_messages = self._prepare_messages(prompt)

        # Конвертируем в формат OpenAI
        messages = [{"role": msg.role, "content": msg.content} for msg in ai_messages]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Объединение параметров
        params = self.default_params.copy()
        params.update(kwargs)
        params["stream"] = True  # Включаем потоковый режим

        data = {"model": self.model, "messages": messages, **params}

        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.base_url,
                headers=headers,
                json=data,
                timeout=aiohttp.ClientTimeout(total=300),
            ) as response:
                response.raise_for_status()

                async for line in response.content:
                    line = line.decode("utf-8").strip()

                    if line.startswith("data: "):
                        data_str = line[6:]  # Убираем 'data: '

                        if data_str == "[DONE]":
                            break

                        try:
                            chunk_data = json.loads(data_str)
                            if (
                                "choices" in chunk_data
                                and len(chunk_data["choices"]) > 0
                            ):
                                delta = chunk_data["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue
