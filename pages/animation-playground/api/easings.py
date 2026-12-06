"""API Reference — Easings."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Easings",
        intro_html=(
            "Easing shapes the velocity curve of an animation. NextPy accepts the CSS easing keywords "
            "plus any <code class=\"font-mono text-[13px] text-zinc-400\">cubic-bezier()</code> string — the same values the Web Animations API understands."
        ),
        sections=[
            {
                "title": "Named curves",
                "blurb": "linear, ease, ease-in, ease-out, ease-in-out — the CSS defaults.",
                "demo": patterns.entrance(content="ease-out (default feel)", variant="up", duration=0.8, easing="ease-out"),
                "code": """transition={{"duration": 0.8, "easing": "ease-out"}}
transition={{"duration": 0.8, "easing": "ease-in"}}
transition={{"duration": 0.8, "easing": "linear"}}""",
            },
            {
                "title": "Spring-like overshoot",
                "blurb": "cubic-bezier(0.34,1.56,0.64,1) overshoots the target then settles — the classic 'pop'.",
                "demo": patterns.entrance(content="pop!", variant="zoom", duration=0.6,
                                          easing="cubic-bezier(0.34,1.56,0.64,1)"),
                "code": """transition={{
    "duration": 0.6,
    "easing": "cubic-bezier(0.34,1.56,0.64,1)",
}}""",
            },
            {
                "title": "Smooth in-out",
                "blurb": "cubic-bezier(0.65,0,0.35,1) — gentle acceleration and deceleration for large movements.",
                "demo": patterns.entrance(content="glide", variant="left", duration=0.9,
                                          easing="cubic-bezier(0.65,0,0.35,1)"),
                "code": """transition={{
    "duration": 0.9,
    "easing": "cubic-bezier(0.65,0,0.35,1)",
}}""",
            },
            {
                "title": "Steps — typewriter & ticks",
                "blurb": "steps(n) jumps between n discrete states — perfect for typing, odometers and steppers.",
                "demo": patterns.typing(text="steps(12) cadence"),
                "code": """transition={{"duration": 2, "easing": "steps(12)"}}""",
            },
        ],
        prev_href="/animation-playground/api/transition",
        prev_label="Transition",
        next_href="/animation-playground/api/gestures",
        next_label="Gestures",
    )(props)
