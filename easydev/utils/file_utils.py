"""Утилиты для работы с файлами."""

import os
from pathlib import Path
from typing import Optional


def read_file_content(file_path: str) -> str:
    """Чтение содержимого файла.

    Args:
        file_path: Путь к файлу

    Returns:
        Содержимое файла

    Raises:
        FileNotFoundError: Если файл не найден
        IOError: Если ошибка чтения файла
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        # Попытка чтения с другой кодировкой
        with open(file_path, "r", encoding="latin-1") as f:
            return f.read()


def write_file_content(file_path: str, content: str, create_dirs: bool = True) -> None:
    """Запись содержимого в файл.

    Args:
        file_path: Путь к файлу
        content: Содержимое для записи
        create_dirs: Создавать ли директории если они не существуют

    Raises:
        IOError: Если ошибка записи файла
    """
    if create_dirs:
        ensure_directory(os.path.dirname(file_path))

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def ensure_directory(dir_path: str) -> None:
    """Создание директории если она не существует.

    Args:
        dir_path: Путь к директории
    """
    if dir_path:  # Проверка на пустую строку
        Path(dir_path).mkdir(parents=True, exist_ok=True)


def get_project_config_path(start_path: Optional[str] = None) -> Optional[str]:
    """Поиск файла конфигурации проекта .easy-dev/config.json.

    Args:
        start_path: Путь для начала поиска (по умолчанию текущая директория)

    Returns:
        Путь к файлу конфигурации проекта или None если не найден
    """
    if start_path is None:
        start_path = os.getcwd()

    current_path = Path(start_path).resolve()

    # Поиск вверх по директориям
    while current_path != current_path.parent:
        config_path = current_path / ".easy-dev" / "config.json"
        if config_path.exists():
            return str(config_path)
        current_path = current_path.parent

    return None


def extract_code_from_response(response: str) -> str:
    """Извлечение кода из ответа ИИ.

    Удаляет markdown блоки кода и оставляет только код.

    Args:
        response: Ответ от ИИ

    Returns:
        Извлеченный код
    """
    lines = response.strip().split("\n")

    # Поиск блоков кода в markdown
    in_code_block = False
    code_lines = []

    for line in lines:
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue

        if in_code_block:
            code_lines.append(line)

    # Если нашли блоки кода, возвращаем их
    if code_lines:
        return "\n".join(code_lines)

    # Иначе возвращаем весь ответ
    return response
