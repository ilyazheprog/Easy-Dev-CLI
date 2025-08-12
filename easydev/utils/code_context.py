"""Анализ контекста кода для умных подсказок."""

import ast
import re
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path


class CodeContext:
    """Анализирует контекст кода для генерации умных подсказок."""
    
    def __init__(self, file_path: str, line_number: int, column: int = 0):
        """Инициализация анализатора контекста.
        
        Args:
            file_path: Путь к файлу для анализа
            line_number: Номер строки курсора (1-based)
            column: Позиция в строке (0-based)
        """
        self.file_path = Path(file_path)
        self.line_number = line_number
        self.column = column
        self.lines = []
        self.language = self._detect_language()
        
        if self.file_path.exists():
            with open(self.file_path, 'r', encoding='utf-8') as f:
                self.lines = f.readlines()
    
    def _detect_language(self) -> str:
        """Определяет язык программирования по расширению файла."""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript', 
            '.jsx': 'javascript',
            '.tsx': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby',
            '.cs': 'csharp',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.scala': 'scala',
        }
        return extension_map.get(self.file_path.suffix, 'text')
    
    def get_current_line(self) -> str:
        """Получает текущую строку курсора."""
        if 0 <= self.line_number - 1 < len(self.lines):
            return self.lines[self.line_number - 1].rstrip('\n')
        return ""
    
    def get_incomplete_line(self) -> str:
        """Получает незавершенную часть строки до курсора."""
        current_line = self.get_current_line()
        return current_line[:self.column] if self.column > 0 else current_line
    
    def get_surrounding_context(self, context_lines: int = 10) -> Tuple[List[str], List[str]]:
        """Получает контекст вокруг текущей строки.
        
        Args:
            context_lines: Количество строк до и после для контекста
            
        Returns:
            Tuple[List[str], List[str]]: (строки_до, строки_после)
        """
        start = max(0, self.line_number - context_lines - 1)
        end = min(len(self.lines), self.line_number + context_lines)
        current_index = self.line_number - 1
        
        lines_before = self.lines[start:current_index] if current_index > 0 else []
        lines_after = self.lines[current_index + 1:end] if current_index + 1 < len(self.lines) else []
        
        return lines_before, lines_after
    
    def get_function_context(self) -> Optional[Dict[str, Any]]:
        """Определяет контекст функции, в которой находится курсор."""
        if self.language != 'python':
            return None
            
        try:
            # Парсим AST для Python файлов
            file_content = ''.join(self.lines)
            tree = ast.parse(file_content)
            
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Проверяем, находится ли курсор внутри функции
                    if (hasattr(node, 'lineno') and hasattr(node, 'end_lineno') and
                        node.lineno <= self.line_number <= getattr(node, 'end_lineno', node.lineno)):
                        
                        # Собираем информацию о функции
                        args = [arg.arg for arg in node.args.args] if hasattr(node.args, 'args') else []
                        
                        return {
                            'name': node.name,
                            'args': args,
                            'line_start': node.lineno,
                            'line_end': getattr(node, 'end_lineno', node.lineno),
                            'is_async': isinstance(node, ast.AsyncFunctionDef),
                            'docstring': ast.get_docstring(node)
                        }
                        
        except (SyntaxError, Exception):
            # Если не удается парсить AST, используем простой анализ
            pass
        
        return self._get_function_context_simple()
    
    def _get_function_context_simple(self) -> Optional[Dict[str, Any]]:
        """Простой анализ функции без AST."""
        for i in range(max(0, self.line_number - 50), self.line_number):
            line = self.lines[i].strip() if i < len(self.lines) else ""
            
            # Ищем определение функции
            if self.language == 'python':
                match = re.match(r'(async\s+)?def\s+(\w+)\s*\((.*?)\):', line)
                if match:
                    is_async = bool(match.group(1))
                    func_name = match.group(2)
                    args_str = match.group(3)
                    args = [arg.strip().split(':')[0].strip() for arg in args_str.split(',') if arg.strip()]
                    
                    return {
                        'name': func_name,
                        'args': args,
                        'line_start': i + 1,
                        'is_async': is_async,
                        'docstring': None
                    }
            
            elif self.language in ['javascript', 'typescript']:
                # function name() или const name = () =>
                js_patterns = [
                    r'function\s+(\w+)\s*\((.*?)\)',
                    r'const\s+(\w+)\s*=\s*\((.*?)\)\s*=>',
                    r'(\w+)\s*:\s*\((.*?)\)\s*=>'
                ]
                
                for pattern in js_patterns:
                    match = re.search(pattern, line)
                    if match:
                        func_name = match.group(1)
                        args_str = match.group(2)
                        args = [arg.strip().split(':')[0].strip() for arg in args_str.split(',') if arg.strip()]
                        
                        return {
                            'name': func_name,
                            'args': args,
                            'line_start': i + 1,
                            'is_async': 'async' in line,
                            'docstring': None
                        }
        
        return None
    
    def get_class_context(self) -> Optional[Dict[str, Any]]:
        """Определяет контекст класса, в котором находится курсор."""
        if self.language != 'python':
            return None
            
        for i in range(max(0, self.line_number - 100), self.line_number):
            line = self.lines[i].strip() if i < len(self.lines) else ""
            
            match = re.match(r'class\s+(\w+)(?:\((.*?)\))?:', line)
            if match:
                class_name = match.group(1)
                parent_classes = match.group(2).split(',') if match.group(2) else []
                parent_classes = [p.strip() for p in parent_classes if p.strip()]
                
                return {
                    'name': class_name,
                    'parents': parent_classes,
                    'line_start': i + 1
                }
        
        return None
    
    def get_imports(self) -> List[Dict[str, str]]:
        """Получает список импортов в файле."""
        imports = []
        
        for line in self.lines[:50]:  # Ищем импорты в первых 50 строках
            line = line.strip()
            
            if self.language == 'python':
                # import module
                if line.startswith('import ') and ' as ' not in line:
                    module = line.replace('import ', '').split(',')[0].strip()
                    imports.append({'type': 'import', 'module': module})
                
                # from module import item
                elif line.startswith('from ') and ' import ' in line:
                    parts = line.split(' import ')
                    module = parts[0].replace('from ', '').strip()
                    items = [item.strip() for item in parts[1].split(',')]
                    imports.append({'type': 'from_import', 'module': module, 'items': items})
            
            elif self.language in ['javascript', 'typescript']:
                # import { item } from 'module'
                if line.startswith('import '):
                    imports.append({'type': 'es6_import', 'raw': line})
                # const module = require('module')
                elif 'require(' in line:
                    imports.append({'type': 'require', 'raw': line})
        
        return imports
    
    def get_completion_context(self) -> Dict[str, Any]:
        """Собирает полный контекст для умных подсказок."""
        lines_before, lines_after = self.get_surrounding_context()
        
        context = {
            'file_path': str(self.file_path),
            'language': self.language,
            'line_number': self.line_number,
            'column': self.column,
            'current_line': self.get_current_line(),
            'incomplete_line': self.get_incomplete_line(),
            'lines_before': [line.rstrip('\n') for line in lines_before],
            'lines_after': [line.rstrip('\n') for line in lines_after],
            'function_context': self.get_function_context(),
            'class_context': self.get_class_context(),
            'imports': self.get_imports(),
            'file_stats': {
                'total_lines': len(self.lines),
                'has_main': any('if __name__ == "__main__"' in line for line in self.lines) if self.language == 'python' else False
            }
        }
        
        return context
    
    def suggest_completion_type(self) -> str:
        """Определяет тип подсказки на основе контекста."""
        current_line = self.get_current_line().strip()
        incomplete = self.get_incomplete_line().strip()
        
        # Анализируем что пользователь пытается написать
        if self.language == 'python':
            if incomplete.endswith('def '):
                return 'function_definition'
            elif incomplete.endswith('class '):
                return 'class_definition'
            elif incomplete.endswith('import ') or incomplete.endswith('from '):
                return 'import_statement'
            elif incomplete.endswith('.'):
                return 'method_or_attribute'
            elif current_line.strip() == '' and self.get_function_context():
                return 'function_body'
            elif incomplete.endswith('# '):
                return 'comment'
            elif incomplete.endswith('"""') or incomplete.endswith("'''"):
                return 'docstring'
            else:
                return 'general_code'
        
        elif self.language in ['javascript', 'typescript']:
            if incomplete.endswith('function '):
                return 'function_definition'
            elif incomplete.endswith('class '):
                return 'class_definition'
            elif incomplete.endswith('import ') or incomplete.endswith('from '):
                return 'import_statement'
            elif incomplete.endswith('.'):
                return 'method_or_attribute'
            elif incomplete.endswith('// '):
                return 'comment'
            else:
                return 'general_code'
        
        return 'general_code'


def create_completion_prompt(context: Dict[str, Any]) -> str:
    """Создает промпт для ИИ на основе контекста."""
    ctx = context
    language = ctx['language']
    completion_type = CodeContext(ctx['file_path'], ctx['line_number'], ctx['column']).suggest_completion_type()
    
    prompt_parts = [
        f"Ты помощник программиста. Проанализируй контекст кода на {language} и предложи умное продолжение.",
        f"\nТип подсказки: {completion_type}",
        f"\nФайл: {ctx['file_path']}",
        f"Строка {ctx['line_number']}, позиция {ctx['column']}"
    ]
    
    # Добавляем контекст функции/класса
    if ctx['function_context']:
        func = ctx['function_context']
        prompt_parts.append(f"\nВнутри функции: {func['name']}({', '.join(func['args'])})")
    
    if ctx['class_context']:
        cls = ctx['class_context']
        prompt_parts.append(f"\nВнутри класса: {cls['name']}")
    
    # Добавляем окружающий код
    if ctx['lines_before']:
        prompt_parts.append("\nКод до курсора:")
        prompt_parts.extend([f"  {line}" for line in ctx['lines_before'][-5:]])  # Последние 5 строк
    
    prompt_parts.append(f"\nТекущая строка: {ctx['current_line']}")
    prompt_parts.append(f"Незавершенная часть: '{ctx['incomplete_line']}'")
    
    if ctx['lines_after']:
        prompt_parts.append("\nКод после курсора:")
        prompt_parts.extend([f"  {line}" for line in ctx['lines_after'][:3]])  # Первые 3 строки
    
    # Добавляем импорты
    if ctx['imports']:
        prompt_parts.append(f"\nДоступные импорты: {[imp.get('module', imp.get('raw', '')) for imp in ctx['imports'][:5]]}")
    
    # Используем централизованный промпт для автодополнения
    try:
        from ..prompts import _autocomplete_data
        general_instructions = _autocomplete_data.get('general_instructions', 
            "\n<instruction>\nАнализируй контекст и предложи наиболее вероятное продолжение кода.\nОтвечай ТОЛЬКО кодом без объяснений. Максимум 1-3 строки.\n</instruction>")
        prompt_parts.append(general_instructions)
    except:
        # Fallback если YAML не загрузился
        prompt_parts.append("\n<instruction>")
        prompt_parts.append("Анализируй контекст и предложи наиболее вероятное продолжение кода.")
        prompt_parts.append("Отвечай ТОЛЬКО кодом без объяснений. Максимум 1-3 строки.")
        prompt_parts.append("</instruction>")
    
    return "\n".join(prompt_parts)
