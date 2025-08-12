"""Утилиты для работы с ответами ИИ."""

import re
from typing import Optional, Tuple


def is_response_incomplete(content: str) -> Tuple[bool, Optional[str]]:
    """Определяет, является ли ответ неполным.

    Args:
        content: Содержимое ответа от ИИ

    Returns:
        Tuple[bool, Optional[str]]: (является_неполным, причина)
    """
    if not content.strip():
        return False, None

    # Проверка на незакрытые блоки кода
    if content.count("```") % 2 != 0:
        return True, "Незакрытый блок кода (```)"

    # Проверка на незакрытые скобки в коде
    open_brackets = content.count("(") - content.count(")")
    open_square = content.count("[") - content.count("]")
    open_curly = content.count("{") - content.count("}")

    if open_brackets > 2 or open_square > 2 or open_curly > 2:
        return (
            True,
            f"Незакрытые скобки: () {open_brackets}, [] {open_square}, {{}} {open_curly}",
        )

    # Проверка на обрыв в середине функции/класса
    lines = content.strip().split("\n")
    last_lines = lines[-5:] if len(lines) >= 5 else lines

    for line in last_lines:
        # Если последние строки содержат определения без тела
        if re.match(r"^\s*(def|class|if|for|while|try|with)\s+.*:$", line.strip()):
            return True, "Обрыв в определении функции/класса"

        # Если есть незавершенные комментарии
        if (
            line.strip().endswith("# ")
            or line.strip().endswith('"""')
            or line.strip().endswith("'''")
        ):
            return True, "Незавершенный комментарий"

    # Проверка на обрыв в середине предложения
    last_line = lines[-1].strip() if lines else ""
    if last_line and not last_line.endswith(
        (".", "!", "?", ":", "}", ")", "]", "`", '"', "'")
    ):
        # Исключения: строки кода, которые могут не заканчиваться точкой
        if not re.match(r"^\s*(return|import|from|#|\/\/)", last_line):
            return True, "Обрыв в середине предложения"

    # Проверка на прерывание в примерах использования
    if '# print(f"' in content and not content.rstrip().endswith((")", '"', "'")):
        return True, "Обрыв в примере использования"

    return False, None


def create_continuation_prompt(original_prompt: str, partial_content: str) -> str:
    """Создает промпт для продолжения генерации.

    Args:
        original_prompt: Исходный промпт пользователя
        partial_content: Частичный ответ, который нужно продолжить

    Returns:
        str: Промпт для продолжения
    """
    # Берем последние 500 символов для контекста
    context_length = 500
    if len(partial_content) > context_length:
        context = "..." + partial_content[-context_length:]
    else:
        context = partial_content

    return f"""Продолжи генерацию кода с того места, где остановился. 

Исходный запрос: {original_prompt}

Уже сгенерированная часть (конец):
{context}

ВАЖНО: 
- Продолжи точно с того места, где прервался
- НЕ дублируй уже написанный код
- Завершить все незакрытые блоки и функции
- Дополни примеры использования если они не закончены
- Закрой все открытые скобки и блоки кода"""


def merge_continued_response(original: str, continuation: str) -> str:
    """Объединяет исходный ответ с продолжением.

    Args:
        original: Исходный (неполный) ответ
        continuation: Продолжение ответа

    Returns:
        str: Объединенный ответ
    """
    # Удаляем возможные дубли в начале продолжения
    original_lines = original.split("\n")
    continuation_lines = continuation.split("\n")

    # Находим место соединения
    if len(original_lines) > 3:
        last_original_lines = original_lines[-3:]

        # Ищем пересечение
        for i, cont_line in enumerate(
            continuation_lines[:10]
        ):  # Проверяем первые 10 строк
            if any(
                orig_line.strip() == cont_line.strip()
                for orig_line in last_original_lines
            ):
                # Найдено пересечение, берем продолжение с этой точки
                continuation = "\n".join(continuation_lines[i + 1 :])
                break

    # Соединяем без лишних переносов
    if original.endswith("\n"):
        return original + continuation
    else:
        return original + "\n" + continuation
