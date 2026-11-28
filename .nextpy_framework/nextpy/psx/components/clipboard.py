"""
NextPy Clipboard Utilities
Provides copy_to_clipboard function and use_clipboard hook for zero-JS clipboard operations.
"""

from typing import Any, Callable, Tuple
from .component import useState
from ...hooks import setTimeout


class _ClipboardAction:
    """Marker returned by ``copy_to_clipboard()``.

    Inside compiled event handlers the call is rewritten by the hydration
    compiler into a ``CALL_FUNCTION`` action resolved by the JS runtime
    builtin ``copy_to_clipboard`` — this Python object is never executed
    there, so it only carries the text for introspection.

    Awaiting it in real server-side Python raises ``RuntimeError``: the
    browser clipboard cannot be written from the server.
    """

    def __init__(self, text: str):
        self.text = str(text)

    def __call__(self, event=None):
        return self

    def __await__(self):
        raise RuntimeError(
            "copy_to_clipboard() cannot be awaited on the server — the "
            "clipboard lives in the browser. Call it (without await) inside "
            "a component event handler so it compiles to a client-side action."
        )


def copy_to_clipboard(text: str) -> _ClipboardAction:
    """
    Copy text to the user's browser clipboard with zero JS.

    Usage inside a component event handler::

        def handle_copy():
            copy_to_clipboard("text to copy")

    The handler is compiled to a client-side ``CALL_FUNCTION`` action, so the
    write happens in the browser. Do NOT ``await`` it — there is no
    server-side clipboard.

    Args:
        text: The text to copy to clipboard

    Returns:
        _ClipboardAction marker (not executed in compiled handlers)
    """
    return _ClipboardAction(text)


def use_clipboard(timeout: float = 2.0) -> Tuple[Callable[[str], Any], bool]:
    """
    Reactive hook returning (copy_fn, copied_bool).

    Provides built-in copied state management with auto-reset.

    Inside compiled handlers, ``copy(text)`` is rewritten by the hydration
    compiler to the ``__use_clipboard_copy__`` runtime builtin, which writes
    the clipboard AND flips the ``copied`` state with a timed reset — all
    client-side. The Python body of ``copy`` only runs if it is invoked
    outside the compiled-handler path (e.g. server actions), where the
    clipboard write itself is a no-op.

    Args:
        timeout: Time in seconds before copied state resets (default: 2.0).
            Only applies to the server-side fallback path; the compiled
            client path uses the runtime default.

    Returns:
        Tuple of (copy_function, copied_state)

    Example:
        [copy, copied] = use_clipboard(timeout=2.0)

        def handle_copy():
            copy("text to copy")

        return psx('''
            <button onClick={handle_copy}>
                {"Copied!" if copied else "Copy"}
            </button>
        ''')
    """
    [copied, set_copied] = useState(False)

    def copy(text: str):
        """Copy text and manage copied state"""
        copy_to_clipboard(text)
        set_copied(True)
        setTimeout(lambda: set_copied(False), int(timeout * 1000))

    return copy, copied


# Export for convenience
__all__ = ['copy_to_clipboard', 'use_clipboard']
