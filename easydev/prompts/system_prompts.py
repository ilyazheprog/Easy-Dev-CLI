"""Системные промпты для различных ролей ИИ в Easy Dev CLI."""

import yaml
from pathlib import Path
from typing import Dict, Any

# Путь к директории с промптами
PROMPTS_DIR = Path(__file__).parent

def _load_yaml_file(filename: str) -> Dict[str, Any]:
    """Загрузка YAML файла с промптами."""
    file_path = PROMPTS_DIR / filename
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Ошибка загрузки {filename}: {e}")
        return {}

# Загружаем промпты из YAML файлов
_roles_data = _load_yaml_file('roles.yaml')
_methods_data = _load_yaml_file('methods.yaml')
_autocomplete_data = _load_yaml_file('autocomplete.yaml')
_tasks_data = _load_yaml_file('tasks.yaml')

# Извлекаем промпты из загруженных данных
DEFAULT_ROLES = {
    role: data['prompt'] 
    for role, data in _roles_data.get('roles', {}).items()
}

METHOD_PROMPTS = {
    method: data.get('template') or data.get('templates', {})
    for method, data in _methods_data.get('methods', {}).items()
}

AUTOCOMPLETE_CONTEXT_PROMPTS = {
    context: data['prompt']
    for context, data in _autocomplete_data.get('autocomplete', {}).items()
    if isinstance(data, dict) and 'prompt' in data
}

TASK_PROMPTS = {
    task: data['prompt']
    for task, data in _tasks_data.get('tasks', {}).items()
}

# Fallback к минимальным промптам если YAML не загрузился
if not DEFAULT_ROLES:
    DEFAULT_ROLES = {
        "autocomplete": "Ты эксперт по автодополнению кода. Отвечай только кодом, максимум 1-3 строки.",
        "refactor": "Ты эксперт по рефакторингу. Улучшай код, сохраняя функциональность.",
        "review": "Ты код-ревьюер. Находи проблемы и предлагай решения.",
        "debug": "Ты отладчик. Находи и исправляй ошибки в коде.",
        "test": "Ты эксперт по тестированию. Создавай comprehensive тесты.",
        "document": "Ты технический писатель. Создавай четкую документацию.",
        "explain": "Ты mentor. Объясняй код простым языком.",
        "optimize": "Ты эксперт по оптимизации. Ускоряй код и находи bottlenecks.",
        "security": "Ты security эксперт. Находи уязвимости и предлагай защиту."
    }

if not METHOD_PROMPTS:
    METHOD_PROMPTS = {
        "generate_code": {"with_language": "Напиши код на {language}:\n{prompt}", "without_language": "Напиши код:\n{prompt}"},
        "refactor_code": "Рефактор кода: {instructions}\n\nКод:\n{code}",
        "debug_code": {"base": "Найди ошибки:", "code_section": "\nКод: {code}", "error_section": "\nОшибка: {error_log}"},
        "explain_code": "Объясни код:\n{code}",
        "generate_documentation": {"with_language": "Документация для {language}:", "without_language": "Документация:", "code_section": "\n{code}"},
        "generate_tests": {"with_framework": "Тесты с {framework}:", "without_framework": "Тесты:", "code_section": "\n{code}"},
        "review_code": {"base": "Ревью кода:", "code_section": "\n{code}", "guidelines_section": "\nСтандарты: {guidelines}"}
    }

if not AUTOCOMPLETE_CONTEXT_PROMPTS:
    AUTOCOMPLETE_CONTEXT_PROMPTS = {
        "function_start": "Дополни функцию. Только код.",
        "class_method": "Метод класса. Только код.",
        "loop_body": "Тело цикла. Только код.",
        "condition_body": "Условный блок. Только код.",
        "import_statement": "Импорт. Только код.",
        "variable_assignment": "Присваивание. Только код.",
        "function_body": "Тело функции. Только код."
    }

if not TASK_PROMPTS:
    TASK_PROMPTS = {
        "code_generation": "Генерируй качественный код.",
        "api_design": "Проектируй RESTful API.",
        "database_design": "Проектируй схему БД.",
        "cli_design": "Создавай CLI интерфейсы."
    }

def get_role_prompt(role: str) -> str:
    """Получить промпт для роли.
    
    Args:
        role: Название роли
        
    Returns:
        Текст промпта или пустая строка если роль не найдена
    """
    return DEFAULT_ROLES.get(role, "")

def get_task_prompt(task: str) -> str:
    """Получить промпт для задачи.
    
    Args:
        task: Название задачи
        
    Returns:
        Текст промпта или пустая строка если задача не найдена
    """
    return TASK_PROMPTS.get(task, "")

def get_autocomplete_prompt(context_type: str) -> str:
    """Получить промпт для автодополнения по типу контекста.
    
    Args:
        context_type: Тип контекста кода
        
    Returns:
        Текст промпта или базовый промпт для автодополнения
    """
    return AUTOCOMPLETE_CONTEXT_PROMPTS.get(context_type, DEFAULT_ROLES["autocomplete"])

def list_available_roles() -> list:
    """Получить список доступных ролей."""
    return list(DEFAULT_ROLES.keys())

def list_available_tasks() -> list:
    """Получить список доступных задач."""
    return list(TASK_PROMPTS.keys())

def get_method_prompt(method: str, **kwargs) -> str:
    """Получить промпт для метода AI провайдера.
    
    Args:
        method: Название метода
        **kwargs: Параметры для форматирования промпта
        
    Returns:
        Отформатированный промпт
    """
    prompt_template = METHOD_PROMPTS.get(method)
    if not prompt_template:
        return ""
    
    if isinstance(prompt_template, str):
        # Простой строковый промпт
        return prompt_template.format(**kwargs)
    elif isinstance(prompt_template, dict):
        # Сложный промпт с условиями
        return _build_complex_prompt(method, prompt_template, **kwargs)
    
    return ""

def _build_complex_prompt(method: str, template: dict, **kwargs) -> str:
    """Построить сложный промпт из шаблона.
    
    Args:
        method: Название метода
        template: Шаблон промпта
        **kwargs: Параметры для форматирования
        
    Returns:
        Собранный промпт
    """
    if method == "generate_code":
        if kwargs.get("language"):
            return template["with_language"].format(**kwargs)
        else:
            return template["without_language"].format(**kwargs)
    
    elif method == "debug_code":
        parts = [template["base"]]
        if kwargs.get("code"):
            parts.append(template["code_section"].format(**kwargs))
        if kwargs.get("error_log"):
            parts.append(template["error_section"].format(**kwargs))
        parts.append(template["instruction"])
        return "".join(parts)
    
    elif method == "generate_documentation":
        if kwargs.get("language"):
            prompt = template["with_language"].format(**kwargs)
        else:
            prompt = template["without_language"]
        prompt += template["code_section"].format(**kwargs)
        return prompt
    
    elif method == "generate_tests":
        if kwargs.get("framework"):
            prompt = template["with_framework"].format(**kwargs)
        else:
            prompt = template["without_framework"]
        prompt += template["code_section"].format(**kwargs)
        return prompt
    
    elif method == "review_code":
        parts = [template["base"]]
        if kwargs.get("code"):
            parts.append(template["code_section"].format(**kwargs))
        if kwargs.get("guidelines"):
            parts.append(template["guidelines_section"].format(**kwargs))
        parts.append(template["instruction"])
        return "".join(parts)
    
    return ""
