"""Guide-page factory for the animation playground.

Builds docs-style pages (intro + numbered sections with a live demo and a
copy-paste code block) for the ``get-started`` and ``api`` groups. Demos are
plain callables returning PSX elements (see ``patterns.py``); code is a
literal string shown in a ``CodeBlock`` with a copy button.
"""

from nextpy.psx import component, Link, psx
from .base import DemoFrame, CodeBlock


def _nav(group_label, name):
    return (
        '<nav class="mb-8 flex items-center gap-2 text-sm text-zinc-500">'
        '<Link href="/animation-playground" className="hover:text-zinc-300">Playground</Link>'
        '<span class="text-zinc-700">/</span>'
        f'<span class="text-zinc-300">{{group_v}}</span>'
        '<span class="text-zinc-700">/</span>'
        f'<span class="text-zinc-300">{{name_v}}</span>'
        '</nav>'
    )


def guide_page(group, name, intro_html, sections, prev_href=None, next_href=None,
               prev_label=None, next_label=None):
    """Return a ``Page`` component for a guide page.

    Args:
        group: group slug (e.g. ``"get-started"``) — used for the nav label.
        name: page title shown in the nav and header.
        intro_html: raw HTML string rendered under the header (guides/prose).
        sections: list of dicts with keys ``title``, ``blurb``, ``demo``
            (callable returning PSX) and ``code`` (str).
        prev_href/next_href/prev_label/next_label: optional footer links.
    """
    from .registry import GROUP_LABELS

    group_label = GROUP_LABELS.get(group, group)

    parts = []
    for i, s in enumerate(sections):
        num = f"{i + 1:02d}"
        parts.append(
            f'<section class="mb-12">'
            f'<div class="mb-4 flex items-baseline gap-3">'
            f'<span class="font-mono text-xs text-zinc-600">{num}</span>'
            f'<div><h3 class="text-lg font-semibold text-zinc-100">{{s{i}_title}}</h3>'
            f'{{s{i}_blurb_el}}</div></div>'
            f'<div class="grid gap-6 lg:grid-cols-2">'
            f'<DemoFrame>{{s{i}_demo}}</DemoFrame>'
            f'<CodeBlock code={{s{i}_code}} language="python" />'
            f'</div></section>'
        )
    sections_html = "".join(parts)

    footer_cells = []
    if prev_href:
        footer_cells.append(
            f'<a href="{prev_href}" class="group block p-4 rounded-xl border border-zinc-800 bg-zinc-900/40 hover:border-zinc-700">'
            f'<span class="block text-xs text-zinc-500 uppercase tracking-wide">Previous</span>'
            f'<span class="text-sm font-semibold text-zinc-200 group-hover:text-blue-400">{{prev_label}}</span></a>'
        )
    else:
        footer_cells.append("<div></div>")
    if next_href:
        footer_cells.append(
            f'<a href="{next_href}" class="group block p-4 rounded-xl border border-zinc-800 bg-zinc-900/40 hover:border-zinc-700 text-right">'
            f'<span class="block text-xs text-zinc-500 uppercase tracking-wide">Next</span>'
            f'<span class="text-sm font-semibold text-zinc-200 group-hover:text-blue-400">{{next_label}}</span></a>'
        )
    else:
        footer_cells.append("<div></div>")
    footer_html = (
        '<footer class="grid gap-4 border-t border-zinc-800/60 pt-8 sm:grid-cols-2">'
        + "".join(footer_cells) + "</footer>"
    )

    page_jsx = f"""<div class="mx-auto max-w-5xl px-6 py-16">
        {_nav(group, name)}
        <header class="mb-10 max-w-2xl">
            <h1 class="text-2xl font-semibold tracking-tight text-white">{{name_v}}</h1>
            <div class="mt-3 text-[15px] leading-relaxed text-zinc-500">{{intro_html}}</div>
        </header>
        {sections_html}
        {footer_html}
    </div>"""

    ctx = {
        "Link": Link,
        "DemoFrame": DemoFrame,
        "CodeBlock": CodeBlock,
        "group_v": group_label,
        "name_v": name,
        "intro_html": "_RAW_CODE:" + intro_html,
        "prev_label": prev_label or "",
        "next_label": next_label or "",
    }
    for i, s in enumerate(sections):
        ctx[f"s{i}_title"] = s["title"]
        blurb = s.get("blurb") or ""
        ctx[f"s{i}_blurb_el"] = (
            "_RAW_CODE:<p class=\"mt-0.5 text-sm text-zinc-500\">" + blurb + "</p>"
            if blurb else ""
        )
        ctx[f"s{i}_demo"] = s["demo"]
        ctx[f"s{i}_code"] = s["code"]

    @component
    def Page(props=None):
        props = props or {}
        return psx(page_jsx, dict(ctx))

    Page.__name__ = "Page"
    return Page
