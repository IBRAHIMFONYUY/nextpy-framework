"""
Component Hydrator - Clean integration with hydration engine
Works with the new engine architecture for proper component management
"""

import sys
import inspect
import ast
import io
import re
import tokenize
from typing import Dict, Any, Optional, Callable, List
from .engine import get_hydration_engine, HydrationEngine


def _strip_string_literals(source: str) -> str:
    """Blank out string literal contents so regex-based hook detection does
    not match ``useState(...)``/``use_clipboard(...)`` inside code samples
    embedded in string literals (e.g. a ``counter_code`` demo string)."""
    try:
        lines = source.splitlines(keepends=True)
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type != tokenize.STRING:
                continue
            (srow, scol), (erow, ecol) = tok.start, tok.end
            for row in range(srow, erow + 1):
                line = lines[row - 1]
                start = scol if row == srow else 0
                end = ecol if row == erow else len(line)
                if start < end:
                    lines[row - 1] = line[:start] + ' ' * (end - start) + line[end:]
        return ''.join(lines)
    except Exception:
        return source


class ComponentHydrator:
    """
    Clean component hydrator that works with the new engine
    """
    
    def __init__(self, engine: Optional[HydrationEngine] = None):
        self.engine = engine or get_hydration_engine()
    
    def extract_component_metadata(self, component_func: Callable) -> Dict[str, Any]:
        """Extract component metadata from function"""
        return {
            "name": component_func.__name__,
            "state": self._extract_state(component_func),
            "handlers": self._extract_handlers(component_func),
            "effects": self._extract_effects(component_func),
        }
    
    def _get_source_safe(self, component_func: Callable) -> str:
        """Get source code without tokenizing (handles JSX syntax)."""
        try:
            # Try inspect.getsource first (works for pure Python)
            return inspect.getsource(component_func)
        except Exception:
            pass
        # Fallback: read file directly using code object line numbers
        try:
            code = component_func.__code__
            filename = code.co_filename
            firstlineno = code.co_firstlineno
            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            # Find the end of the function (next def at same or lower indent)
            start = firstlineno - 1
            end = len(lines)
            for i in range(start + 1, len(lines)):
                line = lines[i]
                if line.startswith('def ') or line.startswith('@') or line.startswith('class '):
                    end = i
                    break
            return ''.join(lines[start:end])
        except Exception:
            return ''

    def _extract_state(self, component_func: Callable) -> Dict[str, Any]:
        """Extract state from useState calls using AST, with regex fallback for JSX syntax"""
        source = self._get_source_safe(component_func)
        if not source:
            return {}

        try:
            tree = ast.parse(source)
        except SyntaxError:
            # JSX syntax isn't valid Python — fall back to regex
            return self._extract_state_regex(component_func)

        state = {}

        # Find the component function node
        func_node = None
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == component_func.__name__:
                func_node = node
                break
        if func_node is None:
            return state

        # Walk the function body for useState/use_clipboard assignments
        for stmt in ast.walk(func_node):
            if not isinstance(stmt, ast.Assign):
                continue
            # [state, setter] = useState(...) or use_clipboard(...)
            if len(stmt.targets) != 1:
                continue
            target = stmt.targets[0]
            if not isinstance(target, (ast.Tuple, ast.List)) or len(target.elts) != 2:
                continue
            if not all(isinstance(e, ast.Name) for e in target.elts):
                continue

            value = stmt.value
            if not isinstance(value, ast.Call):
                continue
            if not isinstance(value.func, ast.Name):
                continue

            hook_name = value.func.id
            state_var = target.elts[0].id
            setter_var = target.elts[1].id

            if hook_name == 'useState':
                # Extract initial value from useState(initial)
                if not value.args:
                    state[state_var] = None
                    continue
                init_node = value.args[0]
                try:
                    # Use ast.literal_eval for safe evaluation
                    init_source = ast.unparse(init_node)
                    state[state_var] = ast.literal_eval(init_source)
                except Exception:
                    # Fallback: try to get a reasonable default
                    if isinstance(init_node, ast.Constant):
                        state[state_var] = init_node.value
                    elif isinstance(init_node, ast.List):
                        state[state_var] = []
                    elif isinstance(init_node, ast.Dict):
                        state[state_var] = {}
                    else:
                        state[state_var] = None
            elif hook_name == 'use_clipboard':
                # use_clipboard returns [copy_fn, copied] where copied is boolean
                state[setter_var] = False

        return state

    def _extract_state_regex(self, component_func: Callable) -> Dict[str, Any]:
        """Fallback regex-based state extraction for components with JSX syntax"""
        try:
            source = self._get_source_safe(component_func)
            if not source:
                return {}
            # Strip string literals to avoid matching useState inside code samples
            source = _strip_string_literals(source)

            state = {}
            # Match [state, setter] = useState(initial) or use_clipboard()
            pattern = r'\[(\w+),\s*(\w+)\]\s*=\s*(useState|use_clipboard)\s*\(([^)]*)\)'
            matches = re.findall(pattern, source)

            for var_name, setter_name, hook_name, initial_value in matches:
                if hook_name == 'use_clipboard':
                    state[setter_name] = False
                    continue

                initial_value = initial_value.strip()
                try:
                    if initial_value.startswith('"') or initial_value.startswith("'"):
                        value = initial_value[1:-1]
                    elif initial_value == 'True':
                        value = True
                    elif initial_value == 'False':
                        value = False
                    elif initial_value == 'None':
                        value = None
                    elif initial_value.isdigit():
                        value = int(initial_value)
                    else:
                        value = ast.literal_eval(initial_value)
                    state[var_name] = value
                except Exception:
                    state[var_name] = initial_value.strip().strip('"\'')

            return state
        except Exception as e:
            print(f"Warning: Could not extract state via regex: {e}")
            return {}
    
    def _extract_handlers(self, component_func: Callable) -> Dict[str, str]:
        """Extract handlers from _handlers attribute or function definition"""
        # Check if handlers are defined as attribute (new way)
        if hasattr(component_func, '_handlers'):
            return getattr(component_func, '_handlers', {})
        
        # Fallback to extracting from function source
        try:
            source = inspect.getsource(component_func)
            lines = source.split('\n')
            handlers = {}
            
            for line in lines:
                # Match handler functions at component level (4+ spaces)
                match = re.match(r'^    def\s+((?:handle|on)_\w+)\s*\([^)]*\)\s*:(.*)', line)
                if match:
                    handler_name = match.group(1)
                    inline_body = match.group(2).strip()
                    # Extract function body
                    func_lines = []
                    if inline_body:
                        # One-liner: body is on the same line
                        func_lines.append(inline_body)
                    else:
                        # Multi-line: body is on following lines
                        i = lines.index(line) + 1
                        while i < len(lines):
                            next_line = lines[i]
                            # Stop if we hit another def or end of component
                            if next_line.startswith('    def ') or (next_line and not next_line.startswith('        ')):
                                break
                            # Add if it's body (starts with 8 spaces)
                            if next_line.startswith('        '):
                                func_lines.append(next_line[8:])  # Remove 8 spaces
                            i += 1
                    
                    # Store handler
                    body = '\n'.join(func_lines).strip()
                    if body:
                        handlers[handler_name] = body
            return handlers
        except Exception as e:
            return {}  # Changed from return(str(e)) to return {}
    
    def _extract_effects(self, component_func: Callable) -> List[Dict[str, Any]]:
        """Extract useEffect calls from component"""
        try:
            # Try to get the original file path
            file_path = None
            if hasattr(component_func, '__module__') and component_func.__module__ in sys.modules:
                module = sys.modules[component_func.__module__]
                if hasattr(module, '__original_file__'):
                    file_path = module.__original_file__
            
            if file_path:
                # Read the original file
                with open(file_path, 'r', encoding='utf-8') as f:
                    source = f.read()
            else:
                # Fallback to inspect.getsource
                source = inspect.getsource(component_func)
            
            # Use the existing _extract_effects_from_source method
            return self._extract_effects_from_source(source)
        except Exception as e:
            print(f"Warning: Could not extract effects: {e}")
            return []
    
    def _extract_effects_from_source(self, source: str) -> List[Dict[str, Any]]:
        """Extract useEffect calls from source"""
        effects = []
        
        # Match useEffect patterns
        pattern = r'useEffect\s*\(\s*([^,]+)\s*,\s*(\[[^\]]*\])\s*\)'
        matches = re.findall(pattern, source)
        
        for func_name, deps in matches:
            effects.append({
                'function': func_name.strip(),
                'dependencies': deps,
            })
        
        return effects
    
    def register_component(self, component_func: Callable, props: Dict[str, Any] = None,
                           hydrate: str = 'eager') -> str:
        """Register a component for hydration"""
        metadata = self.extract_component_metadata(component_func)
        
        # Execute the component function to get the result
        if props is None:
            result = component_func()
        else:
            result = component_func(props)
        
        # Handle different return types
        if hasattr(result, 'to_html'):
            # This is a PSX element - get the HTML
            html = result.to_html()
        elif hasattr(result, '__html__'):
            # This is an HTML string
            html = result.__html__
        else:
            # Convert to HTML string
            html = str(result)
        
        # Use the engine's HTML wrapper to properly hydrate the component
        component_id = self.engine.register_component({
            'name': metadata['name'],
            'state': metadata['state'],
            'handlers': metadata['handlers'],
            'effects': metadata.get('effects', []),
            'props': props or {},
            'hydrate': hydrate,
        })
        wrapped_html = self.engine.generate_html_wrapper(component_id, html, metadata['state'], hydrate=hydrate)
        
        # Emit only this component's hydration script.
        hydration_script = self.engine.generate_hydration_script(component_id)
        
        # Combine HTML and script
        return f"{wrapped_html}\n<script type='text/javascript'>\n{hydration_script}\n</script>"
    
    def wrap_component_html(self, component_id: str, html: str,
                          state: Dict[str, Any], hydrate: str = 'eager') -> str:
        """Wrap component HTML with hydration data"""
        return self.engine.generate_html_wrapper(component_id, html, state, hydrate=hydrate)
    
    def generate_hydration_script(self, component_id: Optional[str] = None) -> str:
        """Generate hydration script for one component (or all if omitted)."""
        return self.engine.generate_hydration_script(component_id)


# Global component hydrator instance
_component_hydrator = ComponentHydrator()


def get_component_hydrator() -> ComponentHydrator:
    """Get the global component hydrator"""
    return _component_hydrator


def hydrate_component(component_func: Callable, props: Dict[str, Any], 
                     html: str) -> tuple[str, str]:
    """
    Hydrate a component with interactivity
    
    Returns: (hydrated_html, hydration_script)
    """
    hydrator = get_component_hydrator()
    component_id = hydrator.register_component(component_func, props)
    
    # Extract state from metadata
    metadata = hydrator.extract_component_metadata(component_func)
    state = metadata['state']
    
    # Wrap HTML with hydration data
    hydrated_html = hydrator.wrap_component_html(component_id, html, state)
    
    # Generate hydration script
    hydration_script = hydrator.generate_hydration_script()
    
    return hydrated_html, hydration_script
