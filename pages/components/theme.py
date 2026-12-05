"""PSX theme provider — dark/light mode for the whole site.

A single self-contained PSX component that:
  * holds theme state with ``useState``
  * persists it to ``localStorage`` and applies a ``dark`` class on
    ``<html>`` via ``useEffect`` (existing PSX hooks — no raw JS/HTML)
  * ensures ``/static/nextpy-theme.css`` is linked from ``<head>`` on
    mount as a fallback (guarded by id so remounts/client-side
    navigation never inject duplicates)
  * renders a floating toggle button whose icon swaps via CSS

Notes for the PSX action compiler:
  * ``classList.toggle`` is used instead of ``add``/``remove`` because the
    compiler rewrites ``.remove()`` to ``splice(indexOf(...))`` (a list
    op) which DOMTokenList does not implement.
  * The stylesheet lives in ``public/nextpy-theme.css`` (served at
    ``/static/nextpy-theme.css``) so it can be linked before paint;
    compiled actions cannot see module-level constants, which is why
    the effect below only injects the ``<link>`` tag, not the CSS text.
  * Only simple global objects (``document``, ``localStorage``, ``window``)
    are used as method-call receivers; dotted chains are assigned to a
    local first.
"""

from nextpy.psx import interactive_component, useState, useEffect, psx


@interactive_component
def ThemeProvider(props=None):
    """Global dark/light theme provider (see module docstring)."""
    [theme, set_theme] = useState("light")

    # Ensure the theme stylesheet is linked (fallback for cases where the
    # parse-time init script did not run, e.g. non-HTML embedding).
    # Guarded by id so remounts never inject a duplicate <link>.
    def ensure_theme_css():
        if not document.getElementById("nextpy-theme-css"):
            head = document.head
            head.insertAdjacentHTML("beforeend", "<link id=\"nextpy-theme-css\" rel=\"stylesheet\" href=\"/static/nextpy-theme.css\">")

    useEffect(ensure_theme_css, [])

    # Apply the theme to <html> and persist it whenever it changes.
    def apply_theme():
        is_dark = theme == "dark"
        cls = document.documentElement.classList
        cls.toggle("dark", is_dark)
        localStorage.setItem("nextpy-theme", "dark" if is_dark else "light")

    useEffect(apply_theme, [theme])

    # Load the persisted theme once on mount.
    def load_theme():
        stored = localStorage.getItem("nextpy-theme")
        if stored == "dark":
            set_theme("dark")

    useEffect(load_theme, [])

    def toggle_theme(e):
        set_theme("dark" if theme == "light" else "light")

    return psx("""
        <button type="button" onclick="toggle_theme" aria-label="Toggle dark mode"
            class="fixed bottom-6 right-6 z-50 flex items-center justify-center w-12 h-12 rounded-full shadow-lg transition-all duration-200 bg-white border border-gray-200 text-gray-700 hover:bg-gray-50 hover:shadow-xl">
            <svg class="nextpy-theme-icon-moon w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M21.752 15.002A9.718 9.718 0 0118 15.75c-5.385 0-9.75-4.365-9.75-9.75 0-1.33.266-2.597.748-3.752A9.753 9.753 0 003 11.25C3 16.635 7.365 21 12.75 21a9.753 9.753 0 009.002-5.998z"/></svg>
            <svg class="nextpy-theme-icon-sun w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M12 3v2.25m6.364.386l-1.591 1.591M21 12h-2.25m-.386 6.364l-1.591-1.591M12 18.75V21m-4.773-4.227l-1.591 1.591M5.25 12H3m4.227-4.773L5.636 5.636M15.75 12a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0z"/></svg>
        </button>
    """)
