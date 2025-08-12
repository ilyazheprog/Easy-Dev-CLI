"""Промпты для ИИ в Easy Dev CLI."""

from .system_prompts import (
    DEFAULT_ROLES,
    TASK_PROMPTS,
    METHOD_PROMPTS,
    AUTOCOMPLETE_CONTEXT_PROMPTS,
    get_role_prompt,
    get_task_prompt,
    get_method_prompt,
    get_autocomplete_prompt,
    list_available_roles,
    list_available_tasks,
)

__all__ = [
    "DEFAULT_ROLES",
    "TASK_PROMPTS", 
    "METHOD_PROMPTS",
    "AUTOCOMPLETE_CONTEXT_PROMPTS",
    "get_role_prompt",
    "get_task_prompt",
    "get_method_prompt",
    "get_autocomplete_prompt",
    "list_available_roles",
    "list_available_tasks",
]
