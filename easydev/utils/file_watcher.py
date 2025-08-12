"""Мониторинг файлов для автоматических подсказок."""

import os
import time
import threading
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent

from .code_context import CodeContext, create_completion_prompt
from ..prompts import get_autocomplete_prompt


class CodeFileHandler(FileSystemEventHandler):
    """Обработчик событий изменения файлов кода."""
    
    def __init__(self, file_path: str, ai_provider, callback: Optional[Callable] = None):
        """Инициализация обработчика.
        
        Args:
            file_path: Путь к отслеживаемому файлу
            ai_provider: ИИ провайдер для генерации подсказок
            callback: Функция обратного вызова для уведомлений
        """
        super().__init__()
        self.file_path = Path(file_path).resolve()
        self.ai_provider = ai_provider
        self.callback = callback
        self.last_modified = 0
        self.last_content = ""
        self.suggestions_cache = {}
        self.last_suggestion_line = 0
        self.last_suggestion_time = 0
        self.lock = threading.Lock()
        
        # Читаем начальное содержимое
        if self.file_path.exists():
            self.last_content = self.file_path.read_text(encoding='utf-8')
            self.last_modified = self.file_path.stat().st_mtime
    
    def on_modified(self, event):
        """Обработка события изменения файла."""
        if event.is_directory:
            return
            
        file_path = Path(event.src_path).resolve()
        if file_path != self.file_path:
            return
        
        # Избегаем дублированных событий
        current_time = time.time()
        if current_time - self.last_modified < 0.5:  # Минимум 0.5 секунды между событиями
            return
        
        self.last_modified = current_time
        
        # Запускаем обработку в отдельном потоке
        threading.Thread(target=self._process_file_change, daemon=True).start()
    
    def _process_file_change(self):
        """Обработка изменения файла в отдельном потоке."""
        try:
            # Читаем новое содержимое
            if not self.file_path.exists():
                return
                
            new_content = self.file_path.read_text(encoding='utf-8')
            
            # Проверяем, действительно ли содержимое изменилось
            if new_content == self.last_content:
                return
            
            with self.lock:
                changes = self._detect_changes(self.last_content, new_content)
                self.last_content = new_content
                
                if changes and self.callback:
                    self.callback(changes)
                    
        except Exception as e:
            if self.callback:
                self.callback({'error': str(e)})
    
    def _detect_changes(self, old_content: str, new_content: str) -> Dict[str, Any]:
        """Определяет тип и место изменений."""
        old_lines = old_content.splitlines()
        new_lines = new_content.splitlines()
        
        # Простое определение изменений
        if len(new_lines) != len(old_lines):
            # Изменилось количество строк
            return {
                'type': 'lines_changed',
                'old_line_count': len(old_lines),
                'new_line_count': len(new_lines),
                'suggest_line': len(new_lines)  # Предлагаем для последней строки
            }
        
        # Ищем измененные строки
        for i, (old_line, new_line) in enumerate(zip(old_lines, new_lines)):
            if old_line != new_line:
                return {
                    'type': 'line_modified',
                    'line_number': i + 1,
                    'old_line': old_line,
                    'new_line': new_line,
                    'suggest_line': i + 1
                }
        
        return {}


class LiveCodeAssistant:
    """Помощник для живых подсказок кода."""
    
    def __init__(self, ai_provider):
        """Инициализация помощника.
        
        Args:
            ai_provider: ИИ провайдер для генерации подсказок
        """
        self.ai_provider = ai_provider
        self.observer = Observer()
        self.handlers = {}
        self.suggestion_marker = "# AI_SUGGESTION:"
        self.is_running = False
        self.last_suggestion_line = 0
        self.last_suggestion_time = 0
    
    def start_watching(self, file_path: str, auto_insert: bool = True, 
                      suggestion_mode: str = "comment") -> bool:
        """Начинает отслеживание файла.
        
        Args:
            file_path: Путь к файлу для отслеживания
            auto_insert: Автоматически вставлять подсказки в файл
            suggestion_mode: Режим подсказок ("comment", "separate_file", "stdout")
            
        Returns:
            bool: True если отслеживание началось успешно
        """
        try:
            file_path = Path(file_path).resolve()
            
            if not file_path.exists():
                print(f"❌ Файл {file_path} не найден")
                return False
            
            # Создаем обработчик
            def change_callback(changes):
                if 'error' in changes:
                    print(f"❌ Ошибка: {changes['error']}")
                    return
                
                if auto_insert:
                    self._handle_auto_suggestions(file_path, changes, suggestion_mode)
                else:
                    self._handle_manual_suggestions(file_path, changes)
            
            handler = CodeFileHandler(str(file_path), self.ai_provider, change_callback)
            
            # Добавляем наблюдение
            watch_dir = file_path.parent
            self.observer.schedule(handler, str(watch_dir), recursive=False)
            
            if not self.is_running:
                self.observer.start()
                self.is_running = True
            
            self.handlers[str(file_path)] = handler
            
            print(f"👀 Начинаю отслеживание файла: {file_path}")
            print(f"🎯 Режим подсказок: {suggestion_mode}")
            print(f"🔧 Автовставка: {'включена' if auto_insert else 'отключена'}")
            
            return True
            
        except Exception as e:
            print(f"❌ Ошибка запуска отслеживания: {e}")
            return False
    
    def _handle_auto_suggestions(self, file_path: Path, changes: Dict[str, Any], 
                                suggestion_mode: str):
        """Обработка автоматических подсказок."""
        try:
            suggest_line = changes.get('suggest_line')
            if not suggest_line:
                return
            
            # Избегаем дублирования подсказок
            current_time = time.time()
            if (suggest_line == self.last_suggestion_line and 
                current_time - self.last_suggestion_time < 2.0):  # Минимум 2 секунды
                return
            
            self.last_suggestion_line = suggest_line
            self.last_suggestion_time = current_time
            
            print(f"🔍 Обнаружены изменения в {file_path.name} (строка {suggest_line})")
            
            # Анализируем контекст
            context_analyzer = CodeContext(str(file_path), suggest_line)
            context = context_analyzer.get_completion_context()
            completion_type = context_analyzer.suggest_completion_type()
            
            # Проверяем, нужна ли подсказка
            if not self._should_suggest(context, changes):
                return
            
            # Эта проверка теперь будет в LiveCodeAssistant
            
            print(f"🤖 Генерирую подсказку для типа: {completion_type}")
            
            # Генерируем подсказку
            ai_prompt = create_completion_prompt(context)
            
            # Используем обычный режим для фоновой работы
            try:
                response = self.ai_provider.generate_text(ai_prompt)
                suggestion = response.content.strip()
                
                # Очищаем подсказку от markdown блоков
                suggestion = self._clean_suggestion(suggestion)
                
                if not suggestion.strip():
                    print("⚠️ Пустая подсказка от ИИ, использую fallback")
                    suggestion = self._create_fallback_suggestion(context, completion_type)
                    
            except Exception as ai_error:
                print(f"❌ Ошибка ИИ: {ai_error}")
                # Создаем простую подсказку на основе контекста
                suggestion = self._create_fallback_suggestion(context, completion_type)
            
            # Вставляем подсказку согласно режиму
            if suggestion_mode == "comment":
                self._insert_comment_suggestion(file_path, suggest_line, suggestion)
            elif suggestion_mode == "separate_file":
                self._create_suggestion_file(file_path, suggest_line, suggestion)
            elif suggestion_mode == "auto":
                self._insert_code_suggestion(file_path, suggest_line, suggestion)
            else:  # stdout
                self._print_suggestion(file_path, suggest_line, suggestion)
                
        except Exception as e:
            print(f"❌ Ошибка генерации подсказки: {e}")
    
    def _should_suggest(self, context: Dict[str, Any], changes: Dict[str, Any]) -> bool:
        """Определяет, нужно ли генерировать подсказку."""
        current_line = context.get('current_line', '')
        
        # Не предлагаем для уже существующих AI подсказок
        if self.suggestion_marker in current_line:
            return False
        
        # Не предлагаем для инструкций применения
        if '[Ctrl+/' in current_line or 'для применения' in current_line:
            return False
        
        # Не предлагаем для пустых строк (кроме случаев внутри функций)
        if not current_line.strip() and not context.get('function_context'):
            return False
        
        # Не предлагаем для строк только с комментариями
        if current_line.strip().startswith('#'):
            return False
        
        # Предлагаем только для определенных типов изменений
        change_type = changes.get('type')
        if change_type in ['line_modified', 'lines_changed']:
            return True
        
        return False
    
    def _clean_suggestion(self, suggestion: str) -> str:
        """Очищает подсказку от markdown блоков и лишнего форматирования."""
        lines = suggestion.split('\n')
        clean_lines = []
        
        in_code_block = False
        for line in lines:
            line = line.strip()
            
            # Пропускаем markdown блоки
            if line.startswith('```'):
                in_code_block = not in_code_block
                continue
            
            # Пропускаем пустые строки в начале
            if not clean_lines and not line:
                continue
            
            # Добавляем только если не в блоке кода или это код
            if not in_code_block and line:
                clean_lines.append(line)
        
        # Ограничиваем количество строк
        result = '\n'.join(clean_lines[:2])  # Максимум 2 строки
        
        # Убираем лишние пробелы и переносы
        result = ' '.join(result.split())
        
        # Ограничиваем длину
        if len(result) > 80:
            result = result[:77] + "..."
        
        return result
    
    def _insert_code_suggestion(self, file_path: Path, line_number: int, suggestion: str):
        """Автоматически вставляет подсказку как код в файл."""
        try:
            lines = file_path.read_text(encoding='utf-8').splitlines()
            
            # Определяем позицию для вставки
            insert_pos = min(line_number, len(lines))
            
            # Определяем правильный отступ
            if insert_pos > 0:
                prev_line = lines[insert_pos - 1]
                indent = prev_line[:len(prev_line) - len(prev_line.lstrip())]
                
                # Для функций увеличиваем отступ
                if prev_line.strip().endswith(':'):
                    indent += '    '
            else:
                indent = ''
            
            # Проверяем что подсказка не пустая
            if not suggestion.strip():
                return
            
            # Подготавливаем код для вставки
            suggestion_line = f"{indent}{suggestion}"
            
            # Проверяем, не добавляли ли мы уже эту подсказку
            if insert_pos < len(lines) and suggestion in lines[insert_pos]:
                return  # Подсказка уже есть
            
            # Проверяем, нет ли такой же строки рядом
            for i in range(max(0, insert_pos - 2), min(len(lines), insert_pos + 3)):
                if i < len(lines) and suggestion in lines[i]:
                    return  # Подсказка уже есть рядом
            
            # Вставляем код
            lines.insert(insert_pos, suggestion_line)
            
            # Записываем обратно в файл
            file_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
            
            print(f"✅ Код автоматически добавлен в {file_path.name} (строка {insert_pos + 1})")
            
        except Exception as e:
            print(f"❌ Ошибка автовставки кода: {e}")
    
    def _create_fallback_suggestion(self, context: Dict[str, Any], completion_type: str) -> str:
        """Создает простую подсказку без ИИ на основе контекста."""
        
        # Анализируем текущую строку для определения типа функции
        current_line = context.get('current_line', '').strip()
        lines_before = context.get('lines_before', [])
        
        # Ищем объявление функции в текущей строке или предыдущих
        func_name = ''
        
        # Проверяем текущую строку
        if 'def ' in current_line:
            try:
                func_name = current_line.split('def ')[1].split('(')[0].strip()
            except:
                pass
        
        # Если не нашли, ищем в предыдущих строках
        if not func_name:
            for line in reversed(lines_before):
                if 'def ' in line and line.strip().endswith(':'):
                    try:
                        func_name = line.split('def ')[1].split('(')[0].strip()
                        break
                    except:
                        continue
        
        # Если все еще не нашли, используем function_context
        if not func_name:
            function_context = context.get('function_context', {})
            if function_context:
                func_name = function_context.get('name', '')
        
        # Умные подсказки на основе имени функции
        if func_name:
            func_lower = func_name.lower()
            if 'sum' in func_lower or 'add' in func_lower:
                return 'return a + b'
            elif 'multiply' in func_lower or 'mult' in func_lower:
                return 'return a * b'
            elif 'divide' in func_lower or 'div' in func_lower:
                return 'return a / b'
            elif 'subtract' in func_lower or 'sub' in func_lower:
                return 'return a - b'
            elif 'power' in func_lower or 'pow' in func_lower:
                return 'return a ** b'
            else:
                return 'pass'
        
        # Если это объявление класса
        if 'class ' in current_line and current_line.endswith(':'):
            return 'def __init__(self): pass'
        
        # Если это условие или цикл
        if any(keyword in current_line for keyword in ['if ', 'for ', 'while ', 'try:']):
            return 'pass'
        
        # Общий случай
        return 'pass'
    
    def _insert_comment_suggestion(self, file_path: Path, line_number: int, suggestion: str):
        """Вставляет подсказку как комментарий в файл."""
        try:
            lines = file_path.read_text(encoding='utf-8').splitlines()
            
            # Удаляем старые AI подсказки
            lines = [line for line in lines if self.suggestion_marker not in line]
            
            # Находим позицию для вставки
            insert_pos = min(line_number, len(lines))
            
            # Создаем комментарий с подсказкой
            language = self._detect_comment_style(file_path)
            comment_prefix = self._get_comment_prefix(language)
            
            # Создаем простую подсказку
            if not suggestion.strip():
                return  # Пропускаем пустые подсказки
            
            suggestion_comments = []
            suggestion_comments.append(f"{comment_prefix} {self.suggestion_marker} {suggestion}")
            suggestion_comments.append(f"{comment_prefix} Для применения: easy-dev-cli code apply {file_path.name}")
            
            # Вставляем подсказку
            for i, comment in enumerate(suggestion_comments):
                lines.insert(insert_pos + i, comment)
            
            # Записываем обратно в файл
            file_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
            
            print(f"💡 Подсказка добавлена в {file_path.name} (строка {insert_pos + 1})")
            
        except Exception as e:
            print(f"❌ Ошибка вставки подсказки: {e}")
    
    def _detect_comment_style(self, file_path: Path) -> str:
        """Определяет стиль комментариев по расширению файла."""
        suffix = file_path.suffix.lower()
        
        if suffix in ['.py']:
            return 'python'
        elif suffix in ['.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cpp', '.h', '.cs', '.go', '.rs']:
            return 'c_style'
        elif suffix in ['.html', '.xml']:
            return 'html'
        elif suffix in ['.sh', '.bash', '.zsh']:
            return 'shell'
        else:
            return 'python'  # По умолчанию
    
    def _get_comment_prefix(self, language: str) -> str:
        """Возвращает префикс комментария для языка."""
        prefixes = {
            'python': '#',
            'c_style': '//',
            'html': '<!--',
            'shell': '#'
        }
        return prefixes.get(language, '#')
    
    def _create_suggestion_file(self, file_path: Path, line_number: int, suggestion: str):
        """Создает отдельный файл с подсказкой."""
        suggestion_file = file_path.parent / f"{file_path.stem}_suggestions.md"
        
        timestamp = time.strftime("%H:%M:%S")
        content = f"## Подсказка для {file_path.name} (строка {line_number}) - {timestamp}\n\n"
        content += f"```{self._detect_language(file_path)}\n{suggestion}\n```\n\n"
        
        if suggestion_file.exists():
            content = suggestion_file.read_text(encoding='utf-8') + content
        
        suggestion_file.write_text(content, encoding='utf-8')
        print(f"💡 Подсказка сохранена в {suggestion_file.name}")
    
    def _print_suggestion(self, file_path: Path, line_number: int, suggestion: str):
        """Выводит подсказку в консоль."""
        print(f"\n💡 Подсказка для {file_path.name} (строка {line_number}):")
        print("=" * 50)
        print(suggestion)
        print("=" * 50)
    
    def _detect_language(self, file_path: Path) -> str:
        """Определяет язык программирования по расширению."""
        suffix_map = {
            '.py': 'python',
            '.js': 'javascript', 
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust'
        }
        return suffix_map.get(file_path.suffix.lower(), 'text')
    
    def _handle_manual_suggestions(self, file_path: Path, changes: Dict[str, Any]):
        """Обработка ручных подсказок (только уведомления)."""
        suggest_line = changes.get('suggest_line')
        change_type = changes.get('type')
        
        print(f"📝 Изменение в {file_path.name}: {change_type} (строка {suggest_line})")
        print("💡 Для получения подсказки выполните:")
        print(f"   easy-dev-cli code complete {file_path} {suggest_line}")
    
    def stop_watching(self, file_path: Optional[str] = None):
        """Останавливает отслеживание файла или всех файлов."""
        if file_path:
            file_path = str(Path(file_path).resolve())
            if file_path in self.handlers:
                del self.handlers[file_path]
                print(f"👋 Отслеживание {file_path} остановлено")
        else:
            self.handlers.clear()
            if self.is_running:
                self.observer.stop()
                self.observer.join()
                self.is_running = False
                print("👋 Все отслеживания остановлены")
    
    def cleanup_suggestions(self, file_path: str):
        """Удаляет все AI подсказки из файла."""
        try:
            file_path = Path(file_path)
            lines = file_path.read_text(encoding='utf-8').splitlines()
            
            # Удаляем строки с AI подсказками
            clean_lines = [line for line in lines if self.suggestion_marker not in line]
            
            file_path.write_text('\n'.join(clean_lines) + '\n', encoding='utf-8')
            print(f"🧹 AI подсказки удалены из {file_path.name}")
            
        except Exception as e:
            print(f"❌ Ошибка очистки подсказок: {e}")
