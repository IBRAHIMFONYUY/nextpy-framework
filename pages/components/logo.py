"""Next.js-style SVG logo for NextPy.

Rendered via ``psx()`` so the raw SVG markup (hyphenated attributes,
``url(#...)`` gradient refs) is emitted verbatim. Uses ``currentColor``
throughout, so the mark auto-inverts: near-black in light mode, off-white
in dark mode (via ThemeProvider's ``html.dark .text-black`` rule).
"""

import itertools
from nextpy.psx import component, psx

_logo_counter = itertools.count(1)


@component
def Logo(props=None):
    """Horizontal Next.py lockup: circular N monogram + wordmark + .PY pill."""
    props = props or {}
    cls = props.get("class", "h-9 w-auto text-black transition-colors duration-200")
    variant = props.get("variant", "full")  # "full" or "icon"

    # Unique ID per render prevents broken url(#...) refs when Logo appears multiple times
    uid = next(_logo_counter)
    n_grad_id = f"nextpy-n-grad-{uid}"
    bar_grad_id = f"nextpy-bar-grad-{uid}"

    view_box = "0 0 40 40" if variant == "icon" else "0 0 148 40"

    wordmark = ""
    if variant != "icon":
        wordmark = """
          <text x="48" y="27.5" fill="currentColor"
                font-family="ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Inter', sans-serif"
                font-weight="700" font-size="24" letter-spacing="-0.045em">Next</text>
          <rect x="104" y="10" width="38" height="20" rx="5"
                fill="currentColor" fill-opacity="0.06"
                stroke="currentColor" stroke-opacity="0.22" stroke-width="1.2" />
          <text x="123" y="23.5" text-anchor="middle" fill="currentColor"
                font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
                font-weight="600" font-size="11.5" letter-spacing="0.04em">.PY</text>
        """

    return psx(f"""
        <svg class="{cls}" viewBox="{view_box}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Next.py">
          <defs>
            <linearGradient id="{n_grad_id}" x1="16.2" y1="15.5" x2="28.5" y2="32.5" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="currentColor" stop-opacity="1" />
              <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
            </linearGradient>
            <linearGradient id="{bar_grad_id}" x1="25.5" y1="12" x2="25.5" y2="25.5" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="currentColor" stop-opacity="1" />
              <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
            </linearGradient>
          </defs>

          <!-- Outer circular ring with subtle inner tint -->
          <circle cx="20" cy="20" r="17.5" fill="currentColor" fill-opacity="0.03" stroke="currentColor" stroke-width="2" />

          <!-- Left vertical stem (solid) -->
          <path d="M13.5 12H16.2V28H13.5V12Z" fill="currentColor" />

          <!-- Diagonal slash (clean fade out toward bottom-right ring) -->
          <path d="M16.2 12L28.2 30.2L25.9 31.7L16.2 16.9V12Z" fill="url(#{n_grad_id})" />

          <!-- Right vertical bar (fades downward) -->
          <rect x="24.2" y="12" width="2.6" height="13.5" fill="url(#{bar_grad_id})" />

          {wordmark}
        </svg>
    """)
