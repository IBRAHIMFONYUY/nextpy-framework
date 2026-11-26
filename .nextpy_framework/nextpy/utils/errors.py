"""
NextPy Error Handling Utilities
Enhanced error messages and debugging tools
"""

import os
import sys
import traceback
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


@dataclass
class ErrorContext:
    """Context information for errors"""
    file_path: str
    line_number: int
    column: Optional[int] = None
    code_snippet: Optional[str] = None
    error_type: str = "Error"
    suggestion: Optional[str] = None


class NextPyError(Exception):
    """Base exception for NextPy errors"""
    
    def __init__(self, message: str, context: Optional[ErrorContext] = None):
        self.message = message
        self.context = context
        super().__init__(self._format_message())
    
    def _format_message(self) -> str:
        """Format error message with context"""
        parts = [f"NextPy {self.context.error_type if self.context else 'Error'}"]
        
        if self.context:
            if self.context.file_path:
                parts.append(f"in '{self.context.file_path}'")
            if self.context.line_number:
                parts.append(f"at line {self.context.line_number}")
                if self.context.column:
                    parts.append(f"column {self.context.column}")
        
        parts.append(f": {self.message}")
        
        if self.context and self.context.suggestion:
            parts.append(f"\n💡 Suggestion: {self.context.suggestion}")
        
        return " ".join(parts)


class JSXSyntaxError(NextPyError):
    """Enhanced JSX syntax error with better messages"""
    
    def __init__(self, message: str, file_path: str = None, line_number: int = None, 
                 column: int = None, code_snippet: str = None, suggestion: str = None):
        context = ErrorContext(
            file_path=file_path or "unknown",
            line_number=line_number or 0,
            column=column,
            code_snippet=code_snippet,
            error_type="JSX Syntax Error",
            suggestion=suggestion
        )
        super().__init__(message, context)


class ComponentError(NextPyError):
    """Error in component rendering"""
    
    def __init__(self, message: str, component_name: str = None, file_path: str = None,
                 line_number: int = None, suggestion: str = None):
        context = ErrorContext(
            file_path=file_path or "unknown",
            line_number=line_number or 0,
            error_type="Component Error",
            suggestion=suggestion or f"Check the {component_name or 'component'} implementation"
        )
        super().__init__(message, context)


class RouteError(NextPyError):
    """Error in route handling"""
    
    def __init__(self, message: str, route_path: str = None, method: str = None,
                 file_path: str = None, line_number: int = None, suggestion: str = None):
        context = ErrorContext(
            file_path=file_path or "unknown",
            line_number=line_number or 0,
            error_type="Route Error",
            suggestion=suggestion or f"Check the route handler for {route_path or 'this route'}"
        )
        super().__init__(message, context)


class DatabaseError(NextPyError):
    """Database-related errors"""
    
    def __init__(self, message: str, operation: str = None, table: str = None,
                 file_path: str = None, line_number: int = None, suggestion: str = None):
        context = ErrorContext(
            file_path=file_path or "unknown",
            line_number=line_number or 0,
            error_type="Database Error",
            suggestion=suggestion or f"Check database connection and {operation or 'query'}"
        )
        super().__init__(message, context)


class ConfigurationError(NextPyError):
    """Configuration-related errors"""
    
    def __init__(self, message: str, config_key: str = None, file_path: str = None,
                 line_number: int = None, suggestion: str = None):
        context = ErrorContext(
            file_path=file_path or "unknown",
            line_number=line_number or 0,
            error_type="Configuration Error",
            suggestion=suggestion or f"Check configuration for {config_key or 'this setting'}"
        )
        super().__init__(message, context)


class ErrorFormatter:
    """Format errors for better readability"""
    
    @staticmethod
    def format_error(error: Exception, include_context: bool = True) -> str:
        """Format an error with context"""
        if isinstance(error, NextPyError):
            return str(error)
        
        # For standard Python errors, enhance the message
        error_type = type(error).__name__
        message = str(error)
        
        # Get traceback info
        tb = traceback.extract_tb(error.__traceback__)
        if tb:
            last_frame = tb[-1]
            file_path = last_frame.filename
            line_number = last_frame.lineno
            
            # Try to get code snippet
            code_snippet = ErrorFormatter._get_code_snippet(file_path, line_number)
            
            formatted = f"NextPy {error_type} in '{file_path}' at line {line_number}: {message}"
            
            if code_snippet:
                formatted += f"\n\nCode snippet:\n{code_snippet}"
            
            # Add suggestions for common errors
            suggestion = ErrorFormatter._get_suggestion(error_type, message)
            if suggestion:
                formatted += f"\n\n💡 Suggestion: {suggestion}"
            
            return formatted
        
        return f"NextPy {error_type}: {message}"
    
    @staticmethod
    def _get_code_snippet(file_path: str, line_number: int, context_lines: int = 3) -> Optional[str]:
        """Get code snippet around error line"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start = max(0, line_number - context_lines - 1)
            end = min(len(lines), line_number + context_lines)
            
            snippet_lines = []
            for i in range(start, end):
                line_num = i + 1
                prefix = "→" if line_num == line_number else " "
                snippet_lines.append(f"{prefix} {line_num:3d}: {lines[i].rstrip()}")
            
            return "\n".join(snippet_lines)
        except Exception:
            return None
    
    @staticmethod
    def _get_suggestion(error_type: str, message: str) -> Optional[str]:
        """Get suggestions for common errors"""
        suggestions = {
            "SyntaxError": "Check for missing brackets, quotes, or invalid syntax",
            "ImportError": "Check that the module exists and is in the Python path",
            "NameError": "Check that the variable or function is defined",
            "TypeError": "Check that the arguments have the correct types",
            "ValueError": "Check that the values are in the expected format",
            "AttributeError": "Check that the object has the attribute you're trying to access",
            "KeyError": "Check that the dictionary key exists",
            "IndexError": "Check that the list index is within bounds",
            "FileNotFoundError": "Check that the file path is correct",
            "PermissionError": "Check that you have permission to access the file",
            "ConnectionError": "Check that the database/server is running",
            "TimeoutError": "Check that the operation completed within the time limit",
        }
        
        return suggestions.get(error_type)


class StackTraceFormatter:
    """Format stack traces for better readability"""
    
    @staticmethod
    def format_traceback(error: Exception, max_frames: int = 10) -> str:
        """Format traceback with enhanced readability"""
        tb = traceback.extract_tb(error.__traceback__)
        
        if not tb:
            return "No traceback available"
        
        # Filter out framework internal frames
        filtered_tb = StackTraceFormatter._filter_framework_frames(tb)
        
        # Limit number of frames
        if len(filtered_tb) > max_frames:
            filtered_tb = filtered_tb[-max_frames:]
        
        lines = []
        lines.append("Stack Trace:")
        lines.append("=" * 50)
        
        for i, frame in enumerate(filtered_tb, 1):
            # Format frame
            filename = Path(frame.filename).name
            line_num = frame.lineno
            function = frame.name
            
            # Get code context
            code_context = StackTraceFormatter._get_code_context(frame.filename, line_num)
            
            lines.append(f"{i}. {filename}:{line_num} in {function}()")
            if code_context:
                lines.append(f"   {code_context}")
        
        return "\n".join(lines)
    
    @staticmethod
    def _filter_framework_frames(tb: List) -> List:
        """Filter out framework internal frames"""
        filtered = []
        for frame in tb:
            # Skip framework internal files
            if '.nextpy_framework' in frame.filename and 'tests' not in frame.filename:
                continue
            # Skip Python standard library
            if 'python' in frame.filename.lower() and 'lib' in frame.filename:
                continue
            filtered.append(frame)
        
        return filtered if filtered else tb  # Return original if all filtered
    
    @staticmethod
    def _get_code_context(file_path: str, line_number: int) -> Optional[str]:
        """Get single line of code context"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            if 0 <= line_number - 1 < len(lines):
                return lines[line_number - 1].strip()
        except Exception:
            pass
        return None


class ErrorHandler:
    """Main error handling class"""
    
    def __init__(self):
        self.debug_mode = False
        self.show_tracebacks = True
        self.max_traceback_frames = 10
    
    def handle_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Handle an error and return formatted message"""
        # Format the error
        formatted_error = ErrorFormatter.format_error(error)
        
        # Add stack trace if in debug mode
        if self.debug_mode and self.show_tracebacks:
            stack_trace = StackTraceFormatter.format_traceback(
                error, self.max_traceback_frames
            )
            formatted_error += f"\n\n{stack_trace}"
        
        # Add context if provided
        if context:
            formatted_error += f"\n\nContext: {context}"
        
        return formatted_error
    
    def set_debug_mode(self, enabled: bool):
        """Enable/disable debug mode"""
        self.debug_mode = enabled
    
    def set_show_tracebacks(self, show: bool):
        """Enable/disable stack traces"""
        self.show_tracebacks = show
    
    def set_max_traceback_frames(self, max_frames: int):
        """Set maximum number of stack trace frames"""
        self.max_traceback_frames = max_frames


# Global error handler instance
error_handler = ErrorHandler()


# Convenience functions
def format_error(error: Exception) -> str:
    """Format an error for display"""
    return error_handler.handle_error(error)


def set_debug_mode(enabled: bool):
    """Set debug mode"""
    error_handler.set_debug_mode(enabled)


def set_show_tracebacks(show: bool):
    """Set whether to show stack traces"""
    error_handler.set_show_tracebacks(show)


def raise_jsx_error(message: str, file_path: str = None, line_number: int = None,
                    column: int = None, suggestion: str = None):
    """Raise a JSX syntax error with context"""
    raise JSXSyntaxError(message, file_path, line_number, column, suggestion=suggestion)


def raise_component_error(message: str, component_name: str = None, file_path: str = None,
                         line_number: int = None, suggestion: str = None):
    """Raise a component error with context"""
    raise ComponentError(message, component_name, file_path, line_number, suggestion)


def raise_route_error(message: str, route_path: str = None, method: str = None,
                     file_path: str = None, line_number: int = None, suggestion: str = None):
    """Raise a route error with context"""
    raise RouteError(message, route_path, method, file_path, line_number, suggestion)


def raise_database_error(message: str, operation: str = None, table: str = None,
                        file_path: str = None, line_number: int = None, suggestion: str = None):
    """Raise a database error with context"""
    raise DatabaseError(message, operation, table, file_path, line_number, suggestion)


def raise_config_error(message: str, config_key: str = None, file_path: str = None,
                      line_number: int = None, suggestion: str = None):
    """Raise a configuration error with context"""
    raise ConfigurationError(message, config_key, file_path, line_number, suggestion)
