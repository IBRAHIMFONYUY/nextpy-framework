"""
NextPy PSX Handler Compiler - AST-based Handler Extraction and Compilation
Replacing regex-based handler extraction with proper AST parsing
"""

import os
import ast
import inspect
import hashlib
import re
from typing import Dict, List, Any, Optional, Tuple, Callable
from .actions import compile_handler_to_actions, ActionType, set_compile_constants

_DEBUG = os.environ.get("NEXTPY_DEBUG") == "1"


def _get_python_call_placeholder_from_lambda_code(lambda_code: str) -> str:
    """Generate a python_call_lambda_* placeholder from lambda code"""
    try:
        normalized = re.sub(r'\s+', ' ', lambda_code)
        digest = hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:16]
        return f"python_call_lambda_{digest}"
    except Exception:
        return f"python_call_lambda_{hashlib.sha256(lambda_code.encode()).hexdigest()[:16]}"


class HandlerCompiler(ast.NodeVisitor):
    """AST-based handler compiler extracting and compiling handlers"""
    
    def __init__(self):
        self.handlers: Dict[str, List[Dict[str, Any]]] = {}
        self.current_function: Optional[str] = None
        self.handler_assignments: Dict[str, str] = {}
        self.component_context: Optional[str] = None
        # FIX: Track useState assignments to map setters to state variables
        self.state_setter_map: Dict[str, str] = {}  # {setter_name: state_var_name}
        # Track use_clipboard unpacking: {copy_fn_name: copied_state_name}
        self.clipboard_map: Dict[str, str] = {}
    
    def extract_handlers(self, source: str) -> Dict[str, List[Dict[str, Any]]]:
        """Backwards-compatible handler extraction from a source string.

        Older callers passed raw Python source containing ``def`` handler
        functions; the modern API is ``extract_handlers_from_function`` /
        ``extract_inline_handlers``. This shim parses the source, extracts
        each top-level ``def`` block, and compiles it like a named handler.
        """
        handlers: Dict[str, List[Dict[str, Any]]] = {}
        if not isinstance(source, str):
            return handlers

        import re as _re
        lines = source.split('\n')
        current = None
        buf: List[str] = []

        def _flush():
            nonlocal current, buf
            if current and buf:
                code = '\n'.join(buf)
                try:
                    compiled = compile_handler_to_actions(
                        code, f"handler_{current}")
                    if compiled:
                        handlers[current] = compiled
                except Exception:
                    handlers[current] = [{'type': 'RAW', 'code': code}]
            current, buf = None, []

        for line in lines:
            m = _re.match(r'\s*def\s+(\w+)\s*\(', line)
            if m:
                _flush()
                current = m.group(1)
                buf = [line]
            elif current and (line.startswith('    ') or line.startswith('\t') or not line.strip()):
                buf.append(line)
            elif current and line.strip() and not line.startswith((' ', '\t')):
                _flush()
        _flush()
        return handlers

    def extract_handlers_from_function(self, func: Callable, component_name: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Extract and compile handlers from a component function"""
        self.handlers.clear()
        self.handler_assignments.clear()
        self.state_setter_map.clear()  # FIX: Clear state setter map
        self.clipboard_map.clear()
        self.component_context = component_name

        # Scope resolution: snapshot module constants for handler compilation.
        # State variable names are excluded so reactive state wins.
        try:
            set_compile_constants(func, exclude={'e', 'event', 'props'})
        except Exception:
            pass

        try:
            # Get the source code
            source = inspect.getsource(func)
            
            # Parse the AST
            tree = ast.parse(source)
            
            # Visit the AST to extract handlers
            self.visit(tree)

            # Re-snapshot constants now that state setter names are known so
            # useState variables are never shadowed by module constants.
            try:
                set_compile_constants(
                    func,
                    exclude=set(self.state_setter_map.values()) | {'e', 'event', 'props'},
                )
            except Exception:
                pass

            # Compile handler assignments (create_onclick, etc.)
            self._compile_handler_assignments()
            
            if _DEBUG: print(f"DEBUG: Final state_setter_map: {self.state_setter_map}")
            return self.handlers
            
        except (OSError, SyntaxError, TypeError) as e:
            if _DEBUG:
                print(f"Handler extraction error: {e}")
            # Try direct file-based extraction for PSX files
            try:
                return self._extract_from_psx_file(func)
            except Exception as e2:
                if _DEBUG:
                    print(f"PSX file extraction error: {e2}")
                # Return empty handlers dict instead of failing
                return {}
    
    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit function definition"""
        self.current_function = node.name
        
        # Look for handler assignments within the function
        for child in node.body:
            if isinstance(child, ast.Assign):
                self._visit_assignment(child)
            elif isinstance(child, ast.Expr) and isinstance(child.value, ast.Call):
                self._visit_expression(child.value)
        
        self.current_function = None
    
    def _visit_assignment(self, node: ast.Assign) -> None:
        """Visit assignment to extract handler assignments and useState assignments"""
        # FIX: Handle tuple unpacking assignments like [show, change] = useState(False)
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple):
            # This is a tuple unpacking assignment
            targets = node.targets[0].elts
            value = node.value
            
            # Check if this is a useState call
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
                func_name = value.func.id
                if func_name == 'useState':
                    # This is a useState assignment
                    # Pattern: [state_var, setter_func] = useState(initial_value)
                    if len(targets) == 2:
                        state_var = targets[0]
                        setter_func = targets[1]
                        if isinstance(state_var, ast.Name) and isinstance(setter_func, ast.Name):
                            # Map the setter function name to the state variable name
                            self.state_setter_map[setter_func.id] = state_var.id
                            if _DEBUG: print(f"DEBUG: Tracked useState assignment: {setter_func.id} -> {state_var.id}")
                elif func_name == 'use_clipboard':
                    # Pattern: [copy_fn, copied_var] = use_clipboard(timeout)
                    if len(targets) == 2:
                        copy_fn = targets[0]
                        copied_var = targets[1]
                        if isinstance(copy_fn, ast.Name) and isinstance(copied_var, ast.Name):
                            self.clipboard_map[copy_fn.id] = copied_var.id
                            if _DEBUG: print(f"DEBUG: Tracked use_clipboard assignment: {copy_fn.id} -> {copied_var.id}")
            return
        
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            return
        
        target_name = node.targets[0].id
        value = node.value
        
        # Check for create_on... assignments
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
            func_name = value.func.id
            if func_name.startswith('create_on'):
                # Store the assignment for later compilation
                self.handler_assignments[target_name] = ast.unparse(value)
        
        # Check for lambda assignments
        elif isinstance(value, ast.Lambda):
            # Lambda handlers
            lambda_code = ast.unparse(value)
            placeholder = _get_python_call_placeholder_from_lambda_code(lambda_code)
            # FIX: Pass state setter map to action compiler
            actions = compile_handler_to_actions(lambda_code, target_name, self.state_setter_map, self.clipboard_map)
            if actions:
                self.handlers[placeholder] = actions
    
    def _visit_expression(self, node: ast.Call) -> None:
        """Visit expression to extract direct function calls"""
        # This could be used for inline handlers
        pass
    
    def _compile_handler_assignments(self) -> None:
        """Compile handler assignments to structured actions"""
        for handler_name, assignment_code in self.handler_assignments.items():
            try:
                # Parse the assignment to extract the lambda
                tree = ast.parse(assignment_code)
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        # Extract the lambda argument
                        if node.args and isinstance(node.args[0], ast.Lambda):
                            lambda_node = node.args[0]
                            # The runtime hashes the *full* lambda source (including
                            # ``lambda e:``), so keep the placeholder generation in
                            # sync.  Hashing only the body produced a second,
                            # unmatchable handler key and forced the fragile
                            # Python-to-JS fallback.
                            lambda_code = ast.unparse(lambda_node).strip()
                            
                            # Generate placeholder key
                            placeholder = _get_python_call_placeholder_from_lambda_code(lambda_code)
                            
                            # FIX: Pass state setter map to action compiler
                            actions = compile_handler_to_actions(lambda_code, handler_name, self.state_setter_map, self.clipboard_map)
                            if actions:
                                self.handlers[placeholder] = actions
                            break
            except Exception as e:
                print(f"Handler compilation error for {handler_name}: {e}")
    
    def _extract_from_psx_file(self, func: Callable) -> Dict[str, List[Dict[str, Any]]]:
        """Extract handlers directly from PSX file when inspect.getsource fails"""
        handlers = {}
        
        try:
            # Get the file path from the function
            file_path = None
            if hasattr(func, '__module__'):
                module_name = func.__module__
                import sys
                import os
                
                # FIRST: Try module.__original_file__ (set by JSX transformer before exec)
                mod = sys.modules.get(module_name)
                if mod and hasattr(mod, '__original_file__'):
                    potential = mod.__original_file__
                    if os.path.exists(potential):
                        file_path = potential
                
                # Fallback: try sys.path
                if not file_path:
                    for path in sys.path:
                        potential_file = os.path.join(path, module_name.replace('.', '/') + '.psx')
                        if os.path.exists(potential_file):
                            file_path = potential_file
                            break
            
            if not file_path:
                # Try to get file from inspect
                try:
                    file_path = inspect.getfile(func)
                except:
                    return {}
            
            if not file_path:
                return {}
            
            # Read the source file directly (PSX or PY)
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find the component function
            func_name = func.__name__
            func_pattern = rf'^\s*def\s+{re.escape(func_name)}\s*\([^)]*\)\s*:'
            
            lines = content.split('\n')
            func_start = None
            func_indent = 0
            
            for i, line in enumerate(lines):
                if re.match(func_pattern, line):
                    func_start = i
                    func_indent = len(line) - len(line.lstrip(' '))
                    break
            
            if func_start is None:
                return {}
            
            # Extract function body
            func_lines = []
            for i in range(func_start + 1, len(lines)):
                line = lines[i]
                if not line.strip():
                    func_lines.append(line)
                    continue
                
                line_indent = len(line) - len(line.lstrip(' '))
                if line_indent <= func_indent and line.strip():
                    break
                
                func_lines.append(line)
            
            func_content = '\n'.join(func_lines)
            
            # FIX: Extract useState assignments to build state_setter_map
            # Pattern to match: [show, change] = useState(False) or (show, change) = useState(False)
            usestate_pattern = r'[\[\(](\w+)\s*,\s*(\w+)[\]\)]\s*=\s*useState\s*\('
            usestate_matches = re.findall(usestate_pattern, func_content)
            state_setter_map = {}
            for state_var, setter_func in usestate_matches:
                state_setter_map[setter_func] = state_var
                if _DEBUG: print(f"DEBUG: Tracked useState from regex: {setter_func} -> {state_var}")

            useclipboard_pattern = r'[\[\(](\w+)\s*,\s*(\w+)[\]\)]\s*=\s*use_clipboard\s*\('
            clipboard_map = {}
            for copy_fn, copied_var in re.findall(useclipboard_pattern, func_content):
                clipboard_map[copy_fn] = copied_var
                if _DEBUG: print(f"DEBUG: Tracked use_clipboard from regex: {copy_fn} -> {copied_var}")

            # Extract create_onclick handlers using regex
            # Pattern to match: handleClick = create_onclick(lambda e: setName(name.upper()))
            # Need to handle nested parentheses in lambda body using greedy match
            create_pattern = r'(\w+)\s*=\s*create_onclick\(\s*lambda\s+[^:]+:\s*(.+)\)'
            matches = re.findall(create_pattern, func_content)
            if _DEBUG: print(f"DEBUG: Regex pattern: {create_pattern}")
            if _DEBUG: print(f"DEBUG: Regex matches: {matches}")

            for handler_name, lambda_code in matches:
                try:
                    # Clean up the lambda code - remove whitespace
                    clean_code = lambda_code.rstrip()
                    if _DEBUG: print(f"DEBUG: Compiling handler {handler_name} with code: {clean_code}")

                    # Generate placeholder key
                    placeholder = _get_python_call_placeholder_from_lambda_code(clean_code)

                    # FIX: Pass state_setter_map to compile_handler_to_actions
                    actions = compile_handler_to_actions(clean_code, handler_name, state_setter_map, clipboard_map)
                    if _DEBUG: print(f"DEBUG: Compiled actions for {handler_name}: {actions}")
                    if actions:
                        handlers[placeholder] = actions
                except Exception as e:
                    print(f"Handler compilation error for {handler_name}: {e}")
            
            # Also look for inline lambda handlers
            inline_pattern = r'onclick=\{lambda\s+[^:]+:\s*([^}]+)\}'
            inline_matches = re.findall(inline_pattern, func_content)
            
            for i, lambda_code in enumerate(inline_matches):
                try:
                    clean_code = lambda_code.strip()
                    actions = compile_handler_to_actions(clean_code, f'inline_handler_{i}', state_setter_map, clipboard_map)
                    if actions:
                        handlers[f'inline_handler_{i}'] = actions
                except Exception as e:
                    print(f"Inline handler compilation error: {e}")
            
            # Extract regular function definitions as handlers
            # Pattern: def handle_something(e): or def handle_something(event):
            func_def_pattern = r'^(\s*)def\s+(\w+)\s*\([^)]*\)\s*:'
            lines = func_content.split('\n')
            i = 0
            while i < len(lines):
                match = re.match(func_def_pattern, lines[i])
                if match:
                    handler_name = match.group(2)
                    body_indent = len(match.group(1)) + 4
                    body_lines = []
                    i += 1
                    while i < len(lines):
                        line = lines[i]
                        if not line.strip():
                            body_lines.append(line)
                            i += 1
                            continue
                        line_indent = len(line) - len(line.lstrip(' '))
                        if line_indent < body_indent and line.strip():
                            break
                        body_lines.append(line)
                        i += 1
                    body_code = '\n'.join(body_lines)
                    if body_code.strip():
                        try:
                            import textwrap
                            body_code = textwrap.dedent(body_code)
                            actions = compile_handler_to_actions(body_code, handler_name, state_setter_map, clipboard_map)
                            if actions:
                                handlers[handler_name] = actions
                                if _DEBUG: print(f"DEBUG: Extracted function handler: {handler_name} -> {len(actions)} actions")
                        except Exception as e:
                            print(f"Function handler compilation error for {handler_name}: {e}")
                else:
                    i += 1
            
            return handlers
            
        except Exception as e:
            print(f"PSX file extraction error: {e}")
            return {}
    
    def extract_inline_handlers(self, html_content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract inline handlers from HTML content"""
        inline_handlers = {}
        
        # Look for inline lambda handlers in HTML
        import re
        
        # Pattern to find inline handlers like onclick={lambda e: setCount(count + 1)}
        pattern = r'([a-zA-Z_][a-zA-Z0-9_]*)=\{lambda\s+[^:]+:\s*([^}]+)\}'
        
        matches = re.findall(pattern, html_content)
        for event_type, handler_code in matches:
            try:
                # Clean up the handler code
                clean_code = handler_code.strip()
                
                # Compile to actions
                actions = compile_handler_to_actions(clean_code, f"inline_{event_type}")
                if actions:
                    inline_handlers[f"inline_{event_type}"] = actions
            except Exception as e:
                print(f"Inline handler compilation error: {e}")
        
        return inline_handlers


class EnhancedHandlerExtractor:
    """Enhanced handler extraction using AST parsing"""
    
    def __init__(self):
        self.compiler = HandlerCompiler()
    
    def extract_all_handlers(self, component_func: Callable, component_name: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Extract all handlers from a component"""
        handlers = {}
        
        # Extract function-based handlers
        function_handlers = self.compiler.extract_handlers_from_function(component_func, component_name)
        handlers.update(function_handlers)
        
        # Extract create_on... handlers
        create_handlers = self._extract_create_handlers(component_func)
        handlers.update(create_handlers)
        
        return handlers
    
    def _extract_create_handlers(self, component_func: Callable) -> Dict[str, List[Dict[str, Any]]]:
        """Extract handlers created with create_on... utilities"""
        handlers = {}
        
        try:
            source = inspect.getsource(component_func)
            tree = ast.parse(source)

            # Build {setter: state} map so create_on* lambdas resolve setters
            # like setCounter -> count instead of the lossy name fallback.
            setter_map: Dict[str, str] = {}
            clipboard_map: Dict[str, str] = {}
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], (ast.Tuple, ast.List))
                    and len(node.targets[0].elts) == 2
                    and all(isinstance(e, ast.Name) for e in node.targets[0].elts)
                    and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name)
                ):
                    if node.value.func.id == 'useState':
                        setter_map[node.targets[0].elts[1].id] = node.targets[0].elts[0].id
                    elif node.value.func.id == 'use_clipboard':
                        # [copy_fn, copied_var] = use_clipboard(...)
                        clipboard_map[node.targets[0].elts[0].id] = node.targets[0].elts[1].id

            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                        target_name = node.targets[0].id
                        value = node.value
                        
                        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
                            func_name = value.func.id
                            if func_name.startswith('create_on'):
                                # Extract the lambda
                                if value.args and isinstance(value.args[0], ast.Lambda):
                                    lambda_node = value.args[0]
                                    lambda_code = ast.unparse(lambda_node.body)
                                    
                                    # Generate placeholder key
                                    placeholder = _get_python_call_placeholder_from_lambda_code(lambda_code)
                                    
                                    # Compile to actions
                                    actions = compile_handler_to_actions(lambda_code, target_name, setter_map, clipboard_map)
                                    if actions:
                                        handlers[placeholder] = actions
        except Exception as e:
            if _DEBUG:
                print(f"Create handler extraction error: {e}")
            # Try direct file-based extraction
            file_handlers = self._extract_from_psx_file(component_func)
            handlers.update(file_handlers)
        
        return handlers
    
    def _extract_from_psx_file(self, func: Callable) -> Dict[str, List[Dict[str, Any]]]:
        """Extract handlers directly from PSX file when inspect.getsource fails"""
        handlers = {}
        
        try:
            # Get the file path from the function
            file_path = None
            if hasattr(func, '__module__'):
                module_name = func.__module__
                if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor looking for module: {module_name}")
                import sys
                import os
                import re
                
                # FIRST: Try module.__original_file__ (set by JSX transformer before exec)
                mod = sys.modules.get(module_name)
                if mod and hasattr(mod, '__original_file__'):
                    potential = mod.__original_file__
                    if os.path.exists(potential):
                        file_path = potential
                        if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor found via __original_file__: {file_path}")
                
                # Fallback: find the source file
                pages_paths = []
                for ext in ('.psx', '.py'):
                    pages_paths.extend([
                        os.path.join(os.getcwd(), 'pages', module_name + ext),
                        os.path.join(os.getcwd(), '..', 'pages', module_name + ext),
                    ])
                
                for potential_file in pages_paths:
                    if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor checking pages path: {potential_file}")
                    if os.path.exists(potential_file):
                        file_path = potential_file
                        if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor found PSX file in pages: {file_path}")
                        break
                
                # If not found in pages, try sys.path
                if not file_path:
                    for path in sys.path:
                        potential_file = os.path.join(path, module_name.replace('.', '/') + '.psx')
                        if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor checking sys.path: {potential_file}")
                        if os.path.exists(potential_file):
                            file_path = potential_file
                            if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor found PSX file in sys.path: {file_path}")
                            break
            
            # Try module.__original_file__ (set by JSX transformer before exec)
            if not file_path and hasattr(func, '__module__'):
                import sys as _sys
                mod = _sys.modules.get(func.__module__)
                if mod and hasattr(mod, '__original_file__'):
                    potential = mod.__original_file__
                    if os.path.exists(potential):
                        file_path = potential
                        if _DEBUG: print(f"DEBUG: EnhancedHandlerExtractor found via __original_file__: {file_path}")
            
            if not file_path:
                # Try to get file from inspect
                try:
                    file_path = inspect.getfile(func)
                except:
                    return {}
            
            if not file_path:
                return {}
            
            # Read the source file directly (PSX or PY)
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find the component function
            func_name = func.__name__
            func_pattern = rf'^\s*def\s+{re.escape(func_name)}\s*\([^)]*\)\s*:'
            
            lines = content.split('\n')
            func_start = None
            func_indent = 0
            
            for i, line in enumerate(lines):
                if re.match(func_pattern, line):
                    func_start = i
                    func_indent = len(line) - len(line.lstrip(' '))
                    break
            
            if func_start is None:
                return {}
            
            # Extract function body
            func_lines = []
            for i in range(func_start + 1, len(lines)):
                line = lines[i]
                if not line.strip():
                    func_lines.append(line)
                    continue
                
                line_indent = len(line) - len(line.lstrip(' '))
                if line_indent <= func_indent and line.strip():
                    break
                
                func_lines.append(line)
            
            func_content = '\n'.join(func_lines)
            
            # FIX: Extract useState assignments to build state_setter_map
            # Pattern to match: [show, change] = useState(False) or (show, change) = useState(False)
            usestate_pattern = r'[\[\(](\w+)\s*,\s*(\w+)[\]\)]\s*=\s*useState\s*\('
            usestate_matches = re.findall(usestate_pattern, func_content)
            state_setter_map = {}
            for state_var, setter_func in usestate_matches:
                state_setter_map[setter_func] = state_var
                if _DEBUG: print(f"DEBUG: Tracked useState from regex: {setter_func} -> {state_var}")

            useclipboard_pattern = r'[\[\(](\w+)\s*,\s*(\w+)[\]\)]\s*=\s*use_clipboard\s*\('
            clipboard_map = {}
            for copy_fn, copied_var in re.findall(useclipboard_pattern, func_content):
                clipboard_map[copy_fn] = copied_var
                if _DEBUG: print(f"DEBUG: Tracked use_clipboard from regex: {copy_fn} -> {copied_var}")

            # Extract create_onclick handlers using regex
            # Pattern to match: handleClick = create_onclick(lambda e: setName(name.upper()))
            # Need to handle nested parentheses in lambda body using greedy match
            create_pattern = r'(\w+)\s*=\s*create_onclick\(\s*lambda\s+[^:]+:\s*(.+)\)'
            matches = re.findall(create_pattern, func_content)
            if _DEBUG: print(f"DEBUG: Regex pattern: {create_pattern}")
            if _DEBUG: print(f"DEBUG: Regex matches: {matches}")

            for handler_name, lambda_code in matches:
                try:
                    # Clean up the lambda code - remove whitespace
                    clean_code = lambda_code.rstrip()
                    if _DEBUG: print(f"DEBUG: Compiling handler {handler_name} with code: {clean_code}")

                    # Generate placeholder key
                    placeholder = _get_python_call_placeholder_from_lambda_code(clean_code)

                    # FIX: Pass state_setter_map to compile_handler_to_actions
                    actions = compile_handler_to_actions(clean_code, handler_name, state_setter_map, clipboard_map)
                    if _DEBUG: print(f"DEBUG: Compiled actions for {handler_name}: {actions}")
                    if actions:
                        handlers[placeholder] = actions
                except Exception as e:
                    print(f"Handler compilation error for {handler_name}: {e}")
            
            # Also look for inline lambda handlers
            inline_pattern = r'onclick=\{lambda\s+[^:]+:\s*([^}]+)\}'
            inline_matches = re.findall(inline_pattern, func_content)
            
            for i, lambda_code in enumerate(inline_matches):
                try:
                    clean_code = lambda_code.strip()
                    actions = compile_handler_to_actions(clean_code, f'inline_handler_{i}', state_setter_map, clipboard_map)
                    if actions:
                        handlers[f'inline_handler_{i}'] = actions
                except Exception as e:
                    print(f"Inline handler compilation error: {e}")
            
            # Extract regular function definitions as handlers
            # Skip functions used as useEffect callbacks — they are client
            # effects, not event handlers, and must not be compiled as handlers.
            effect_func_names = set()
            for m in re.finditer(r'useEffect\s*\(\s*(\w+)\s*,', func_content):
                effect_func_names.add(m.group(1))
            
            # Remove useEffect callback function definitions (including their
            # bodies) from the content so nested functions aren't extracted.
            if effect_func_names:
                lines_to_remove = set()
                fdef_lines_check = func_content.split('\n')
                for idx, line in enumerate(fdef_lines_check):
                    m = re.match(r'^(\s*)def\s+(\w+)\s*\(', line)
                    if m and m.group(2) in effect_func_names:
                        func_indent = len(m.group(1))
                        # Mark this line and all more-indented lines as removed
                        lines_to_remove.add(idx)
                        for j in range(idx + 1, len(fdef_lines_check)):
                            l2 = fdef_lines_check[j]
                            if not l2.strip():
                                continue
                            indent2 = len(l2) - len(l2.lstrip(' '))
                            if indent2 <= func_indent:
                                break
                            lines_to_remove.add(j)
                # Rebuild func_content without those lines
                func_content = '\n'.join(
                    l for i, l in enumerate(fdef_lines_check) if i not in lines_to_remove
                )
            
            func_def_pattern = r'^(\s*)def\s+(\w+)\s*\(\s*\w*\s*\)\s*:'
            fdef_lines = func_content.split('\n')
            fi = 0
            while fi < len(fdef_lines):
                fdef_match = re.match(func_def_pattern, fdef_lines[fi])
                if fdef_match:
                    handler_name = fdef_match.group(2)
                    if handler_name in effect_func_names:
                        fi += 1
                        continue
                    body_indent = len(fdef_match.group(1)) + 4
                    body_lines = []
                    fi += 1
                    while fi < len(fdef_lines):
                        line = fdef_lines[fi]
                        if not line.strip():
                            body_lines.append(line)
                            fi += 1
                            continue
                        line_indent = len(line) - len(line.lstrip(' '))
                        if line_indent < body_indent and line.strip():
                            break
                        body_lines.append(line)
                        fi += 1
                    body_code = '\n'.join(body_lines)
                    if body_code.strip():
                        try:
                            import textwrap
                            body_code = textwrap.dedent(body_code)
                            actions = compile_handler_to_actions(body_code, handler_name, state_setter_map, clipboard_map)
                            if actions:
                                handlers[handler_name] = actions
                                if _DEBUG: print(f"DEBUG: Extracted function handler (enhanced): {handler_name} -> {len(actions)} actions")
                        except Exception as e:
                            print(f"Function handler compilation error for {handler_name}: {e}")
                else:
                    fi += 1
            
            return handlers
            
        except Exception as e:
            print(f"PSX file extraction error: {e}")
            return {}


# Global enhanced extractor instance
enhanced_extractor = EnhancedHandlerExtractor()


def extract_handlers_compiled(component_func: Callable, component_name: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """Main entry point for enhanced handler extraction"""
    return enhanced_extractor.extract_all_handlers(component_func, component_name)
