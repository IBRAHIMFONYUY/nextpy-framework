"""Regression tests: compiler builtin names must be resolvable by the JS runtime.

The PSX action compiler (nextpy/psx/compiler/actions.py) translates Python
builtins to JS names via ``python_builtins``. If the JS action runtime
(nextpy/psx/runtime/js_actions_runtime.py) does not know a name, handlers
crash client-side with ``Unknown function: <name>``.

This test statically checks every compiler builtin mapping against the
runtime's registered functions and known JS globals — no browser needed.
"""

import re

from nextpy.psx.compiler.actions import ActionCompiler
from nextpy.psx.runtime.js_actions_runtime import JS_ACTION_RUNTIME_SCRIPT

# JS globals that the runtime resolves via window[funcName] or the dotted
# global resolver (_resolveGlobalFunction walks window/globalThis).
KNOWN_JS_GLOBAL_ROOTS = {
    "Array", "Math", "console", "JSON", "Object", "String", "Number",
    "Boolean", "Date", "Promise", "Set", "Map", "WeakMap", "WeakSet",
    "RegExp", "Error", "TypeError", "RangeError", "SyntaxError",
    "ReferenceError", "EvalError", "URIError", "AggregateError",
    "ArrayBuffer", "DataView", "Int8Array", "Uint8Array", "Uint8ClampedArray",
    "Int16Array", "Uint16Array", "Int32Array", "Uint32Array",
    "Float32Array", "Float64Array", "BigInt64Array", "BigUint64Array",
    "BigInt", "Symbol", "Intl", "Reflect", "Proxy", "Function",
    "parseInt", "parseFloat", "isNaN", "isFinite", "NaN", "Infinity",
    "undefined", "eval", "escape", "unescape", "encodeURIComponent",
    "decodeURIComponent", "encodeURI", "decodeURI", "btoa", "atob",
    "setTimeout", "setInterval", "clearTimeout", "clearInterval",
    "queueMicrotask", "requestAnimationFrame", "cancelAnimationFrame",
    "fetch", "alert", "confirm", "prompt", "structuredClone",
    "window", "document", "navigator", "location", "history",
    "localStorage", "sessionStorage", "URL", "URLSearchParams", "Blob",
    "File", "FileReader", "FormData", "Headers", "Request", "Response",
    "Event", "CustomEvent", "EventTarget", "AbortController", "AbortSignal",
    "WebSocket", "EventSource", "Worker", "Image", "MutationObserver",
    "IntersectionObserver", "ResizeObserver", "PerformanceObserver",
    "getComputedStyle", "matchMedia", "requestIdleCallback",
    "cancelIdleCallback", "globalThis",
}


def _registered_runtime_functions() -> set:
    """Extract every name registered via this.functions.set('name', ...)"""
    return set(re.findall(r"this\.functions\.set\('([^']+)'", JS_ACTION_RUNTIME_SCRIPT))


def test_compiler_builtins_are_registered_in_js_runtime():
    registered = _registered_runtime_functions()
    missing = []
    for py_name, js_name in ActionCompiler.python_builtins.items():
        if py_name == "print":
            continue  # compiled to the PRINT action, not CALL_FUNCTION
        if js_name in registered:
            continue
        if "." in js_name:
            root = js_name.split(".", 1)[0]
            if root in KNOWN_JS_GLOBAL_ROOTS:
                continue
            missing.append(f"{py_name} -> {js_name} (unknown global root '{root}')")
        elif js_name in KNOWN_JS_GLOBAL_ROOTS:
            continue
        else:
            missing.append(f"{py_name} -> {js_name} (not registered, not a known global)")
    assert not missing, (
        "Compiler builtins missing from the JS action runtime — handlers using "
        "these will crash with 'Unknown function':\n  " + "\n  ".join(missing)
    )


def test_runtime_registers_all_dunder_builtins():
    """Every __x__ name the compiler can emit must be registered."""
    registered = _registered_runtime_functions()
    emitted_dunder = {
        js_name
        for js_name in ActionCompiler.python_builtins.values()
        if js_name.startswith("__") and js_name.endswith("__")
    }
    missing = sorted(emitted_dunder - registered)
    assert not missing, f"Dunder builtins not registered in JS runtime: {missing}"
