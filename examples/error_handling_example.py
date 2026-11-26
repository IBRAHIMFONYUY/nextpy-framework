"""
NextPy Error Handling Examples
Shows how to use the enhanced error handling system
"""

import sys
from pathlib import Path

# Add framework to path
sys.path.insert(0, str(Path(__file__).parent.parent / ".nextpy_framework"))

from nextpy.utils.errors import (
    format_error,
    set_debug_mode,
    set_show_tracebacks,
    raise_jsx_error,
    raise_component_error,
    raise_route_error,
    raise_database_error,
    raise_config_error,
    JSXSyntaxError,
    ComponentError,
    RouteError,
    DatabaseError,
    ConfigurationError
)


def example_basic_error_handling():
    """Example: Basic error handling"""
    print("=== Basic Error Handling ===")
    
    try:
        # Simulate a JSX syntax error
        raise JSXSyntaxError(
            "Unclosed JSX tag",
            file_path="pages/example.py",
            line_number=10,
            suggestion="Check that all JSX tags are properly closed"
        )
    except JSXSyntaxError as e:
        print(f"Error: {e}")
        print()


def example_component_error():
    """Example: Component error with context"""
    print("=== Component Error ===")
    
    try:
        # Simulate a component error
        raise ComponentError(
            "Failed to render component",
            component_name="UserCard",
            file_path="components/UserCard.py",
            line_number=25,
            suggestion="Check that all required props are provided"
        )
    except ComponentError as e:
        print(f"Error: {e}")
        print()


def example_route_error():
    """Example: Route error with context"""
    print("=== Route Error ===")
    
    try:
        # Simulate a route error
        raise RouteError(
            "Database connection failed",
            route_path="/api/users",
            method="GET",
            file_path="pages/api/users.py",
            line_number=15,
            suggestion="Check database connection string and ensure database is running"
        )
    except RouteError as e:
        print(f"Error: {e}")
        print()


def example_database_error():
    """Example: Database error with context"""
    print("=== Database Error ===")
    
    try:
        # Simulate a database error
        raise DatabaseError(
            "Table 'users' does not exist",
            operation="SELECT",
            table="users",
            file_path="models/User.py",
            line_number=8,
            suggestion="Run database migrations or check table name"
        )
    except DatabaseError as e:
        print(f"Error: {e}")
        print()


def example_configuration_error():
    """Example: Configuration error"""
    print("=== Configuration Error ===")
    
    try:
        # Simulate a configuration error
        raise ConfigurationError(
            "Missing required environment variable",
            config_key="DATABASE_URL",
            file_path=".env",
            line_number=1,
            suggestion="Set DATABASE_URL in your .env file or environment variables"
        )
    except ConfigurationError as e:
        print(f"Error: {e}")
        print()


def example_standard_python_error():
    """Example: Standard Python error with enhanced formatting"""
    print("=== Standard Python Error ===")
    
    try:
        # Simulate a standard Python error
        undefined_variable = "test"
        result = undefined_variable + 123  # This will cause TypeError
    except Exception as e:
        formatted = format_error(e)
        print(f"Formatted Error:\n{formatted}")
        print()


def example_debug_mode():
    """Example: Debug mode with stack traces"""
    print("=== Debug Mode ===")
    
    # Enable debug mode
    set_debug_mode(True)
    set_show_tracebacks(True)
    
    try:
        # Simulate a nested error
        def level3():
            raise ValueError("Something went wrong at level 3")
        
        def level2():
            level3()
        
        def level1():
            level2()
        
        level1()
    except Exception as e:
        formatted = format_error(e)
        print(f"Error with stack trace:\n{formatted}")
        print()
    
    # Disable debug mode
    set_debug_mode(False)
    set_show_tracebacks(False)


def example_error_suggestions():
    """Example: Error suggestions for common issues"""
    print("=== Error Suggestions ===")
    
    # Test different error types
    errors = [
        ("SyntaxError", "invalid syntax"),
        ("ImportError", "No module named 'nonexistent'"),
        ("NameError", "name 'undefined' is not defined"),
        ("TypeError", "unsupported operand type(s)"),
        ("FileNotFoundError", "No such file or directory"),
    ]
    
    for error_type, message in errors:
        print(f"{error_type}: {message}")
        # The error formatter will automatically suggest fixes
        print()


if __name__ == "__main__":
    print("NextPy Error Handling Examples")
    print("=" * 50)
    print()
    
    # Run examples
    example_basic_error_handling()
    example_component_error()
    example_route_error()
    example_database_error()
    example_configuration_error()
    example_standard_python_error()
    example_debug_mode()
    example_error_suggestions()
    
    print("=" * 50)
    print("All examples completed!")
