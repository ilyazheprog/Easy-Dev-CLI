# Быстрый старт Easy Dev CLI

## Установка

1. Клонируйте репозиторий:
```bash
git clone <repository-url>
cd easy_dev_cli
```

2. Установите зависимости с помощью uv:
```bash
# Создание виртуального окружения и установка зависимостей
uv sync

# Или для разработки с dev-зависимостями
uv sync --dev

# Установка в editable режиме
uv pip install -e .
```

## Настройка

### Уровни конфигурации

Easy Dev CLI поддерживает два уровня конфигурации:

1. **Глобальная конфигурация** (`~/.easy-dev/config.json`) - применяется ко всем проектам
2. **Проектная конфигурация** (`.easy-dev/config.json` в корне проекта) - применяется только к текущему проекту

Проектная конфигурация имеет приоритет над глобальной.

### Инициализация конфигурации

```bash
# Создание глобальной конфигурации
uv run python main.py config init --global

# Создание проектной конфигурации (в текущей директории)
uv run python main.py config init

# Создание проектной конфигурации в указанной директории
uv run python main.py config init --project-dir /path/to/project
```

### Информация о конфигурации

```bash
# Посмотреть какая конфигурация активна
uv run python main.py config info

# Переключиться на глобальную конфигурацию
uv run python main.py config switch --global

# Переключиться на проектную конфигурацию
uv run python main.py config switch --project
```

### Добавление OpenAI модели

1. Получите API ключ OpenAI от https://platform.openai.com/api-keys

2. Установите переменную окружения:
```bash
export OPENAI_API_KEY="your-api-key-here"
```

3. Добавьте модель в конфигурацию:

**Вариант A: через переменную окружения (рекомендуется)**
```bash
# Если установлено в систему
easy-dev-cli config add-ai gpt-4 \
  --type api-based \
  --url https://api.openai.com/v1/chat/completions \
  --api-key-env OPENAI_API_KEY \
  --model-name gpt-4 \
  --description "OpenAI GPT-4 model" \
  --temperature 0.7 \
  --max-tokens 1500

# Или через uv run
uv run python main.py config add-ai gpt-4 \
  --type api-based \
  --url https://api.openai.com/v1/chat/completions \
  --api-key-env OPENAI_API_KEY \
  --model-name gpt-4 \
  --description "OpenAI GPT-4 model" \
  --temperature 0.7 \
  --max-tokens 1500
```

**Вариант B: прямой API ключ (удобнее, но менее безопасно)**
```bash
# Через uv run
uv run python main.py config add-ai gpt-4 \
  --type api-based \
  --url https://api.openai.com/v1/chat/completions \
  --api-key "sk-your-actual-api-key-here" \
  --model-name gpt-4 \
  --description "OpenAI GPT-4 model" \
  --temperature 0.7 \
  --max-tokens 1500
```

4. Установите модель по умолчанию:
```bash
# Если установлено в систему
easy-dev-cli config set-default gpt-4

# Или через uv run
uv run python main.py config set-default gpt-4
```

5. Протестируйте соединение:
```bash
# Если установлено в систему
easy-dev-cli config test-ai gpt-4

# Или через uv run
uv run python main.py config test-ai gpt-4
```

### Управление системными промптами

Системные промпты позволяют настроить поведение ИИ для конкретных задач:

```bash
# Установка системного промпта
uv run python main.py config set-system-prompt gpt-4 \
  --prompt "Ты опытный Python разработчик. Всегда добавляй type hints и docstrings."

# Загрузка промпта из файла
uv run python main.py config set-system-prompt gpt-4 --file system_prompt.txt

# Просмотр текущего системного промпта
uv run python main.py config show-system-prompt gpt-4

# Очистка системного промпта
uv run python main.py config set-system-prompt gpt-4 --clear
```

**Примеры системных промптов:**

**Для кодирования:**
```
Ты опытный программист. Всегда пиши чистый, читаемый код с комментариями. 
Используй best practices и современные подходы. Добавляй type hints для Python 
и docstrings для всех функций.
```

**Для ревью кода:**
```
Ты строгий код-ревьюер. Обращай внимание на безопасность, производительность, 
читаемость и соответствие стандартам. Предлагай конкретные улучшения.
```

**Для документации:**
```
Ты технический писатель. Создавай понятную документацию с примерами. 
Объясняй сложные концепции простым языком.
```

### Ручное редактирование конфигурации

Вы также можете редактировать конфигурацию напрямую, изменяя JSON файлы:

#### Структура файла конфигурации

```json
{
  "default_ai": "gpt-4",
  "ai_models": [
    {
      "name": "gpt-4",
      "type": "api-based",
      "url": "https://api.openai.com/v1/chat/completions",
      "api_key_env": "OPENAI_API_KEY",
      "model_name": "gpt-4",
      "description": "OpenAI GPT-4 model",
      "parameters": {
        "temperature": 0.7,
        "max_tokens": 1500,
        "top_p": 1.0
      }
    },
    {
      "name": "gpt-3.5-turbo",
      "type": "api-based", 
      "url": "https://api.openai.com/v1/chat/completions",
      "api_key_env": "OPENAI_API_KEY",
      "model_name": "gpt-3.5-turbo",
      "description": "OpenAI GPT-3.5 Turbo",
      "parameters": {
        "temperature": 0.5,
        "max_tokens": 1000
      }
    },
    {
      "name": "llama2-local",
      "type": "local-ollama",
      "base_url": "http://localhost:11434/api/generate",
      "model_name": "llama2",
      "description": "Local Llama2 via Ollama",
      "parameters": {
        "temperature": 0.8,
        "top_p": 0.9,
        "top_k": 40
      }
    }
  ],
  "cli_settings": {
    "log_level": "INFO",
    "cache_enabled": true,
    "cache_dir": null
  }
}
```

#### Описание полей

**Корневые поля:**
- `default_ai` - имя ИИ-модели, используемой по умолчанию
- `ai_models` - массив конфигураций ИИ-моделей
- `cli_settings` - общие настройки CLI

**Поля ИИ-модели:**
- `name` *(обязательно)* - уникальное имя модели
- `type` *(обязательно)* - тип модели:
  - `"api-based"` - для OpenAI, Anthropic и других API
  - `"local-ollama"` - для локальных моделей через Ollama
  - `"local-llama-cpp"` - для моделей через llama.cpp
- `url` - URL API (для `api-based`)
- `base_url` - базовый URL (для локальных моделей)
- `api_key_env` - имя переменной окружения с API ключом (рекомендуется)
- `api_key` - API ключ напрямую (удобнее, но менее безопасно)
- `model_name` - имя модели для API или локального провайдера
- `description` - описание модели (опционально)
- `system_prompt` - системный промпт для настройки поведения ИИ (опционально)
- `parameters` - дополнительные параметры модели:
  - `temperature` - креативность (0.0-2.0)
  - `max_tokens` - максимум токенов в ответе
  - `top_p` - nucleus sampling (0.0-1.0)
  - `top_k` - top-k sampling (только для некоторых моделей)

**CLI настройки:**
- `log_level` - уровень логирования (`"DEBUG"`, `"INFO"`, `"WARNING"`, `"ERROR"`)
- `cache_enabled` - включение кэширования (`true`/`false`)
- `cache_dir` - директория кэша (если `null`, используется по умолчанию)

#### Примеры добавления моделей

**OpenAI GPT-4 (через переменную окружения):**
```json
{
  "name": "gpt-4",
  "type": "api-based",
  "url": "https://api.openai.com/v1/chat/completions",
  "api_key_env": "OPENAI_API_KEY",
  "model_name": "gpt-4",
  "description": "OpenAI GPT-4",
  "parameters": {
    "temperature": 0.7,
    "max_tokens": 2000
  }
}
```

**OpenAI GPT-4 (прямой API ключ):**
```json
{
  "name": "gpt-4",
  "type": "api-based",
  "url": "https://api.openai.com/v1/chat/completions",
  "api_key": "sk-your-actual-api-key-here",
  "model_name": "gpt-4",
  "description": "OpenAI GPT-4",
  "parameters": {
    "temperature": 0.7,
    "max_tokens": 2000
  }
}
```

**OpenAI GPT-4 с системным промптом для кодирования:**
```json
{
  "name": "gpt-4-coder",
  "type": "api-based",
  "url": "https://api.openai.com/v1/chat/completions",
  "api_key": "sk-your-actual-api-key-here",
  "model_name": "gpt-4",
  "description": "GPT-4 настроенный для кодирования",
  "system_prompt": "Ты опытный программист. Всегда пиши чистый, читаемый код с комментариями. Используй best practices и современные подходы. Добавляй type hints для Python и docstrings для всех функций.",
  "parameters": {
    "temperature": 0.3,
    "max_tokens": 2000
  }
}
```

**Anthropic Claude:**
```json
{
  "name": "claude-3",
  "type": "api-based",
  "url": "https://api.anthropic.com/v1/messages",
  "api_key_env": "ANTHROPIC_API_KEY",
  "model_name": "claude-3-sonnet-20240229",
  "description": "Anthropic Claude 3 Sonnet",
  "parameters": {
    "temperature": 0.6,
    "max_tokens": 1500
  }
}
```

**Локальная модель через Ollama:**
```json
{
  "name": "codellama-local",
  "type": "local-ollama",
  "base_url": "http://localhost:11434/api/generate",
  "model_name": "codellama:7b",
  "description": "Local CodeLlama for coding",
  "parameters": {
    "temperature": 0.3,
    "top_p": 0.9
  }
}
```

#### Редактирование конфигурации

```bash
# Редактирование глобальной конфигурации
nano ~/.easy-dev/config.json

# Редактирование проектной конфигурации
nano .easy-dev/config.json

# Проверка корректности после редактирования
uv run python main.py config list-ai
```

### Готовые конфигурации для популярных ИИ

#### Полная конфигурация с несколькими провайдерами

```json
{
  "default_ai": "gpt-4",
  "ai_models": [
    {
      "name": "gpt-4",
      "type": "api-based",
      "url": "https://api.openai.com/v1/chat/completions",
      "api_key_env": "OPENAI_API_KEY",
      "model_name": "gpt-4",
      "description": "OpenAI GPT-4 - самая мощная модель",
      "parameters": {
        "temperature": 0.7,
        "max_tokens": 2000
      }
    },
    {
      "name": "gpt-3.5-turbo",
      "type": "api-based",
      "url": "https://api.openai.com/v1/chat/completions", 
      "api_key_env": "OPENAI_API_KEY",
      "model_name": "gpt-3.5-turbo",
      "description": "OpenAI GPT-3.5 - быстрая и экономичная",
      "parameters": {
        "temperature": 0.5,
        "max_tokens": 1500
      }
    },
    {
      "name": "claude-3-sonnet",
      "type": "api-based",
      "url": "https://api.anthropic.com/v1/messages",
      "api_key_env": "ANTHROPIC_API_KEY",
      "model_name": "claude-3-sonnet-20240229",
      "description": "Anthropic Claude 3 Sonnet",
      "parameters": {
        "temperature": 0.6,
        "max_tokens": 1500
      }
    },
    {
      "name": "codellama",
      "type": "local-ollama",
      "base_url": "http://localhost:11434/api/generate",
      "model_name": "codellama:7b",
      "description": "CodeLlama для программирования",
      "parameters": {
        "temperature": 0.2,
        "top_p": 0.9
      }
    }
  ],
  "cli_settings": {
    "log_level": "INFO",
    "cache_enabled": true,
    "cache_dir": null
  }
}
```

#### Только OpenAI (минимальная с прямым ключом)

```json
{
  "default_ai": "gpt-4",
  "ai_models": [
    {
      "name": "gpt-4",
      "type": "api-based",
      "url": "https://api.openai.com/v1/chat/completions",
      "api_key": "sk-your-actual-api-key-here",
      "model_name": "gpt-4"
    }
  ],
  "cli_settings": {
    "log_level": "INFO",
    "cache_enabled": true
  }
}
```

#### Только OpenAI (через переменную окружения)

```json
{
  "default_ai": "gpt-4",
  "ai_models": [
    {
      "name": "gpt-4",
      "type": "api-based",
      "url": "https://api.openai.com/v1/chat/completions",
      "api_key_env": "OPENAI_API_KEY",
      "model_name": "gpt-4"
    }
  ],
  "cli_settings": {
    "log_level": "INFO",
    "cache_enabled": true
  }
}
```

#### Только локальные модели

```json
{
  "default_ai": "llama2",
  "ai_models": [
    {
      "name": "llama2",
      "type": "local-ollama",
      "base_url": "http://localhost:11434/api/generate",
      "model_name": "llama2:13b",
      "description": "Llama2 13B для общих задач",
      "parameters": {
        "temperature": 0.7,
        "top_p": 0.9
      }
    },
    {
      "name": "codellama",
      "type": "local-ollama",
      "base_url": "http://localhost:11434/api/generate", 
      "model_name": "codellama:7b",
      "description": "CodeLlama для программирования",
      "parameters": {
        "temperature": 0.2
      }
    }
  ],
  "cli_settings": {
    "log_level": "INFO",
    "cache_enabled": true
  }
}
```

### Переменные окружения

Не забудьте настроить переменные окружения для API ключей:

```bash
# ~/.bashrc или ~/.zshrc
export OPENAI_API_KEY="your-openai-key-here"
export ANTHROPIC_API_KEY="your-anthropic-key-here"
export GOOGLE_API_KEY="your-google-key-here"

# Применить изменения
source ~/.bashrc
```

Или создайте файл `.env` в корне проекта:
```bash
# .env
OPENAI_API_KEY=your-openai-key-here
ANTHROPIC_API_KEY=your-anthropic-key-here
```

## Основные команды

### Генерация кода (потоковый режим по умолчанию)
```bash
# Простая генерация
easy-dev-cli code "напиши функцию для сортировки списка" --lang python

# С контекстом
easy-dev-cli code "добавь логирование в эту функцию" --context main.py --output updated_main.py

# Сохранение в файл с подтверждением
easy-dev-cli code "создай REST API для пользователей" --lang python --output api.py

# Сохранение без подтверждений (автоматически)
easy-dev-cli code "создай утилиты" --lang python --output utils.py --force

# Отключение потокового режима (если нужен обычный режим)
uv run python main.py code code "создай функцию" --lang python --no-stream
```

### Рефакторинг
```bash
# Рефакторинг файла с резервной копией и подтверждением
easy-dev-cli refactor old_code.py "оптимизируй производительность" --backup

# Автоматический рефакторинг без подтверждений
easy-dev-cli refactor legacy.py "добавь type hints" --backup --force

# Отключение потокового режима
easy-dev-cli refactor main.py "улучши код" --no-stream

# Сохранение в новый файл
easy-dev-cli refactor legacy.js "модернизируй под ES6+" --output modern.js
```

### Отладка
```bash
# Анализ кода на ошибки
easy-dev-cli debug problematic.py

# С логом ошибки
easy-dev-cli debug app.py --log error.log
```

### Объяснение кода
```bash
# Объяснение всего файла
easy-dev-cli explain complex_algorithm.py

# Объяснение части файла
easy-dev-cli explain server.py --lines 50-100
```

### Код-ревью
```bash
# Базовое ревью
easy-dev-cli review my_module.py

# С руководствами
easy-dev-cli review api.py --guidelines coding_standards.txt
```

### Генерация тестов
```bash
# Генерация тестов с подтверждением
easy-dev-cli test calculator.py --framework pytest --output test_calculator.py

# Автоматическая генерация тестов
easy-dev-cli test calculator.py --framework pytest --output test_calculator.py --force

# Отключение потокового режима
easy-dev-cli test api.py --no-stream
```

### Потоковый режим по умолчанию

**🌊 Easy Dev CLI теперь использует потоковый режим по умолчанию!**

**Преимущества потокового режима:**
- ✅ Мгновенная обратная связь от ИИ
- ✅ Видно как генерируется код в реальном времени
- ✅ Лучший пользовательский опыт для длинных ответов
- ✅ Возможность остановить генерацию если нужно

**Отключение потокового режима:**
```bash
# Любая команда с флагом --no-stream
uv run python main.py code code "функция" --no-stream
uv run python main.py code refactor file.py "улучши" --no-stream
uv run python main.py code test file.py --no-stream
```

**Автоматическое продолжение:**
```bash
# Автоматически продолжать генерацию без вопросов при обрыве
easy-dev-cli code "сложная функция" --auto-continue
```

### Механика продолжения генерации

**🔄 Автоматическое определение неполных ответов:**

Easy Dev CLI автоматически определяет когда ответ ИИ обрывается и предлагает продолжить:

- ❌ **Незакрытые блоки кода** (```)
- ❌ **Незакрытые скобки** `()`, `[]`, `{}`
- ❌ **Обрыв в середине функции/класса**
- ❌ **Незавершенные комментарии**
- ❌ **Обрыв в середине предложения**

**💬 Интерактивное продолжение:**
```
⚠️  Ответ кажется неполным (Незакрытый блок кода (```))
🔄 Продолжить генерацию? [Y/n]: y
⏳ Продолжаю генерацию...
```

**⚙️ Настройки:**
- **Максимум попыток:** 3 попытки продолжения
- **Умное объединение:** Автоматическое соединение частей ответа
- **Контекст:** Передача последних 500 символов для плавного продолжения

### Интерактивные подтверждения

По умолчанию Easy Dev CLI показывает превью изменений и запрашивает подтверждения при:
- Сохранении кода в файл
- Рефакторинге с резервной копией
- Генерации тестов в файл

**Флаг `--force`** позволяет пропустить все подтверждения для автоматической работы.

**При рефакторинге с `--backup`:**
1. Показывается превью изменений
2. Запрашивается подтверждение применения
3. После применения предлагается удалить резервную копию
4. При отмене - резервная копия автоматически удаляется

### Генерация документации
```bash
# Генерация документации
easy-dev-cli doc my_class.py --lang python --output docs.md
```

### Умные подсказки кода (автокомплит)

**🧠 ИИ-автокомплит на основе контекста файла:**

```bash
# Подсказки для конкретной позиции в файле
easy-dev-cli code complete main.py 42

# Указание позиции курсора в строке
easy-dev-cli code complete utils.py 120 --column 15

# Несколько вариантов подсказок
easy-dev-cli code complete api.py 85 --suggestions 5

# Без потокового режима
easy-dev-cli code complete file.py 25 --no-stream
```

**🎯 Умный анализ контекста:**
- **Функции:** Анализ аргументов, возвращаемых типов, контекста
- **Классы:** Понимание наследования и методов  
- **Импорты:** Учет доступных модулей и библиотек
- **Типы подсказок:** function_definition, class_definition, method_or_attribute, docstring, общий код

**Примеры:**
```python
# В файле:
def calculate_sum(a, b):
    # Курсор здесь ↑
    
# Команда:
easy-dev-cli code complete calculator.py 2

# Результат:
💡 Предложение 1:
    return a + b
```

### Живое отслеживание файлов (файл-watcher)

**👀 Автоматическое отслеживание изменений и живые подсказки:**

```bash
# Автоматические подсказки как комментарии в файле
easy-dev-cli code watch main.py

# Подсказки в отдельный .md файл
easy-dev-cli code watch utils.py --mode separate_file

# Подсказки в консоль
easy-dev-cli code watch api.py --mode stdout

# Ручной режим (только уведомления)
easy-dev-cli code watch file.py --manual

# Очистка всех AI подсказок из файла
easy-dev-cli code watch file.py --cleanup
```

**🎯 Как это работает:**
1. **Мониторинг:** CLI отслеживает изменения файла в реальном времени
2. **Анализ:** При каждом изменении анализируется контекст
3. **Генерация:** ИИ автоматически предлагает продолжение кода
4. **Вставка:** Подсказки добавляются прямо в файл как комментарии

**Пример работы:**
```python
# В файле:
def calculate_sum(a, b):
    # Вы начинаете печатать здесь...

# После изменения файла автоматически появится:
def calculate_sum(a, b):
    # AI_SUGGESTION:
    # return a + b
    # [Нажмите Ctrl+/ для применения]
```

**⚙️ Режимы отображения:**
- **comment** (по умолчанию): Вставка как комментарии в файл
- **separate_file**: Сохранение в отдельный `filename_suggestions.md`
- **stdout**: Вывод подсказок в консоль

**🔧 Возможности:**
- ✅ Автоматическое определение языка программирования
- ✅ Умные комментарии для Python (`#`), JavaScript (`//`), и других языков
- ✅ Отслеживание изменений в реальном времени
- ✅ Очистка AI подсказок одной командой
- ✅ Ручной и автоматический режимы

## Примеры использования

### Пример 1: Создание простой функции
```bash
easy-dev-cli code "функция для проверки валидности email адреса" \
  --lang python \
  --output email_validator.py
```

### Пример 2: Рефакторинг с резервной копией
```bash
easy-dev-cli refactor legacy_code.py \
  "замени все циклы for на list comprehensions где возможно" \
  --backup
```

### Пример 3: Комплексная отладка
```bash
# Если у вас есть ошибка
easy-dev-cli debug broken_script.py --log traceback.txt
```

## Управление конфигурацией

### Список моделей
```bash
easy-dev-cli config list-ai
```

### Удаление модели
```bash
easy-dev-cli config remove-ai old-model
```

### Использование конкретной модели
```bash
easy-dev-cli code "test prompt" --ai gpt-3.5-turbo
```
