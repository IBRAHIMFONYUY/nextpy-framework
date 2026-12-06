"""
PSX Runtime - Unified runtime with production-grade security
Integrates AST nodes, safe evaluation, and logic execution
"""

import ast
import html
import re
from typing import Any, Dict, List, Optional, Union
from .ast_nodes import (
    PSXNode, PSXNodeUnion, ExpressionNode, LogicNode, IfNode, ForNode, WhileNode, TryNode, PSXASTParser,
    ElementNode, TextNode, ComponentNode, FragmentNode
)
from .evaluator import SafeExpressionEngine


class PSXRuntimeError(Exception):
    """Runtime error with context information"""
    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.context = context or {}


class PSXRuntime:
    """Production-grade PSX runtime with AST integration"""
    
    def __init__(self, context: Dict[str, Any] = None):
        self.context = context or {}
        self.evaluator = SafeExpressionEngine(self.context)
        self.ast_parser = PSXASTParser()
        
        # Performance: Cache compiled expressions
        self._expression_cache: Dict[str, Any] = {}
        
        # Context stack for proper variable scoping in nested loops
        self._context_stack = [self.context] if context else [{}]
    
    def update_context(self, new_context: Dict[str, Any]):
        """Update the runtime context with new variables"""
        self.context.update(new_context)
        # Update evaluator context
        self.evaluator.context = self.context
        # Clear cache since context changed
        self._expression_cache.clear()
    
    def push_context(self, new_context: Dict[str, Any]):
        """Push a new context onto the stack for nested scoping"""
        self._context_stack.append(new_context)
        self.context = new_context
        self.evaluator.context = new_context
    
    def pop_context(self):
        """Pop the current context and restore the previous one"""
        if len(self._context_stack) > 1:
            self._context_stack.pop()
            self.context = self._context_stack[-1]
            self.evaluator.context = self.context
    
    def lookup_variable(self, var_name: str) -> Any:
        """Look up variable in the context stack (top-down)"""
        for ctx in reversed(self._context_stack):
            if var_name in ctx:
                return ctx[var_name]
        raise KeyError(f"Variable '{var_name}' not found in context")
    
    def evaluate_expression(self, expression: str) -> Any:
        """Safely evaluate an expression with caching"""
        # Check cache first
        if expression in self._expression_cache:
            return self._expression_cache[expression]
        
        # Normalize whitespace — JSX expressions often contain newlines/indentation
        # that break Python's parser (e.g. multi-line string concatenation).
        normalized = ' '.join(expression.split())
        
        try:
            result = self.evaluator.evaluate(normalized)
            # Cache simple expressions
            if self._is_cacheable(normalized):
                self._expression_cache[expression] = result
            return result
        except Exception as e:
            raise PSXRuntimeError(f"Expression evaluation failed: {expression}. Error: {e}")
    
    def evaluate_ast_expression(self, expression_node: ExpressionNode) -> Any:
        """Evaluate parsed AST expression node"""
        if expression_node.parsed_expression:
            return self.evaluator._evaluate_node(expression_node.parsed_expression)
        else:
            # Parse and cache if not already parsed
            parsed = self.ast_parser.parse_expression(expression_node.expression)
            expression_node.parsed_expression = parsed
            if parsed:
                return self.evaluator._evaluate_node(parsed)
            else:
                return self.evaluate_expression(expression_node.expression)
    
    def execute_logic(self, node: LogicNode) -> str:
        """Execute a logic block using AST structure"""
        try:
            if isinstance(node, IfNode):
                return self._execute_if(node)
            elif isinstance(node, ForNode):
                return self._execute_for(node)
            elif isinstance(node, WhileNode):
                return self._execute_while(node)
            elif isinstance(node, TryNode):
                return self._execute_try(node)
            else:
                return html.escape(f"[Unknown Logic Type: {node.logic_type}]")
        except Exception as e:
            return html.escape(f"[Logic Error: {e}]")
    
    def _execute_if(self, node: IfNode) -> str:
        """Execute if/elif/else logic block using AST"""
        # Evaluate condition
        if node.parsed_condition:
            condition_result = self.evaluator._evaluate_node(node.parsed_condition)
        else:
            condition_result = self.evaluate_expression(node.condition)
        
        # FIX: Render both branches for client-side conditional updates
        then_result = self._render_node_list(node.then_body)
        else_result = ""
        
        if condition_result:
            result = then_result
        else:
            # Check elif conditions
            for i, (elif_cond, elif_body) in enumerate(zip(node.elif_conditions, node.elif_bodies)):
                # Check parsed condition first
                if i < len(node.elif_parsed_conditions) and node.elif_parsed_conditions[i]:
                    elif_result = self.evaluator._evaluate_node(node.elif_parsed_conditions[i])
                else:
                    elif_result = self.evaluate_expression(elif_cond)
                
                if elif_result:
                    result = self._render_node_list(elif_body)
                    return result
            
            # Execute else if present
            if node.else_body:
                else_result = self._render_node_list(node.else_body)
                result = else_result
            else:
                result = ""
        
        # FIX: Wrap conditional content in a span with data attributes for client-side updates
        escaped_condition = html.escape(node.condition)
        escaped_then = html.escape(then_result)
        escaped_else = html.escape(else_result)
        
        return f'<span data-if-condition="{escaped_condition}" data-if-true="{escaped_then}" data-if-false="{escaped_else}">{result}</span>'
    
    def _execute_for(self, node: ForNode) -> str:
        """Execute for loop logic block using AST with proper variable scoping"""
        # Evaluate iterable
        if node.parsed_iterable:
            iterable = self.evaluator._evaluate_node(node.parsed_iterable)
        else:
            iterable = self.evaluate_expression(node.iterable)
        
        result_parts = []
        for item in iterable:
            # Create a new local context, keeping outer variables intact
            local_context = dict(self.context)  # copy outer context
            local_context[node.variable] = item

            # Push context onto stack for proper scoping
            self.push_context(local_context)
            
            try:
                # Render with the new context
                result_parts.append(self._render_node_list(node.body))
            finally:
                # Always pop context to maintain stack integrity
                self.pop_context()
        
        return "".join(result_parts)
    
    def _execute_while(self, node: WhileNode) -> str:
        """Execute while loop logic block using AST"""
        result_parts = []
        local_context = {**self.context}
        local_runtime = PSXRuntime(local_context)
        
        while True:
            # Evaluate condition
            if node.parsed_condition:
                condition_result = local_runtime.evaluator._evaluate_node(node.parsed_condition)
            else:
                condition_result = local_runtime.evaluate_expression(node.condition)
            
            if not condition_result:
                break
            
            result_parts.append(local_runtime._render_node_list(node.body))
        
        return "".join(result_parts)
    
    def _execute_try(self, node: TryNode) -> str:
        """Execute try/except/finally logic block"""
        try:
            # Execute try body
            result = self._render_node_list(node.try_body)
            return result
        except Exception as e:
            # Execute except if present
            if node.except_body:
                local_context = {**self.context}
                if node.except_var:
                    local_context[node.except_var] = e
                local_runtime = PSXRuntime(local_context)
                return local_runtime._render_node_list(node.except_body)
            else:
                return html.escape(f"[Exception: {e}]")
        finally:
            # Execute finally if present
            if node.finally_body:
                local_runtime = PSXRuntime(self.context)
                return local_runtime._render_node_list(node.finally_body)
    
    def _render_node_list(self, nodes: List[PSXNodeUnion]) -> str:
        """Render a list of AST nodes to HTML"""
        result_parts = []
        for node in nodes:
            result_parts.append(self._render_node(node))
        return "".join(result_parts)
    
    def _render_node(self, node: PSXNodeUnion) -> str:
        """Render a single AST node to HTML"""
        if isinstance(node, ExpressionNode):
            result = self.evaluate_ast_expression(node)
            # Check if result is a PSXElement
            if hasattr(result, 'to_html'):
                return result.to_html()
            else:
                # Check if this is a simple variable reference that should be bound
                expr = node.expression.strip()
                # Check if this is a code prop that should be rendered raw
                # Look for _raw_code_marker in context or check if the value itself is marked
                if expr in self.context:
                    value = self.context[expr]
                    # Check if this value is marked as raw (has _raw_code_marker attribute)
                    if hasattr(value, '_raw_code_marker') or (isinstance(value, str) and value.startswith('_RAW_CODE:')):
                        # Extract the actual code if it's marked
                        if isinstance(value, str) and value.startswith('_RAW_CODE:'):
                            actual_code = value[len('_RAW_CODE:'):]
                        else:
                            actual_code = str(value)
                        return actual_code
                    # Simple heuristic: if expression is a single variable name in context
                    # wrap it in a span with data-bind attribute for reactive updates
                    elif not any(c in expr for c in '+-*/%()[]{}'):
                        # This looks like a state variable, add binding
                        result_str = str(result)
                        # Use the actual variable name from the expression for binding
                        # CRITICAL FIX: Make sure we're using the actual value, not the variable name
                        return f'<span data-bind="textContent:{expr}">{html.escape(result_str)}</span>'
                    else:
                        return html.escape(str(result))
                else:
                    # Compound expression (ternary, arithmetic, call, ...).
                    # If it references any reactive variable (state key or
                    # derived var), register it as a synthetic derived
                    # expression so the client re-evaluates it on every
                    # state change — e.g. {{"Copied!" if copied else "Copy"}}.
                    dynamic_vars = self.context.get('_psx_dynamic_vars') or []
                    derived_exprs = self.context.get('_psx_derived_expressions')
                    if derived_exprs is not None and dynamic_vars:
                        import re as _re
                        referenced = any(
                            _re.search(r'\b' + _re.escape(v) + r'\b', expr)
                            for v in dynamic_vars
                        )
                        if referenced:
                            counter = self.context.get('_psx_inline_expr_counter', 0)
                            self.context['_psx_inline_expr_counter'] = counter + 1
                            synth = f'_inline_expr_{counter}'
                            derived_exprs[synth] = expr
                            return f'<span data-bind="textContent:{synth}">{html.escape(str(result))}</span>'
                    return html.escape(str(result))
        elif isinstance(node, LogicNode):
            return self.execute_logic(node)
        elif isinstance(node, ElementNode):
            return self._render_element_node(node)
        elif isinstance(node, TextNode):
            # Use proper HTML detection with regex
            import re
            
            HTML_TAG_RE = re.compile(r'</?[a-zA-Z][^>]*>')
            content = node.content

            # Process control flow blocks ({if}, {for}, {else}, etc.) in TextNode content
            # This handles cases where PSXElement.to_ast() wraps string children containing
            # control flow as TextNodes without going through parse_psx() entry point
            _CONTROL_FLOW_RE = re.compile(r'\{(if |for |else|elif |while |try |except )')
            if _CONTROL_FLOW_RE.search(content):
                content = process_python_logic(content, self.context)

            # Check if content looks like HTML (has actual HTML tags)
            if HTML_TAG_RE.search(content):
                return content
            # Check if content starts with > but has more content (processed control flow output)
            elif content.startswith('>') and len(content) > 1:
                # Remove the leading > and return the rest as-is
                return content[1:]
            else:
                return html.escape(content)
        elif isinstance(node, ComponentNode):
            return self._render_component_node(node)
        elif isinstance(node, FragmentNode):
            return self._render_node_list(node.children)
        else:
            return str(node)
    
    def _render_element_node(self, node: 'ElementNode') -> str:
        """Render an ElementNode to HTML with proper JSX->HTML conversion"""
        # Convert JSX attributes to HTML attributes
        attrs = []
        for key, value in node.attributes.items():
            # Handle special bind attributes set by the parser
            if key == '_bind_target':
                # This is a special attribute set by the parser for bind directive
                # Convert to data-bind attribute for runtime handling
                bind_target = value
                bind_type = node.attributes.get('_bind_type', 'value')
                # Override bind_type for checkboxes regardless of attribute declaration order
                if node.tag == 'input' and node.attributes.get('type') == 'checkbox':
                    bind_type = 'checked'
                attrs.append(f'data-bind="{bind_type}:{bind_target}"')
                # Also set the initial value from the context
                if bind_target in self.context:
                    initial_value = self.context[bind_target]
                    if bind_type == 'value':
                        attrs.append(f'value="{html.escape(str(initial_value))}"')
                    elif bind_type == 'checked':
                        if initial_value:
                            attrs.append('checked')
                continue
            elif key == '_psx_motion':
                # Motion/AnimatePresence config — emit raw JSON attribute.
                attrs.append(f'data-psx-motion="{html.escape(str(value), quote=True)}"')
                continue
            elif key == '_psx_ref':
                # ref={name} / ref="name" → data-psx-ref for the client
                # runtime's per-component ref registry (useRef/getRef).
                attrs.append(f'data-psx-ref="{html.escape(str(value), quote=True)}"')
                continue
            elif key == '_bind_type' or key == '_raw_code':
                # Skip these attributes, they're already handled above
                continue
            
            # JSX -> HTML attribute mapping
            if key == 'className':
                html_key = 'class'
            elif key == 'htmlFor':
                html_key = 'for'
            else:
                html_key = key

            # Convert style object into inline CSS text
            if html_key == 'style' and isinstance(value, dict):
                style_value = '; '.join(f'{k}: {v}' for k, v in value.items())
                value = style_value

            # Handle boolean and null-like attributes correctly
            if isinstance(value, bool):
                if value:
                    attrs.append(f'{html_key}')
                continue
            if value is None:
                continue

            # Internal runtime attributes emitted by earlier render passes
            # (e.g. control-flow branches re-parsed from HTML). They are
            # metadata, not user expressions: never run {expr} evaluation on
            # them. The parser entity-decodes attr values once, so escaping
            # here is the single correct encode.
            if (html_key == 'data-bind' or html_key.startswith(('data-psx-', 'data-bind-',
                                     'data-if-', 'data-handler-', 'data-component-id',
                                     'data-state-'))):
                attrs.append(f'{html_key}="{html.escape(str(value), quote=True)}"')
                continue

            # Handle different value types
            binding_expr = None
            if isinstance(value, str):
                # Evaluate {expr} attribute values (preserved by process_python_logic fix)
                if value.startswith('{') and value.endswith('}'):
                    inner = value[1:-1].strip()
                    binding_expr = inner
                    try:
                        # Decode HTML entities — JSX attribute values may contain
                        # &quot; etc. that break Python expression parsing.
                        import html as _html
                        eval_inner = _html.unescape(inner)
                        evaluated = self.evaluate_expression(eval_inner)
                        value = str(evaluated) if evaluated is not None else ''
                    except Exception:
                        value = inner
                else:
                    # Python f-strings flatten derived values before PSX ever
                    # sees them.  Reconstruct a small template for reactive
                    # attributes (class/style/aria/data) by replacing values
                    # that came from known state or derived variables.
                    dynamic_vars = self.context.get('_psx_dynamic_vars') or []
                    should_bind = (
                        html_key in ('class', 'style')
                        or html_key.startswith('aria-')
                        or (html_key.startswith('data-') and not html_key.startswith(
                            ('data-if-', 'data-bind', 'data-handler-', 'data-component-id')
                        ))
                    )
                    if should_bind and dynamic_vars:
                        template = value
                        changed = False
                        for var_name in dynamic_vars:
                            if str(var_name).startswith('_'):
                                continue
                            var_value = self.context.get(var_name)
                            if isinstance(var_value, str) and var_value and var_value in template:
                                template = template.replace(var_value, '{' + str(var_name) + '}')
                                changed = True
                        if changed:
                            binding_expr = template
                if (binding_expr and html_key not in ('value', 'code')
                        and not html_key.startswith(('data-if-', 'data-bind', 'data-handler-', 'data-component-id'))):
                    bind_suffix = html_key if html_key in ('class', 'style') else f'attr-{html_key}'
                    attrs.append(f'data-bind-{bind_suffix}="{html.escape(binding_expr, quote=True)}"')
                # Special handling for 'code' attribute - render as raw text without escaping
                if html_key == 'code' and node.attributes.get('_raw_code'):
                    attrs.append(f'{html_key}="{value}"')
                # Don't escape data-if-* attributes — they're already escaped by process_python_logic
                elif html_key.startswith('data-if-'):
                    attrs.append(f'{html_key}="{value}"')
                # Don't escape already HTML content
                elif '<' in value and '>' in value:
                    attrs.append(f'{html_key}="{value}"')
                else:
                    attrs.append(f'{html_key}="{html.escape(value)}"')
            else:
                attrs.append(f'{html_key}="{html.escape(str(value))}"')
        
        # Handle events (onClick, onChange, etc.) with interactive component integration
        for key, value in node.events.items():
            # Keep event handlers as they are or wrap them if needed
            str_value = str(value)
            if str_value.startswith('{') and str_value.endswith('}'):
                str_value = str_value[1:-1]
            
            event_type = key[2:].lower() if key.startswith('on') else key.lower()
            
            # Check if this is a named handler in _interactive_handlers
            interactive_handlers = self.context.get('_interactive_handlers', {})
            if isinstance(interactive_handlers, dict) and str_value in interactive_handlers:
                attrs.append(f'data-handler-{event_type}="{str_value}"')
                attrs.append(f'{key}="return false;"')
            elif str_value.strip().startswith('lambda'):
                # Lambda handler — generate stable handler name and compile to JS
                import hashlib
                import re as _re
                normalized = _re.sub(r'\s+', ' ', str_value.strip())
                handler_name = 'lambda_' + hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:12]
                # Store lambda source for JS compilation
                if '_lambda_handlers' not in self.context:
                    self.context['_lambda_handlers'] = {}
                self.context['_lambda_handlers'][handler_name] = normalized
                attrs.append(f'data-handler-{event_type}="{handler_name}"')
                attrs.append(f'{key}="return false;"')
            else:
                # Regular event handler (named function reference, etc.)
                attrs.append(f'{key}="{self._escape_html(str_value)}"')
            
        attr_str = " " + " ".join(attrs) if attrs else ""
        
        if node.self_closing:
            # Ensure tag name is not empty
            tag = node.tag if node.tag else 'div'
            # Only void elements may use the self-closing syntax in HTML —
            # `<div ... />` is parsed as an OPEN tag and swallows following
            # siblings, breaking page nesting.
            if tag.lower() in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img',
                               'input', 'link', 'meta', 'param', 'source',
                               'track', 'wbr', 'circle', 'ellipse', 'line',
                               'path', 'polygon', 'polyline', 'rect'):
                return f'<{tag}{attr_str} />'
            return f'<{tag}{attr_str}></{tag}>'
            
        html_content = f'<{node.tag}{attr_str}>'
        html_content += self._render_node_list(node.children)
        html_content += f'</{node.tag}>'
        
        return html_content
    
    def _render_component_node(self, node: 'ComponentNode') -> str:
        """Render a ComponentNode to HTML with proper evaluation"""
        # Try to find the component in the context
        component_fn = self.context.get(node.name)
        
        # If not found in context, try the global component registry
        if not callable(component_fn):
            try:
                from ..components.component import component_registry
                component_fn = component_registry.get(node.name)
            except ImportError:
                pass
        
        if callable(component_fn):
            try:
                # Prepare props from node props (ComponentNode uses 'props' not 'attributes')
                props = dict(getattr(node, 'props', {}))
                
                # Add events to props
                for key, value in node.events.items():
                    props[key] = value
                
                # Add spread props to props
                for spread_prop in node.spread_props:
                    if spread_prop in self.context:
                        spread_data = self.context[spread_prop]
                        if isinstance(spread_data, dict):
                            props.update(spread_data)
                
                # Add children as a special prop if needed
                if node.children:
                    # Import PSXElement from the correct location
                    from .parser import PSXElement
                    
                    children_element = PSXElement(tag='fragment', props={}, children=node.children)
                    children_element._psx_context = self.context
                    props['children'] = children_element
                
                # Preserve _RAW_CODE prefix in props for raw rendering
                # This ensures code attributes are rendered as-is
                for key, value in props.items():
                    if isinstance(value, str) and value.startswith('_RAW_CODE:'):
                        # Keep the prefix so it can be detected during rendering
                        pass
                
                # Evaluate {expr} prop values so components receive real
                # Python objects (dicts for Motion configs, numbers, lists)
                # instead of literal "{...}" strings. Failures keep the
                # original string for backwards compatibility.
                for _pk, _pv in list(props.items()):
                    if (isinstance(_pv, str) and len(_pv) > 1
                            and _pv.startswith('{') and _pv.endswith('}')):
                        try:
                            props[_pk] = self.evaluate_expression(_pv[1:-1].strip())
                        except Exception:
                            pass

                # Call the component function
                result = component_fn(**props)
                
                # Handle the result
                if hasattr(result, 'to_html'):
                    # Component helpers (Motion, Card, ...) build fresh
                    # PSXElements whose _psx_context only holds the component
                    # module's globals — page locals like ``showPassword``
                    # are missing and child expressions fail with
                    # "Unsafe name access".  Merge the parent render context
                    # on top so page state wins while component helpers stay.
                    _child_ctx = dict(getattr(result, '_psx_context', None) or {})
                    _child_ctx.update(self.context)
                    result._psx_context = _child_ctx
                    return result.to_html()
                elif hasattr(result, '_ast_node'):
                    # It's a PSXElement, render it
                    temp_runtime = PSXRuntime(self.context)
                    return temp_runtime._render_node(result._ast_node)
                else:
                    return str(result)
                    
            except Exception as e:
                import traceback, sys as _s
                traceback.print_exc(file=_s.stderr)
                # Fallback to error div
                return f'<div class="component-error">Error rendering {node.name}: {html.escape(str(e))}</div>'
        else:
            # Component not found, render as placeholder div
            return f'<div class="component-{node.name}" data-missing="true">{self._render_node_list(node.children)}</div>'
    
    def update_context(self, new_context: Dict[str, Any]):
        """Update runtime context and clear cache"""
        self.context.update(new_context)
        self.evaluator = SafeExpressionEngine(self.context)
        self._expression_cache.clear()
    
    def _is_cacheable(self, expression: str) -> bool:
        """Check if expression is safe to cache"""
        # Don't cache expressions that might change
        dangerous_keywords = ['random', 'time', 'datetime', 'now']
        return not any(keyword in expression.lower() for keyword in dangerous_keywords)
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters in text"""
        return html.escape(text)


def _render_if_branch(branch_text: str, context: Dict[str, Any]) -> str:
    """Render a conditional branch to HTML when it contains component tags.

    ``data-if-true``/``data-if-false`` store PSX source that the client
    runtime swaps via ``innerHTML`` — but the JS side can only substitute
    ``{expr}`` placeholders, it cannot compile components like ``<Motion>``.
    Branches with capitalized (component) tags are therefore rendered to
    HTML server-side here; plain-HTML branches keep PSX source so client-side
    expression evaluation still works.
    """
    if not branch_text or not re.search(r'<[A-Z]', branch_text):
        return branch_text
    try:
        from .parser import psx
        wrapped = psx('<div>' + branch_text + '</div>', dict(context) if context else None)
        html_out = wrapped.to_html()
        if html_out.startswith('<div>') and html_out.endswith('</div>'):
            return html_out[5:-6]
        return html_out
    except Exception:
        return branch_text


def _bind_branch_input_attrs(html_str: str, context: Dict[str, Any]) -> str:
    """Convert ``value={expr}`` / ``checked={expr}`` attr exprs inside a
    conditional branch's innerHTML into ``data-bind`` two-way bindings.

    Branch innerHTML is produced by string-level ``process_python_logic`` and
    never reaches the PSX parser, so the parser's ``bind:`` directive handling
    (which emits ``data-bind="value:expr"``) is bypassed.  Without this, inputs
    inside ``{{if}}`` blocks render with a literal ``value={input_value}``.
    """
    if not html_str or ('value={' not in html_str and 'checked={' not in html_str):
        return html_str
    import re as _re

    def _repl(match):
        attr = match.group(1)
        expr = match.group(2).strip()
        if not _re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.\[\]\'"]*', expr):
            return match.group(0)
        bind_type = 'checked' if attr == 'checked' else 'value'
        try:
            initial = SafeExpressionEngine(context).evaluate(expr)
        except Exception:
            initial = ''
        if bind_type == 'value':
            return f'data-bind="value:{expr}" value="{html.escape(str(initial))}"'
        checked_attr = 'checked' if initial else ''
        return f'data-bind="checked:{expr}" {checked_attr}'.rstrip()

    return _re.sub(r'\b(value|checked)=\{([^{}]+)\}', _repl, html_str)


def process_python_logic(psx_str: str, context: Dict[str, Any],
                         substitute_expressions: bool = True) -> str:
    """
    Process Python logic in PSX strings
    Handles all Python expressions, PSX utilities, and control flow

    When ``substitute_expressions`` is False, control-flow blocks are still
    processed but simple ``{expr}`` text substitutions are left intact so the
    AST parser can turn them into reactive ExpressionNodes (data-bind spans).
    """
    import re
    import ast
    
    # Skip processing for raw code markers
    if psx_str.startswith('_RAW_CODE:'):
        return psx_str
    
    def is_safe_expression(expr: str) -> bool:
        """Check if expression is valid Python-like (not JSX/text)"""
        
        # Reject obvious HTML / JSX
        if '<' in expr or '>' in expr:
            return False
        
        # Reject plain text (contains spaces but no operators)
        # BUT allow valid variable names and simple expressions
        if ' ' in expr and not any(op in expr for op in ['+', '-', '*', '/', '==', '(', ')', '[', ']', '.', 'and', 'or', 'not', 'in', 'is']):
            return False
        
        # Reject malformed expressions
        if expr.count('(') != expr.count(')'):
            return False
        
        # Reject expressions that look like concatenated text
        if ' ' in expr and expr.replace(' ', '').isalpha():
            return False
        
        return True
    
    # Add PSX utilities to context
    enhanced_context = context.copy()
    
    # Add common Python builtins that are safe
    safe_builtins = {
        'len': len, 'str': str, 'int': int, 'float': float, 'bool': bool,
        'list': list, 'dict': dict, 'tuple': tuple, 'set': set,
        'range': range, 'enumerate': enumerate, 'zip': zip,
        'min': min, 'max': max, 'sum': sum, 'abs': abs,
        'round': round, 'sorted': sorted, 'reversed': reversed,
        'True': True, 'False': False, 'None': None,
    }
    enhanced_context.update(safe_builtins)
    
    # Add PSX utilities if not already present
    if 'clsx' not in enhanced_context:
        try:
            from ..components.component import clsx
            enhanced_context['clsx'] = clsx
        except:
            enhanced_context['clsx'] = lambda *args: ' '.join(str(arg) for arg in args if arg)
    
    def process_expression(expr_str: str) -> str:
        """Process a single Python expression"""
        try:
            # Create a safe evaluator with enhanced context
            engine = SafeExpressionEngine(enhanced_context)
            result = engine.evaluate(expr_str)
            
            # Handle different result types
            if isinstance(result, str):
                return result
            elif hasattr(result, '__iter__') and not isinstance(result, (str, bytes)):
                # Handle iterables (lists, etc.)
                if hasattr(result, 'map'):  # Check if it's a map object
                    return ''.join(str(item) for item in result)
                else:
                    return ''.join(str(item) for item in result)
            else:
                return str(result)
        except Exception as e:
            return f'{{Error: {expr_str} - {str(e)}}}'
    
    def process_control_flow(match):
        """Process control flow statements"""
        content = match.group(1).strip()
        
        # Handle for loops: {for item in items}...{/for}
        if content.startswith('for ') and ' in ' in content:
            try:
                # Parse for loop
                parts = content[3:].strip().split(' in ', 1)
                var_decl = parts[0].strip()
                iterable_expr = parts[1].strip().rstrip(':')
                
                # Find the loop body (content until {/for})
                full_match = match.group(0)
                start_pos = psx_str.find(full_match)
                end_pos = start_pos + len(full_match)
                
                # Find matching {/for}
                brace_count = 0
                for_pos = end_pos
                while for_pos < len(psx_str):
                    if psx_str[for_pos] == '{':
                        brace_count += 1
                    elif psx_str[for_pos] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            break
                    for_pos += 1
                
                # Extract loop body
                loop_body = psx_str[end_pos:for_pos]
                if loop_body.startswith('{/for}'):
                    loop_body = ''
                else:
                    # Remove {/for} at the end
                    loop_body = loop_body.replace('{/for}', '').strip()
                
                # Execute for loop
                engine = SafeExpressionEngine(enhanced_context)
                iterable = engine.evaluate(iterable_expr)
                
                result_parts = []
                for item in iterable:
                    # Set loop variable in context
                    if ' in ' in var_decl:
                        # Handle tuple unpacking: for key, value in items
                        var_names = [v.strip() for v in var_decl.split(' in ')[0].split(',')]
                        if isinstance(item, (list, tuple)) and len(item) == len(var_names):
                            for i, var_name in enumerate(var_names):
                                enhanced_context[var_name] = item[i]
                        else:
                            enhanced_context[var_names[0]] = item
                    else:
                        enhanced_context[var_decl] = item
                    
                    # Mark loop scope so bare attr={expr} values are substituted
                    body_ctx = dict(enhanced_context)
                    body_ctx['_psx_in_loop'] = True
                    # Process loop body
                    processed_body = process_python_logic(loop_body, body_ctx)
                    result_parts.append(processed_body)
                
                return ''.join(result_parts)
                
            except Exception as e:
                return f'{{For loop error: {str(e)}}}'
        
        # Handle if statements: {if condition}...{elif condition}...{else}...{/if}
        elif content.startswith('if '):
            try:
                condition = content[3:].strip()
                engine = SafeExpressionEngine(enhanced_context)
                
                # Find matching {/if}
                full_match = match.group(0)
                start_pos = psx_str.find(full_match)
                end_pos = start_pos + len(full_match)
                
                # Find matching {/if}
                brace_count = 0
                if_pos = end_pos
                while if_pos < len(psx_str):
                    if psx_str[if_pos] == '{':
                        brace_count += 1
                    elif psx_str[if_pos] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            break
                    if_pos += 1
                
                # Extract if body (until next control flow or {/if})
                if_body = psx_str[end_pos:if_pos]
                if_body = re.sub(r'\{/(if|elif|else)\}', '', if_body).strip()
                
                # Check for else clause - handle both {else: and else: patterns
                else_body = ''
                if '{else:' in if_body:
                    if_part, else_part = if_body.split('{else:', 1)
                    if_body = if_part.strip()
                    else_body = else_part.strip()
                elif '{else}' in if_body:
                    if_part, else_part = if_body.split('{else}', 1)
                    if_body = if_part.strip()
                    else_body = else_part.strip()
                elif '\nelse:' in if_body or if_body.strip().startswith('else:'):
                    # Handle else: on its own line (PSX syntax without braces)
                    parts = if_body.split('\nelse:', 1)
                    if len(parts) == 2:
                        if_body = parts[0].strip()
                        else_body = parts[1].strip()
                    elif if_body.strip().startswith('else:'):
                        # else: is at the start (shouldn't happen but handle it)
                        else_body = if_body.strip()[5:].strip()
                        if_body = ''
                
                # Evaluate condition
                if engine.evaluate(condition):
                    result = process_python_logic(if_body, enhanced_context)
                else:
                    result = process_python_logic(else_body, enhanced_context) if else_body else ''
                
                # FIX: Wrap conditional content in a span with data attributes for client-side updates
                # Pass PSX source (if_body/else_body) to _render_if_branch so client-side
                # can evaluate {expr} placeholders when state changes. Only render to HTML
                # if branch contains component tags (capitalized).
                escaped_condition = html.escape(condition)
                escaped_if_true = html.escape(_render_if_branch(if_body, enhanced_context))
                escaped_if_false = html.escape(_render_if_branch(else_body, enhanced_context) if else_body else '')
                
                return f'<span data-if-condition="{escaped_condition}" data-if-true="{escaped_if_true}" data-if-false="{escaped_if_false}">{result}</span>'
                    
            except Exception as e:
                return f'{{If error: {str(e)}}}'
        
        # Handle elif and else (processed in if context)
        elif content.startswith('elif ') or content.startswith('else'):
            return ''  # These are handled by the if statement
        
        # Handle while loops: {while condition}...{/while}
        elif content.startswith('while '):
            try:
                condition = content[5:].strip()
                engine = SafeExpressionEngine(enhanced_context)
                
                # Find matching {/while}
                full_match = match.group(0)
                start_pos = psx_str.find(full_match)
                end_pos = start_pos + len(full_match)
                
                # Find matching {/while}
                brace_count = 0
                while_pos = end_pos
                while while_pos < len(psx_str):
                    if psx_str[while_pos] == '{':
                        brace_count += 1
                    elif psx_str[while_pos] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            break
                    while_pos += 1
                
                # Extract loop body
                loop_body = psx_str[end_pos:while_pos]
                loop_body = loop_body.replace('{/while}', '').strip()
                
                # Execute while loop (with safety limit)
                result_parts = []
                iterations = 0
                max_iterations = 1000  # Safety limit
                
                while engine.evaluate(condition) and iterations < max_iterations:
                    processed_body = process_python_logic(loop_body, enhanced_context)
                    result_parts.append(processed_body)
                    iterations += 1
                
                return ''.join(result_parts)
                
            except Exception as e:
                return f'{{While loop error: {str(e)}}}'
        
        # Handle try/except: {try}...{except}...{/try}
        elif content.startswith('try'):
            try:
                # Find matching {/try}
                full_match = match.group(0)
                start_pos = psx_str.find(full_match)
                end_pos = start_pos + len(full_match)
                
                # Find matching {/try}
                brace_count = 0
                try_pos = end_pos
                while try_pos < len(psx_str):
                    if psx_str[try_pos] == '{':
                        brace_count += 1
                    elif psx_str[try_pos] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            break
                    try_pos += 1
                
                # Extract try body
                try_body = psx_str[end_pos:try_pos]
                
                try:
                    return process_python_logic(try_body, enhanced_context)
                except Exception as e:
                    # Look for except block
                    except_match = re.search(r'\{except([^}]*)\}', psx_str[try_pos:])
                    if except_match:
                        except_body = psx_str[try_pos + len(except_match.group(0)):].split('{/try}')[0]
                        return process_python_logic(except_body, enhanced_context)
                    else:
                        return f'{{Error: {str(e)}}}'
                        
            except Exception as e:
                return f'{{Try block error: {str(e)}}}'
        
        # Handle function definitions (simplified)
        elif content.startswith('def '):
            return f'{{Function definitions not supported in PSX: {content}}}'
        
        # Handle class definitions (simplified)
        elif content.startswith('class '):
            return f'{{Class definitions not supported in PSX: {content}}}'
        
        # Handle import statements (simplified)
        elif content.startswith('import ') or content.startswith('from '):
            return f'{{Import statements not supported in PSX: {content}}}'
        
        return match.group(0)
    
    def process_control_flow_match(control_flow_block, enhanced_context):
        """Process a single control flow block"""
        # Remove outer braces
        content = control_flow_block[1:-1].strip()
        
        # Handle if statements: {if condition}...{else}...{/if}
        if content.startswith('if '):
            try:
                # Extract condition and body
                parts = content.split(':', 1)
                if len(parts) < 2:
                    return control_flow_block
                
                condition = parts[0][3:].strip()  # Remove 'if '
                body_content = parts[1]
                
                # Split into if and else parts
                if '{else:' in body_content:
                    if_part, else_part = body_content.split('{else:', 1)
                    if_part = if_part.rstrip('{/if').strip()
                    else_part = else_part.rstrip('{/if').strip()
                    
                    # Evaluate condition
                    engine = SafeExpressionEngine(enhanced_context)
                    if engine.evaluate(condition):
                        result = process_python_logic(if_part, enhanced_context)
                    else:
                        result = process_python_logic(else_part, enhanced_context)
                    
                    # FIX: Wrap conditional content in a span with data attributes for client-side updates
                    # Pass PSX source (if_part/else_part) to _render_if_branch so client-side
                    # can evaluate {expr} placeholders when state changes.
                    escaped_condition = html.escape(condition)
                    escaped_if_true = html.escape(_render_if_branch(if_part, enhanced_context))
                    escaped_if_false = html.escape(_render_if_branch(else_part, enhanced_context))
                    
                    return f'<span data-if-condition="{escaped_condition}" data-if-true="{escaped_if_true}" data-if-false="{escaped_if_false}">{result}</span>'
                else:
                    # Only if part
                    if_part = body_content.rstrip('{/if').strip()
                    engine = SafeExpressionEngine(enhanced_context)
                    if engine.evaluate(condition):
                        result = process_python_logic(if_part, enhanced_context)
                    else:
                        result = ''
                    
                    # FIX: Wrap conditional content in a span with data attributes for client-side updates
                    # Pass PSX source (if_part) to _render_if_branch so client-side
                    # can evaluate {expr} placeholders when state changes.
                    escaped_condition = html.escape(condition)
                    escaped_if_true = html.escape(_render_if_branch(if_part, enhanced_context))
                    
                    return f'<span data-if-condition="{escaped_condition}" data-if-true="{escaped_if_true}" data-if-false="">{result}</span>'
                        
            except Exception as e:
                return f'{{If error: {str(e)}}}'
        
        # Handle for loops: {for item in items}...{/for}
        elif content.startswith('for '):
            try:
                # Parse for loop: {for var in iterable:body{/for}
                if ':' not in content:
                    return control_flow_block
                
                # Split at the first colon to separate loop declaration from body
                parts = content.split(':', 1)
                loop_decl = parts[0][3:].strip()  # Remove 'for '
                loop_body = parts[1].rstrip('{/for}').strip()
                
                # Parse loop declaration: "var in iterable"
                if ' in ' not in loop_decl:
                    return control_flow_block
                
                var_parts = loop_decl.split(' in ', 1)
                var_name = var_parts[0].strip()
                iterable_expr = var_parts[1].strip().rstrip(':')
                
                # Execute for loop
                engine = SafeExpressionEngine(enhanced_context)
                iterable = engine.evaluate(iterable_expr)
                
                result_parts = []
                for item in iterable:
                    # Set loop variable in context
                    loop_context = enhanced_context.copy()
                    loop_context[var_name] = item
                    # Mark loop scope: bare attr={expr} values referencing the
                    # loop variable can never be reactive (the var only exists
                    # during string expansion), so they must be substituted now.
                    loop_context['_psx_in_loop'] = True
                    
                    # Process loop body (which may contain JSX)
                    processed_body = process_python_logic(loop_body, loop_context)
                    result_parts.append(processed_body)
                
                return ''.join(result_parts)
                
            except Exception as e:
                return f'{{For loop error: {str(e)}}}'
        
        return control_flow_block
    
    # Process control flow first (complex patterns)
    # Use a more sophisticated approach for control flow
    def process_control_flow_structures(text, enhanced_context):
        """Process control flow structures with proper brace matching"""
        result = []
        i = 0
        n = len(text)
        
        while i < n:
            if text[i] == '{':
                # Check if it's a control flow statement
                remaining = text[i+1:]
                if remaining.startswith('if ') or remaining.startswith('for ') or remaining.startswith('while '):
                    # Find the matching closing pattern like {/if}, {/for}, {/while}
                    if remaining.startswith('if '):
                        closing_pattern = '{/if}'
                    elif remaining.startswith('for '):
                        closing_pattern = '{/for}'
                    elif remaining.startswith('while '):
                        closing_pattern = '{/while}'
                    else:
                        closing_pattern = None
                    
                    if closing_pattern:
                        closing_pos = text.find(closing_pattern, i)
                        if closing_pos != -1:
                            # Include the closing pattern
                            control_flow_block = text[i:closing_pos + len(closing_pattern)]
                            # Process the control flow block
                            processed_block = process_control_flow_match(control_flow_block, enhanced_context)
                            result.append(processed_block)
                            i = closing_pos + len(closing_pattern)
                        else:
                            # No matching closing pattern, treat as text
                            result.append(text[i])
                            i += 1
                    else:
                        result.append(text[i])
                        i += 1
                else:
                    # Not a control flow statement, check if it's a simple expression
                    # Find the closing brace
                    closing_brace = text.find('}', i)
                    if closing_brace != -1:
                        # It's a simple expression, keep it as-is for now
                        # Our replace_all_expressions will handle it later
                        result.append(text[i:closing_brace + 1])
                        i = closing_brace + 1
                    else:
                        # No closing brace, treat as text
                        result.append(text[i])
                        i += 1
            else:
                result.append(text[i])
                i += 1
        
        # Clean up any leftover standalone braces
        result_text = ''.join(result)
        # Remove any remaining standalone } characters that aren't part of expressions
        # Only remove } that are not preceded by { (to avoid breaking expressions)
        result_text = result_text.replace('} ', ' ').replace('}\n', '\n').replace('}\r', '\r')
        
        return result_text
    
    # Use our unified expression processor that handles both control flow and simple expressions
    # Skip the separate control flow processing to avoid conflicts
    
    # Process everything in one unified pass
    result = psx_str
    
    # First pass: handle control flow structures
    # Look for complete control flow blocks and process them
    import re
        # Process if/else blocks - use simpler closing brace syntax
    def find_matching_if_block(text, start_pos):
        """Find a complete if/else block with simple closing brace"""
        start_brace = text.find('{if ', start_pos)
        if start_brace == -1:
            return None, -1
        
        # Find the end of the if condition (look for ':')
        end_condition = text.find(':', start_brace)
        if end_condition == -1:
            return None, -1
        
        # Extract the condition (between "if " and ":")
        condition = text[start_brace + 4:end_condition].strip()
        
        # Look for else block - handle both {else: and else: patterns
        else_pos = text.find('{else:', end_condition)
        else_pos_braceless = -1
        if else_pos == -1:
            # Look for else: on its own line
            else_pos_braceless = text.find('\nelse:', end_condition)
            if else_pos_braceless == -1:
                else_pos_braceless = text.find(' else:', end_condition)
        
        # Helper to count braces while skipping {{...}} expressions
        def count_braces_skip_expressions(s, start, end):
            """Count { and } but skip {{...}} expression blocks"""
            count = 0
            i = start
            while i < end:
                if s[i:i+2] == '{{':
                    # Skip {{...}} expression
                    j = i + 2
                    depth = 1
                    while j < end and depth > 0:
                        if s[j:j+2] == '{{':
                            depth += 1
                            j += 2
                        elif s[j:j+2] == '}}':
                            depth -= 1
                            j += 2
                        else:
                            j += 1
                    i = j
                    continue
                elif s[i] == '{':
                    count += 1
                elif s[i] == '}':
                    count -= 1
                i += 1
            return count
        
        # Find the matching closing brace
        if else_pos != -1 or else_pos_braceless != -1:
            # Has else block
            if else_pos != -1:
                if_body = text[end_condition + 1:else_pos]
                else_start = else_pos + 6  # Skip '{else:'
            else:
                # Braceless else: - find the actual 'else:' position
                if else_pos_braceless != -1:
                    # else_pos_braceless points to \n or space before 'else:'
                    # Find the actual 'else:' start
                    else_colon_pos = text.find('else:', else_pos_braceless)
                    if else_colon_pos != -1:
                        else_pos = else_colon_pos  # Point to 'e' in 'else:'
                    else:
                        else_pos = else_pos_braceless
                else:
                    else_pos = else_pos_braceless
                if_body = text[end_condition + 1:else_pos]
                else_start = else_pos + 5  # Skip 'else:' (5 chars: e,l,s,e,:)
            
            # Find matching closing brace for the entire block
            brace_count = 1
            pos = else_start
            while pos < len(text) and brace_count > 0:
                if text[pos:pos+2] == '{{':
                    # Skip {{...}} expression
                    j = pos + 2
                    depth = 1
                    while j < len(text) and depth > 0:
                        if text[j:j+2] == '{{':
                            depth += 1
                            j += 2
                        elif text[j:j+2] == '}}':
                            depth -= 1
                            j += 2
                        else:
                            j += 1
                    pos = j
                    continue
                elif text[pos] == '{':
                    brace_count += 1
                elif text[pos] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = pos + 1
                        break
                pos += 1
            
            if brace_count == 0:
                else_body = text[else_start:end_pos - 1]
                return (condition, if_body, else_body, start_brace, end_pos)
        else:
            # No else block - find matching closing brace for if body
            brace_count = 1
            pos = end_condition + 1
            while pos < len(text) and brace_count > 0:
                if text[pos:pos+2] == '{{':
                    # Skip {{...}} expression
                    j = pos + 2
                    depth = 1
                    while j < len(text) and depth > 0:
                        if text[j:j+2] == '{{':
                            depth += 1
                            j += 2
                        elif text[j:j+2] == '}}':
                            depth -= 1
                            j += 2
                        else:
                            j += 1
                    pos = j
                    continue
                elif text[pos] == '{':
                    brace_count += 1
                elif text[pos] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = pos + 1
                        break
                pos += 1
            else:
                pos += 1
            
            if brace_count == 0:
                if_body = text[end_condition + 1:end_pos - 1]
                return (condition, if_body, None, start_brace, end_pos)
        
        return None, -1
    
    # Process for loops - use a simpler approach for basic for loops
    def find_matching_for_block(text, start_pos):
        """Find a complete for loop block with simple closing brace"""
        start_brace = text.find('{for ', start_pos)
        if start_brace == -1:
            return None, -1
        
        # Find the end of the for declaration (look for ':')
        end_decl = text.find(':', start_brace)
        if end_decl == -1:
            return None, -1
        
        # Extract the iterable expression (between "in" and ":")
        for_decl = text[start_brace:end_decl + 1]
        in_match = re.search(r'\{for\s+(\w+)\s+in\s+([^:}]+)', for_decl)
        if not in_match:
            return None, -1
        
        var_name = in_match.group(1)
        iterable_expr = in_match.group(2)
        
        # Find the matching closing brace for the entire for loop
        brace_count = 1
        pos = end_decl + 1
        while pos < len(text) and brace_count > 0:
            if text[pos] == '{':
                brace_count += 1
                pos += 1
            elif text[pos] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_pos = pos + 1
                    break
                pos += 1
            else:
                pos += 1
        
        if brace_count == 0:
            loop_body = text[end_decl + 1:end_pos - 1]
            return (var_name, iterable_expr, loop_body, start_brace, end_pos)
        else:
            return None, -1
    
    # Process all if/else blocks
    result = psx_str
    pos = 0
    while True:
        if_match = find_matching_if_block(result, pos)
        if not if_match or len(if_match) != 5:
            break
        
        condition, if_body, else_body, start_pos, end_pos = if_match
        
        try:
            engine = SafeExpressionEngine(enhanced_context)
            
            # FIX: Render both branches for client-side conditional updates.
            # The innerHTML gets substitute_expressions=True so the initial
            # SSR DOM is fully evaluated (value={input_value} → value="",
            # {for}/{if} loops rendered).  Client-side swaps re-evaluate from
            # the raw PSX source kept in data-if-true/data-if-false.
            if_result = process_python_logic(if_body, enhanced_context, substitute_expressions=True)
            else_result = process_python_logic(else_body, enhanced_context, substitute_expressions=True) if else_body else ''
            
            cond_result = engine.evaluate(condition)
            
            if cond_result:
                processed_content = if_result
            else:
                if else_body:
                    processed_content = else_result
                else:
                    processed_content = ''
            
            # Branch innerHTML never reaches the PSX parser, so single-brace
            # attr exprs like value={input_value} survive raw.  Convert input
            # value/checked bindings to data-bind so the hydration engine wires
            # two-way binding (initial value + state→input + input→state).
            processed_content = _bind_branch_input_attrs(processed_content, enhanced_context)
            
            # FIX: Wrap conditional content in a span with data attributes for client-side updates
            # Pass PSX source (if_body/else_body) to _render_if_branch so client-side
            # can evaluate {expr} placeholders when state changes.
            escaped_condition = html.escape(condition)
            escaped_if_true = html.escape(_render_if_branch(if_body, enhanced_context))
            escaped_if_false = html.escape(_render_if_branch(else_body, enhanced_context) if else_body else '')
            # FIX: Add data-component-id for dependency tracking
            component_id = enhanced_context.get('_component_id', '')
            
            wrapped_content = f'<span data-if-condition="{escaped_condition}" data-if-true="{escaped_if_true}" data-if-false="{escaped_if_false}" data-component-id="{component_id}">{processed_content}</span>'
            
            # Replace the if/else block with the wrapped content
            result = result[:start_pos] + wrapped_content + result[end_pos:]
            pos = start_pos + len(wrapped_content)
            
        except:
            # If processing fails, skip this if block
            pos = end_pos
            continue
    
    # Process all for loops.  The data-if-true/data-if-false attributes hold
    # PSX *source* for client-side swapping — they must NOT be expanded here,
    # otherwise the client receives pre-rendered bubbles with unbound loop
    # variables (msg) and cannot re-evaluate the list on state change.
    # Mask those attribute values for the duration of this pass.
    _if_attr_stash = []
    def _mask_if_attrs(m):
        _if_attr_stash.append(m.group(0))
        return f'__PSX_IFATTR_{len(_if_attr_stash) - 1}__'
    result = re.sub(r'data-if-(?:true|false)="[^"]*"', _mask_if_attrs, result)

    pos = 0
    while True:
        for_match = find_matching_for_block(result, pos)
        if not for_match or len(for_match) != 5:
            break
        
        var_name, iterable_expr, loop_body, start_pos, end_pos = for_match
        
        try:
            engine = SafeExpressionEngine(enhanced_context)
            iterable = engine.evaluate(iterable_expr)
            
            result_parts = []
            for item in iterable:
                # Create a new context for each iteration
                loop_context = enhanced_context.copy()
                loop_context[var_name] = item
                loop_context['_psx_in_loop'] = True
                
                # Process the loop body with the new context
                processed_body = process_python_logic(loop_body, loop_context)
                result_parts.append(processed_body)
            
            # Replace the for loop with the processed content
            rendered_items = ''.join(result_parts)

            # Wrap the loop in a conditional span so the client re-renders it
            # when the iterable's state changes — the same mechanism {if}
            # blocks use.  data-if-true keeps the raw PSX {for ...} source so
            # the JS runtime can re-expand it per item on state change.
            # Loops containing {if} blocks or component tags cannot be
            # re-evaluated client-side (the JS evaluator has no if/component
            # support) — keep the previous SSR-only behaviour for those.
            for_source = result[start_pos:end_pos]
            if ('{if' not in for_source and '{elif' not in for_source
                    and 'data-if-condition' not in for_source
                    and '__PSX_IFATTR_' not in for_source
                    and not re.search(r'<[A-Z]', for_source)):
                component_id = enhanced_context.get('_component_id', '')
                escaped_cond = html.escape(iterable_expr.strip())
                escaped_true = html.escape(for_source)
                wrapped = (f'<span data-if-condition="{escaped_cond}" '
                           f'data-if-true="{escaped_true}" data-if-false="" '
                           f'data-component-id="{component_id}">'
                           f'{rendered_items}</span>')
                result = result[:start_pos] + wrapped + result[end_pos:]
                pos = start_pos + len(wrapped)
            else:
                result = result[:start_pos] + rendered_items + result[end_pos:]
                pos = start_pos + len(rendered_items)

        except:
            # If processing fails, skip this for loop
            pos = end_pos
            continue

    # Restore the masked data-if-true/false attribute payloads.
    if _if_attr_stash:
        def _restore_if_attrs(m):
            idx = int(m.group(1))
            return _if_attr_stash[idx] if idx < len(_if_attr_stash) else m.group(0)
        result = re.sub(r'__PSX_IFATTR_(\d+)__', _restore_if_attrs, result)

    # When called from the AST parser we must NOT eagerly substitute {expr}
    # in text — those need to survive as ExpressionNodes so the renderer can
    # emit reactive data-bind spans. Control-flow bodies above already
    # recurse with the default (True) so their content stays pre-rendered.
    if not substitute_expressions:
        # Still strip JSX-style comments so they don't become ExpressionNodes.
        result = re.sub(r'\{/\*.*?\*/\}', '', result, flags=re.S)
        return result

    # Protect {expr} placeholders inside data-if-true/false attribute values:
    # those branches are evaluated client-side on swap, so they must keep
    # their PSX expressions instead of being baked here.
    result = re.sub(
        r'(data-if-(?:true|false)=")(.*?)"',
        lambda m: m.group(1) + m.group(2).replace('{', '\x00').replace('}', '\x01') + '"',
        result, flags=re.S)

    # Now handle simple expressions with our improved logic
    matches = list(re.finditer(r'\{([^{}]+?)\}', result))
    if not matches:
        return result.replace('\x00', '{').replace('\x01', '}')

    # Collect all replacements first
    replacements = []
    for match in matches:
        expr = match.group(1).strip()
        full_match = match.group(0)

        # Skip comments
        if expr.startswith('/*') and expr.endswith('*/'):
            replacements.append((full_match, ''))
            continue

        # Skip control flow (already processed)
        if any(expr.startswith(k) for k in [
            'for ', 'if ', 'while ', 'try', 'def ', 'class ',
            'import ', 'from ', 'elif ', 'else'
        ]):
            continue

        # Skip attribute values (preceded by '=') — these are for the PSX parser
        # e.g. class={expr}, onclick={handler}, value={state}
        # Exception: inside {for}/{while} bodies the loop variable only exists
        # during this string-level expansion, so attr exprs must substitute now.
        in_loop = bool(enhanced_context.get('_psx_in_loop'))
        match_start = match.start()
        # Unquoted attribute position: attr={expr} — the substituted value
        # must be quoted or the tag parser mangles the rest of the tag.
        is_attr = False
        if in_loop and match_start > 0:
            j = match_start - 1
            while j >= 0 and result[j].isspace():
                j -= 1
            is_attr = j >= 0 and result[j] == '='
        elif not in_loop and match_start > 0:
            char_before = result[match_start - 1]
            if char_before == '=' or (char_before.isspace() and match_start > 1 and result[match_start - 2] == '='):
                continue

        # 🚀 NEW: strict validation
        if not is_safe_expression(expr):
            continue

        try:
            engine = SafeExpressionEngine(enhanced_context)
            evaluated = engine.evaluate(expr)

            if isinstance(evaluated, str):
                replacement = evaluated
            elif hasattr(evaluated, 'to_html'):
                # PSX element / component result — skip text substitution here.
                # The AST renderer will call to_html() at the right time via _render_node.
                continue
            elif hasattr(evaluated, '__iter__') and not isinstance(evaluated, (str, bytes)):
                replacement = ''.join(str(x) for x in evaluated)
            else:
                replacement = str(evaluated)

            if is_attr and not (replacement.startswith('"') or replacement.startswith("'")):
                replacement = '"' + replacement.replace('"', '&quot;') + '"'
            replacements.append((full_match, replacement))

        except Exception:
            # DO NOT break UI - just skip invalid expressions
            continue

    # Apply all replacements from end to start to avoid position conflicts
    for full_match, replacement in reversed(replacements):
        result = result.replace(full_match, replacement, 1)

    # Restore braces masked inside data-if-true/false attribute values.
    result = result.replace('\x00', '{').replace('\x01', '}')

    return result


# Global runtime instance
runtime = PSXRuntime()
