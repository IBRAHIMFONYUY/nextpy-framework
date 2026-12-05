"""
NextPy PSX Compiler - Structured Actions System
Replacing regex-based compilation with AST-based action generation
"""

import os
import ast
import re
from typing import Dict, List, Any, Union, Optional, Callable
from dataclasses import dataclass
from enum import Enum

_DEBUG = os.environ.get("NEXTPY_DEBUG") == "1"


class ActionType(Enum):
    """Structured action types"""
    SET_STATE = "SET_STATE"
    SET_STATE_BATCH = "SET_STATE_BATCH"
    GET_STATE = "GET_STATE"
    CALL_FUNCTION = "CALL_FUNCTION"
    CALL_METHOD = "CALL_METHOD"
    BINARY_OP = "BINARY_OP"
    UNARY_OP = "UNARY_OP"
    COMPARE_OP = "COMPARE_OP"
    BOOLEAN_OP = "BOOLEAN_OP"
    CONDITIONAL = "CONDITIONAL"
    LAMBDA = "LAMBDA"
    RETURN = "RETURN"
    PRINT = "PRINT"
    LIST = "LIST"
    DICT = "DICT"
    INDEX = "INDEX"
    ATTRIBUTE = "ATTRIBUTE"
    CONSTANT = "CONSTANT"
    VARIABLE = "VARIABLE"
    FOR_LOOP = "FOR_LOOP"
    WHILE_LOOP = "WHILE_LOOP"
    BREAK = "BREAK"
    CONTINUE = "CONTINUE"
    TRY = "TRY"
    EXCEPT = "EXCEPT"
    AWAIT = "AWAIT"
    ASYNC_CALL = "ASYNC_CALL"
    JSX_UPDATE = "JSX_UPDATE"
    FETCH_DATA = "FETCH_DATA"
    SUBSCRIBE_CRUD_EVENT = "SUBSCRIBE_CRUD_EVENT"
    CALL_SERVER_ACTION = "CALL_SERVER_ACTION"
    IF = "IF"
    NAVIGATE = "NAVIGATE"
    DEFINE_FUNCTION = "DEFINE_FUNCTION"


@dataclass
class Action:
    """Structured action representation"""
    type: ActionType
    data: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert action to dictionary for JSON serialization"""
        result = {
            'type': self.type.value,
            'data': self._serialize_data(self.data)
        }
        if self.metadata:
            result['metadata'] = self.metadata
        return result
    
    def _serialize_data(self, data: Any) -> Any:
        """Recursively serialize data to JSON-compatible format"""
        if isinstance(data, Action):
            return data.to_dict()
        elif isinstance(data, dict):
            return {k: self._serialize_data(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._serialize_data(item) for item in data]
        elif isinstance(data, ActionType):
            return data.value
        else:
            return data


# Module-level constants made available to compiled handlers.  Set via
# ``set_compile_constants()`` before compiling a component's handlers so
# names like ``DARK_THEME_CSS`` resolve to their literal values client-side.
_compile_constants: Dict[str, Any] = {}
_constants_source_cache: Dict[int, Dict[str, Any]] = {}


def _is_literal_safe(value: Any) -> bool:
    """True for values that serialize cleanly to a JS literal."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return True
    if isinstance(value, (list, tuple)):
        return all(_is_literal_safe(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and _is_literal_safe(v) for k, v in value.items())
    return False


def set_compile_constants(func: Optional[Callable] = None, exclude: Optional[set] = None) -> None:
    """Snapshot literal-safe module globals of ``func`` for handler compilation.

    Only plain data (str/int/float/bool/None and nested list/tuple/dict of
    those) is inlined — functions, classes and other objects are skipped.
    ``exclude`` names (state variables, handler params) are removed so
    reactive state always wins over a same-named module constant.
    """
    global _compile_constants
    if func is None:
        _compile_constants = {}
        return
    globs = getattr(func, '__globals__', None) or {}
    key = id(globs)
    cached = _constants_source_cache.get(key)
    if cached is None:
        cached = {
            name: value for name, value in globs.items()
            if not name.startswith('_') and _is_literal_safe(value)
        }
        _constants_source_cache[key] = cached
    excluded = set(exclude or ())
    _compile_constants = {k: v for k, v in cached.items() if k not in excluded}


class ActionCompiler:
    """AST-based action compiler replacing regex-based compilation"""

    # Built-in function mappings
    python_builtins = {
        'len': '__len__',
        'str': 'String',
        'int': 'parseInt',
        'float': 'parseFloat',
        'bool': 'Boolean',
        'list': 'Array.from',
        'dict': '__dict__',
        'set': '__set__',
        'tuple': '__tuple__',
        'range': '__range__',
        'enumerate': '__enumerate__',
        'zip': '__zip__',
        'sum': '__sum__',
        'min': 'Math.min',
        'max': 'Math.max',
        'abs': 'Math.abs',
        'round': 'Math.round',
        'pow': 'Math.pow',
        'sorted': '__sorted__',
        'reversed': '__reversed__',
        'any': '__any__',
        'all': '__all__',
        'map': '__map__',
        'filter': '__filter__',
        'print': 'console.log',
    }

    def __init__(self, constants: Optional[Dict[str, Any]] = None):
        self.current_scope = {}
        self.handler_context = {}
        self.constants = constants or {}
        self.diagnostics: List[str] = []
        self._source: str = ""
        self._handler_name: str = ""
    
    def compile_handler(self, handler_code: str, handler_name: str, state_setter_map: Dict[str, str] = None, clipboard_map: Dict[str, str] = None) -> List[Action]:
        """Compile handler code to structured actions"""
        import ast
        
        # FIX: Store state setter map for this compilation
        self.state_setter_map = state_setter_map or {}
        # Map of use_clipboard copy-fn names -> copied state key
        self.clipboard_map = clipboard_map or {}
        self.diagnostics = []
        self._source = handler_code
        self._handler_name = handler_name
        if _DEBUG: print(f"DEBUG compile_handler: state_setter_map = {self.state_setter_map}")
        
        try:
            # Snapshot module constants for this compilation, minus any names
            # bound locally inside the handler (assignments, params, loop
            # vars, comprehension targets) so locals always shadow constants.
            self.constants = dict(_compile_constants)
            tree = None
            if handler_code.strip().startswith('lambda'):
                wrapped_code = f"({handler_code})"
                tree = ast.parse(wrapped_code, mode='eval')
            else:
                tree = ast.parse(handler_code)
            local_names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                    local_names.add(node.id)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    args = node.args
                    for a in list(args.args) + list(args.kwonlyargs):
                        local_names.add(a.arg)
                    if args.vararg:
                        local_names.add(args.vararg.arg)
                    if args.kwarg:
                        local_names.add(args.kwarg.arg)
                elif isinstance(node, ast.comprehension):
                    for n in ast.walk(node.target):
                        if isinstance(n, ast.Name):
                            local_names.add(n.id)
                elif isinstance(node, (ast.For, ast.AsyncFor)):
                    for n in ast.walk(node.target):
                        if isinstance(n, ast.Name):
                            local_names.add(n.id)
            for name in local_names:
                self.constants.pop(name, None)

            # Handle lambda expressions by wrapping them
            if handler_code.strip().startswith('lambda'):
                # Wrap lambda in a function call to make it valid Python
                if isinstance(tree.body, ast.Lambda):
                    # Compile the lambda body directly
                    action = self._compile_expression(tree.body.body)
                    if action:
                        return [action]
            else:
                # Regular function code
                actions = self._compile_statements(tree.body)
                if self.diagnostics:
                    # Surface unsupported constructs loudly — server console
                    # for the developer, PRINT action for the browser.
                    message = (
                        f"[nextpy] Unsupported Python in client handler "
                        f"'{handler_name}': " + "; ".join(self.diagnostics)
                    )
                    print(f"⚠️  {message}")
                    actions.append(Action(
                        type=ActionType.PRINT,
                        data={"message": message},
                        metadata={"compiler_warning": True},
                    ))
                return actions

            return []
            
        except SyntaxError as e:
            # Fallback for syntax errors
            return [Action(
                type=ActionType.PRINT,
                data={"message": f"Handler compilation error: {e}"},
                metadata={"error": True}
            )]
    
    def _compile_statements(self, stmts: list) -> List[Action]:
        """Compile a list of top-level statements, skipping nested functions"""
        actions = []
        for stmt in stmts:
            # Nested function defs become DEFINE_FUNCTION registrations so
            # callbacks (event listeners, effect helpers) resolve by name.
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                action = self._compile_function_def(stmt)
            elif isinstance(stmt, ast.ClassDef):
                continue
            else:
                action = self._compile_statement(stmt)
            if action:
                actions.append(action)
        return actions

    def _compile_statement(self, node: ast.AST) -> Optional[Action]:
        """Compile a single statement (call, assign, if, return, etc.)"""
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            return self._compile_expression(node.value)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Await):
            # await callServerAction(...) as standalone expression
            return self._compile_expression(node.value.value)
        elif isinstance(node, ast.Assign):
            return self._compile_assignment(node)
        elif isinstance(node, ast.If):
            return self._compile_if(node)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            return self._compile_for(node)
        elif isinstance(node, ast.Return):
            return self._compile_return(node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Attribute):
            return self._compile_expression(node.value)
        elif isinstance(node, ast.Pass):
            return None
        return self._unsupported(node)

    def _unsupported(self, node: ast.AST) -> None:
        """Record a line-precise diagnostic for an unsupported construct."""
        lineno = getattr(node, 'lineno', '?')
        seg = ""
        try:
            seg = ast.get_source_segment(self._source, node) or ""
        except Exception:
            pass
        seg = seg.strip().replace("\n", " ")[:80]
        msg = f"line {lineno}: {type(node).__name__}"
        if seg:
            msg += f" ({seg})"
        if msg not in self.diagnostics:
            self.diagnostics.append(msg)
        return None

    def _compile_expression(self, node: ast.AST) -> Optional[Action]:
        """Compile AST expression to action"""
        if isinstance(node, ast.Call):
            return self._compile_call(node)
        elif isinstance(node, ast.BinOp):
            return self._compile_binary_op(node)
        elif isinstance(node, ast.UnaryOp):
            return self._compile_unary_op(node)
        elif isinstance(node, ast.Compare):
            return self._compile_compare_op(node)
        elif isinstance(node, ast.BoolOp):
            return self._compile_boolean_op(node)
        elif isinstance(node, ast.Name):
            return self._compile_variable(node)
        elif isinstance(node, ast.Constant):
            return self._compile_constant(node)
        elif isinstance(node, ast.List):
            return self._compile_list(node)
        elif isinstance(node, ast.Dict):
            return self._compile_dict(node)
        elif isinstance(node, ast.Subscript):
            return self._compile_index(node)
        elif isinstance(node, ast.Attribute):
            return self._compile_attribute(node)
        elif isinstance(node, ast.Lambda):
            return self._compile_lambda(node)
        elif isinstance(node, ast.IfExp):
            return self._compile_conditional(node)

        return self._unsupported(node)

    def _compile_if(self, node: ast.If) -> Optional[Action]:
        """Compile if/else block to IF action"""
        condition = self._compile_expression(node.test)
        
        # Compile body statements (skip nested functions)
        body_actions = [a.to_dict() for a in self._compile_statements(node.body)]
        
        # Compile else/elif branches
        else_actions = []
        if node.orelse:
            else_actions = [a.to_dict() for a in self._compile_statements(node.orelse)]
        
        return Action(
            type=ActionType.IF,
            data={
                "condition": condition.to_dict() if condition else None,
                "then": body_actions,
                "else": else_actions,
            }
        )

    def _compile_function_def(self, node: ast.AST) -> Optional[Action]:
        """Compile a nested function definition into a DEFINE_FUNCTION action.

        The body is compiled recursively so nested defs, loops and ifs inside
        the callback all work. Args/kwargs-only params are captured by name;
        *args/**kwargs are ignored (unsupported client-side).
        """
        params = [a.arg for a in node.args.args]
        params += [a.arg for a in node.args.kwonlyargs]
        if node.args.vararg:
            params.append(node.args.vararg.arg)
        if node.args.kwarg:
            params.append(node.args.kwarg.arg)

        body_actions = [a.to_dict() for a in self._compile_statements(node.body)]

        return Action(
            type=ActionType.DEFINE_FUNCTION,
            data={
                "name": node.name,
                "params": params,
                "actions": body_actions,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
            }
        )

    def _compile_for(self, node: ast.AST) -> Optional[Action]:
        """Compile a for loop into a FOR_LOOP action.

        Supports single-name targets and tuple unpacking of iterables that
        yield arrays (e.g. ``for a, b in pairs``).
        """
        target = node.target
        if isinstance(target, ast.Name):
            vars_ = [target.id]
        elif isinstance(target, (ast.Tuple, ast.List)):
            vars_ = [e.id for e in target.elts if isinstance(e, ast.Name)]
            if len(vars_) != len(target.elts):
                return None
        else:
            return self._unsupported(target)

        iterable = self._compile_expression(node.iter)
        if iterable is None:
            return None

        body_actions = [a.to_dict() for a in self._compile_statements(node.body)]
        orelse_actions = [a.to_dict() for a in self._compile_statements(node.orelse)] if node.orelse else []

        return Action(
            type=ActionType.FOR_LOOP,
            data={
                "vars": vars_,
                "iter": iterable.to_dict(),
                "body": body_actions,
                "orelse": orelse_actions,
            }
        )

    def _compile_navigate(self, url: str) -> Action:
        """Compile window.location.href assignment to NAVIGATE action"""
        return Action(
            type=ActionType.NAVIGATE,
            data={"url": url}
        )
    
    def _compile_call(self, node: ast.Call) -> Action:
        """Compile function call to action"""
        args = [self._compile_expression(arg) for arg in node.args]
        kwargs = {kw.arg: self._compile_expression(kw.value) for kw in node.keywords if kw.arg}

        # Check if this is a method call using AST structure
        if isinstance(node.func, ast.Attribute):
            # This is a method call (e.g., name.upper)
            object_expr = self._compile_expression(node.func.value)
            method_name = node.func.attr

            # Convert object expression to string representation
            if isinstance(node.func.value, ast.Name):
                object_name = node.func.value.id
            else:
                object_name = self._get_function_name(node.func.value)

            # Convert Python method names to JavaScript equivalents
            python_to_js_methods = {
                # STRINGS
                'upper': 'toUpperCase',
                'lower': 'toLowerCase',
                'casefold': 'toLowerCase',
                'strip': 'trim',
                'lstrip': 'trimStart',
                'rstrip': 'trimEnd',
                'split': 'split',
                'join': 'join',
                'replace': 'replace',
                'find': 'indexOf',
                'rfind': 'lastIndexOf',
                'startswith': 'startsWith',
                'endswith': 'endsWith',

                # ARRAYS
                'append': 'push',
                'pop': 'pop',
                'sort': 'sort',
                'reverse': 'reverse',

                # OBJECTS
                'keys': 'keys',
                'values': 'values',
                'items': 'entries',
                'get': 'get',

                # MATH
                'abs': 'abs',
                'round': 'round',

                # DATE
                'timestamp': 'getTime',

                # JSON
                'loads': 'parse',
                'dumps': 'stringify',

                # SETS
                'add': 'add',
                'remove': 'delete',
            }

            # Special methods that require complex transformations
            SPECIAL_METHODS = {
                # String methods needing complex transforms
                "capitalize": "_transform_capitalize",
                "title": "_transform_title",
                "swapcase": "__swapcase__",
                "rsplit": "__rsplit__",
                "splitlines": "__splitlines__",
                "index": "__index__",
                "rindex": "__rindex__",
                "count": "__count__",
                "isalnum": "__isalnum__",
                "isalpha": "__isalpha__",
                "isascii": "__isascii__",
                "isdigit": "__isdigit__",
                "isdecimal": "__isdecimal__",
                "isnumeric": "__isnumeric__",
                "islower": "__islower__",
                "isupper": "__isupper__",
                "isspace": "__isspace__",
                "istitle": "__istitle__",
                "center": "__center__",
                "ljust": "__ljust__",
                "rjust": "__rjust__",
                "zfill": "__zfill__",
                "partition": "__partition__",
                "rpartition": "__rpartition__",
                "encode": "__encode__",
                "expandtabs": "__expandtabs__",
                "removeprefix": "__removeprefix__",
                "removesuffix": "__removesuffix__",

                # List methods needing complex transforms
                "extend": "__extend__",
                "insert": "_transform_insert",
                "remove": "_transform_remove",
                "clear": "_transform_clear",
                "index": "__list_index__",
                "count": "__list_count__",
                "copy": "__copy__",

                # Dict methods needing complex transforms
                "update": "__update__",
                "pop": "__dict_pop__",
                "popitem": "__popitem__",
                "setdefault": "__setdefault__",
                "clear": "__clear__",
                "copy": "__dict_copy__",

                # Set methods needing complex transforms
                "discard": "__discard__",
                "clear": "__set_clear__",
                "union": "__union__",
                "intersection": "__intersection__",
                "difference": "__difference__",
                "symmetric_difference": "__symmetric_difference__",
                "issubset": "__issubset__",
                "issuperset": "__issuperset__",
                "isdisjoint": "__isdisjoint__",
            }

            # Handle special methods with complex transformations
            if method_name in SPECIAL_METHODS:
                transform_method = getattr(self, SPECIAL_METHODS[method_name])
                return transform_method(object_name, args, kwargs)

            # Convert method name if it's in the mapping
            if method_name in python_to_js_methods:
                method_name = python_to_js_methods[method_name]

            return Action(
                type=ActionType.CALL_METHOD,
                data={
                    "object": object_name,
                    "method": method_name,
                    "args": args,
                    "kwargs": kwargs
                }
            )
        elif isinstance(node.func, ast.Name):
            # This is a simple function call
            func_name = node.func.id

            # use_clipboard hook: `copy(text)` calls are rewritten to the
            # __use_clipboard_copy__ builtin, which also flips the hook's
            # `copied` state and schedules its reset.
            if func_name in getattr(self, 'clipboard_map', {}):
                return Action(
                    type=ActionType.CALL_FUNCTION,
                    data={
                        "function": "__use_clipboard_copy__",
                        "args": args,
                        "kwargs": {
                            "state_key": Action(
                                type=ActionType.CONSTANT,
                                data={"value": self.clipboard_map[func_name]},
                            ),
                        },
                    }
                )

            # Special handling for common functions
            # FIX: Use state_setter_map to identify state setters regardless of naming
            # This supports patterns like [show, change] = useState(False)
            if _DEBUG: print(f"DEBUG _compile_call: func_name={func_name}, state_setter_map={self.state_setter_map}")
            if func_name in self.state_setter_map:
                # This function is a state setter
                state_key = self.state_setter_map[func_name]
                if _DEBUG: print(f"DEBUG _compile_call: Found state setter {func_name} -> {state_key}")
                return Action(
                    type=ActionType.SET_STATE,
                    data={
                        "key": state_key,
                        "value": args[0] if args else {
                            "type": "CONSTANT",
                            "data": {"value": None}
                        }
                    }
                )
            # Fallback: Support setters starting with 'set' for backward compatibility
            elif func_name.startswith('set'):
                # Extract state key from setter name
                # For setCount -> count, setName -> name, setchangemynam -> changemynam,
                # set_active_section -> active_section (snake_case setters keep their
                # underscore-separated name; the leading '_' after 'set' is stripped)
                state_key = func_name[3:].lstrip('_')  # Remove 'set' prefix + '_' separator
                if state_key:  # Make sure there's something after 'set'
                    # If the first letter is uppercase, lowercase it (setCount -> count)
                    # Otherwise keep as-is (setchangemynam -> changemynam)
                    if state_key[0].isupper():
                        state_key = state_key[0].lower() + state_key[1:]
                return Action(
                    type=ActionType.SET_STATE,
                    data={
                        "key": state_key,
                        "value": args[0] if args else {
                            "type": "CONSTANT",
                            "data": {"value": None}
                        }
                    }
                )
            elif func_name == 'callServerAction':
                # callServerAction("action_name", params_dict)
                action_name_arg = args[0] if len(args) > 0 else {"type": "CONSTANT", "data": {"value": ""}}
                params_arg = args[1] if len(args) > 1 else {"type": "DICT", "data": {"entries": {}}}
                return Action(
                    type=ActionType.CALL_SERVER_ACTION,
                    data={
                        "action": action_name_arg.to_dict() if hasattr(action_name_arg, 'to_dict') else action_name_arg,
                        "params": params_arg.to_dict() if hasattr(params_arg, 'to_dict') else params_arg,
                    }
                )
            elif func_name in self.python_builtins:
                # Handle built-in functions
                js_func = self.python_builtins[func_name]
                if func_name == 'print':
                    return Action(
                        type=ActionType.PRINT,
                        data={
                            "args": args
                        }
                    )
                else:
                    return Action(
                        type=ActionType.CALL_FUNCTION,
                        data={
                            "function": js_func,
                            "args": args,
                            "kwargs": kwargs
                        }
                    )
            else:
                return Action(
                    type=ActionType.CALL_FUNCTION,
                    data={
                        "function": func_name,
                        "args": args,
                        "kwargs": kwargs
                    }
                )
        else:
            # Fallback for other function types
            func_name = self._get_function_name(node.func)
            return Action(
                type=ActionType.CALL_FUNCTION,
                data={
                    "function": func_name,
                    "args": args,
                    "kwargs": kwargs
                }
            )
    
    def _compile_binary_op(self, node: ast.BinOp) -> Action:
        """Compile binary operation to action"""
        left = self._compile_expression(node.left)
        right = self._compile_expression(node.right)
        
        op_map = {
            ast.Add: "+",
            ast.Sub: "-", 
            ast.Mult: "*",
            ast.Div: "/",
            ast.Mod: "%",
            ast.Pow: "**",
            ast.LShift: "<<",
            ast.RShift: ">>",
            ast.BitOr: "|",
            ast.BitXor: "^",
            ast.BitAnd: "&",
            ast.FloorDiv: "//"
        }
        
        op = op_map.get(type(node.op), "+")
        
        return Action(
            type=ActionType.BINARY_OP,
            data={
                "left": left.to_dict() if left else None,
                "op": op,
                "right": right.to_dict() if right else None
            }
        )
    
    def _compile_unary_op(self, node: ast.UnaryOp) -> Action:
        """Compile unary operation to action"""
        operand = self._compile_expression(node.operand)
        
        op_map = {
            ast.UAdd: "+",
            ast.USub: "-",
            ast.Not: "not",
            ast.Invert: "~"
        }
        
        op = op_map.get(type(node.op), "-")
        
        return Action(
            type=ActionType.UNARY_OP,
            data={
                "op": op,
                "operand": operand.to_dict() if operand else None
            }
        )
    
    def _compile_compare_op(self, node: ast.Compare) -> Action:
        """Compile comparison operation to action"""
        left = self._compile_expression(node.left)
        ops = []
        comparators = []
        
        for op, comparator in zip(node.ops, node.comparators):
            op_map = {
                ast.Eq: "==",
                ast.NotEq: "!=",
                ast.Lt: "<",
                ast.LtE: "<=",
                ast.Gt: ">",
                ast.GtE: ">=",
                ast.Is: "is",
                ast.IsNot: "is not",
                ast.In: "in",
                ast.NotIn: "not in"
            }
            
            ops.append(op_map.get(type(op), "=="))
            comparators.append(self._compile_expression(comparator))
        
        return Action(
            type=ActionType.COMPARE_OP,
            data={
                "left": left.to_dict() if left else None,
                "ops": ops,
                "comparators": [c.to_dict() if c else None for c in comparators]
            }
        )
    
    def _compile_boolean_op(self, node: ast.BoolOp) -> Action:
        """Compile boolean operation to action"""
        values = [self._compile_expression(value) for value in node.values]
        
        op_map = {
            ast.And: "and",
            ast.Or: "or"
        }
        
        op = op_map.get(type(node.op), "and")
        
        return Action(
            type=ActionType.BOOLEAN_OP,
            data={
                "op": op,
                "values": [v.to_dict() if v else None for v in values]
            }
        )
    
    def _compile_variable(self, node: ast.Name) -> Action:
        """Compile variable reference to action"""
        # Module-level constants inlined as literals (scope resolution)
        if node.id in self.constants:
            value = self.constants[node.id]
            return Action(
                type=ActionType.CONSTANT,
                data={
                    "value": value,
                    "type": type(value).__name__
                }
            )
        return Action(
            type=ActionType.VARIABLE,
            data={
                "name": node.id
            }
        )
    
    def _compile_constant(self, node: ast.Constant) -> Action:
        """Compile constant to action"""
        return Action(
            type=ActionType.CONSTANT,
            data={
                "value": node.value,
                "type": type(node.value).__name__
            }
        )
    
    def _compile_list(self, node: ast.List) -> Action:
        """Compile list to action"""
        elements = [self._compile_expression(elt) for elt in node.elts]
        
        return Action(
            type=ActionType.LIST,
            data={
                "elements": [e.to_dict() if e else None for e in elements]
            }
        )
    
    def _compile_dict(self, node: ast.Dict) -> Action:
        """Compile dictionary to action"""
        keys = []
        values = []
        
        for key, value in zip(node.keys, node.values):
            if key is not None:
                keys.append(self._compile_expression(key))
            else:
                keys.append(None)  # **kwargs
            values.append(self._compile_expression(value))
        
        return Action(
            type=ActionType.DICT,
            data={
                "keys": [k.to_dict() if k else None for k in keys],
                "values": [v.to_dict() if v else None for v in values]
            }
        )
    
    def _compile_index(self, node: ast.Subscript) -> Action:
        """Compile index operation to action"""
        value = self._compile_expression(node.value)
        slice_val = self._compile_expression(node.slice)
        
        return Action(
            type=ActionType.INDEX,
            data={
                "value": value.to_dict() if value else None,
                "slice": slice_val.to_dict() if slice_val else None
            }
        )
    
    def _compile_attribute(self, node: ast.Attribute) -> Action:
        """Compile attribute access to action"""
        value = self._compile_expression(node.value)
        
        return Action(
            type=ActionType.ATTRIBUTE,
            data={
                "object": value.to_dict() if value else None,
                "attr": node.attr
            }
        )
    
    def _compile_lambda(self, node: ast.Lambda) -> Action:
        """Compile lambda to action"""
        args = [arg.arg for arg in node.args.args]
        body = self._compile_expression(node.body)
        
        return Action(
            type=ActionType.LAMBDA,
            data={
                "args": args,
                "body": body.to_dict() if body else None
            }
        )

    def _compile_conditional(self, node: ast.IfExp) -> Action:
        """Compile Python's inline ``A if cond else B`` expression."""
        condition = self._compile_expression(node.test)
        then_value = self._compile_expression(node.body)
        else_value = self._compile_expression(node.orelse)

        return Action(
            type=ActionType.CONDITIONAL,
            data={
                "condition": condition.to_dict() if condition else None,
                "then": then_value.to_dict() if then_value else None,
                "else": else_value.to_dict() if else_value else None,
            }
        )
    
    def _compile_assignment(self, node: ast.Assign) -> Optional[Action]:
        """Compile assignment to action"""
        if len(node.targets) != 1:
            return None
        
        target = node.targets[0]
        
        # Handle window.location.href = "..." -> NAVIGATE
        if (isinstance(target, ast.Attribute) and target.attr == 'href'
            and isinstance(target.value, ast.Attribute) and target.value.attr == 'location'
            and isinstance(target.value.value, ast.Name) and target.value.value.id == 'window'
            and isinstance(node.value, ast.Constant)):
            return self._compile_navigate(node.value.value)
        
        if not isinstance(target, ast.Name):
            return self._unsupported(target)
        
        target_name = target.id
        # Unwrap await: result = await callServerAction(...) -> compile the inner call
        value_node = node.value
        if isinstance(value_node, ast.Await):
            value_node = value_node.value
        value = self._compile_expression(value_node)
        
        # If the value is a CALL_SERVER_ACTION, return it directly
        # (runtime stores result in _server_result state automatically)
        if value and value.type == ActionType.CALL_SERVER_ACTION:
            return value
        
        return Action(
            type=ActionType.SET_STATE,
            data={
                "key": target_name,
                "value": value.to_dict() if value else None
            }
        )
    
    def _compile_return(self, node: ast.Return) -> Optional[Action]:
        """Compile return statement to action"""
        value = self._compile_expression(node.value) if node.value else None
        
        return Action(
            type=ActionType.RETURN,
            data={
                "value": value.to_dict() if value else None
            }
        )
    
    def _transform_remove(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform list.remove() to splice with indexOf"""
        # Python: items.remove("apple") -> JavaScript: items.splice(items.indexOf("apple"), 1)
        return Action(
            type=ActionType.CALL_METHOD,
            data={
                "object": object_name,
                "method": "splice",
                "args": [
                    Action(
                        type=ActionType.CALL_METHOD,
                        data={
                            "object": object_name,
                            "method": "indexOf",
                            "args": [args[0]] if args else [],
                            "kwargs": {}
                        }
                    ),
                    Action(
                        type=ActionType.CONSTANT,
                        data={"value": 1, "type": "int"}
                    )
                ],
                "kwargs": kwargs
            }
        )

    def _transform_insert(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform list.insert() to splice"""
        # Python: items.insert(0, "first") -> JavaScript: items.splice(0, 0, "first")
        if len(args) >= 2:
            return Action(
                type=ActionType.CALL_METHOD,
                data={
                    "object": object_name,
                    "method": "splice",
                    "args": [
                        args[0],  # index
                        Action(
                            type=ActionType.CONSTANT,
                            data={"value": 0, "type": "int"}
                        ),  # delete count
                        args[1]  # element to insert
                    ],
                    "kwargs": kwargs
                }
            )
        return Action(
            type=ActionType.CALL_METHOD,
            data={
                "object": object_name,
                "method": "splice",
                "args": args,
                "kwargs": kwargs
            }
        )

    def _transform_clear(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform list.clear() to length = 0"""
        # Python: items.clear() -> JavaScript: items.length = 0
        return Action(
            type=ActionType.BINARY_OP,
            data={
                "left": Action(
                    type=ActionType.ATTRIBUTE,
                    data={
                        "object": Action(
                            type=ActionType.VARIABLE,
                            data={"name": object_name}
                        ),
                        "attr": "length"
                    }
                ).to_dict(),
                "op": "=",
                "right": Action(
                    type=ActionType.CONSTANT,
                    data={"value": 0, "type": "int"}
                ).to_dict()
            }
        )

    def _transform_count(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform list.count() to filter().length"""
        # Python: items.count("apple") -> JavaScript: items.filter(x => x === "apple").length
        if args:
            return Action(
                type=ActionType.ATTRIBUTE,
                data={
                    "object": Action(
                        type=ActionType.CALL_METHOD,
                        data={
                            "object": object_name,
                            "method": "filter",
                            "args": [
                                Action(
                                    type=ActionType.LAMBDA,
                                    data={
                                        "args": ["x"],
                                        "body": Action(
                                            type=ActionType.COMPARE_OP,
                                            data={
                                                "left": Action(
                                                    type=ActionType.VARIABLE,
                                                    data={"name": "x"}
                                                ).to_dict(),
                                                "ops": ["==="],
                                                "comparators": [args[0].to_dict()]
                                            }
                                        ).to_dict()
                                    }
                                )
                            ],
                            "kwargs": {}
                        }
                    ),
                    "attr": "length"
                }
            )
        return Action(
            type=ActionType.ATTRIBUTE,
            data={
                "object": Action(
                    type=ActionType.VARIABLE,
                    data={"name": object_name}
                ).to_dict(),
                "attr": "length"
            }
        )

    def _transform_copy(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform list.copy() to spread operator"""
        # Python: items.copy() -> JavaScript: [...items]
        return Action(
            type=ActionType.LIST,
            data={
                "elements": [
                    Action(
                        type=ActionType.VARIABLE,
                        data={"name": object_name}
                    )
                ]
            }
        )

    def _transform_capitalize(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform str.capitalize() to charAt(0).toUpperCase() + slice(1)"""
        # Python: text.capitalize() -> JavaScript: text.charAt(0).toUpperCase() + text.slice(1)
        return Action(
            type=ActionType.BINARY_OP,
            data={
                "left": Action(
                    type=ActionType.CALL_METHOD,
                    data={
                        "object": f"{object_name}.charAt(0)",
                        "method": "toUpperCase",
                        "args": [],
                        "kwargs": {}
                    }
                ).to_dict(),
                "op": "+",
                "right": Action(
                    type=ActionType.CALL_METHOD,
                    data={
                        "object": object_name,
                        "method": "slice",
                        "args": [
                            Action(
                                type=ActionType.CONSTANT,
                                data={"value": 1, "type": "int"}
                            )
                        ],
                        "kwargs": {}
                    }
                ).to_dict()
            }
        )

    def _transform_title(self, object_name: str, args: List[Action], kwargs: Dict[str, Action]) -> Action:
        """Transform str.title() to split().map().join()"""
        # Python: text.title() -> JavaScript: text.split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
        return Action(
            type=ActionType.CALL_METHOD,
            data={
                "object": Action(
                    type=ActionType.CALL_METHOD,
                    data={
                        "object": Action(
                            type=ActionType.CALL_METHOD,
                            data={
                                "object": object_name,
                                "method": "split",
                                "args": [
                                    Action(
                                        type=ActionType.CONSTANT,
                                        data={"value": " ", "type": "str"}
                                    )
                                ],
                                "kwargs": {}
                            }
                        ),
                        "method": "map",
                        "args": [
                            Action(
                                type=ActionType.LAMBDA,
                                data={
                                    "args": ["word"],
                                    "body": Action(
                                        type=ActionType.BINARY_OP,
                                        data={
                                            "left": Action(
                                                type=ActionType.CALL_METHOD,
                                                data={
                                                    "object": "word.charAt(0)",
                                                    "method": "toUpperCase",
                                                    "args": [],
                                                    "kwargs": {}
                                                }
                                            ).to_dict(),
                                            "op": "+",
                                            "right": Action(
                                                type=ActionType.CALL_METHOD,
                                                data={
                                                    "object": "word",
                                                    "method": "slice",
                                                    "args": [
                                                        Action(
                                                            type=ActionType.CONSTANT,
                                                            data={"value": 1, "type": "int"}
                                                        )
                                                    ],
                                                    "kwargs": {}
                                                }
                                            ).to_dict()
                                        }
                                    ).to_dict()
                                }
                            )
                        ],
                        "kwargs": {}
                    }
                ),
                "method": "join",
                "args": [
                    Action(
                        type=ActionType.CONSTANT,
                        data={"value": " ", "type": "str"}
                    )
                ],
                "kwargs": {}
            }
        )

    def _get_function_name(self, node: ast.AST) -> str:
        """Extract function name from AST node"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_function_name(node.value)}.{node.attr}"
        else:
            return "unknown"


# Global compiler instance
action_compiler = ActionCompiler()


def compile_handler_to_actions(handler_code: str, handler_name: str, state_setter_map: Dict[str, str] = None, clipboard_map: Dict[str, str] = None) -> List[Dict[str, Any]]:
    """Compile handler code to structured actions (main entry point)"""
    compiler = ActionCompiler()
    actions = compiler.compile_handler(handler_code, handler_name, state_setter_map, clipboard_map)
    return [action.to_dict() for action in actions]
