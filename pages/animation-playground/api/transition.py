"""API Reference — Transition."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Transition",
        intro_html=(
            "<code class=\"font-mono text-[13px] text-zinc-400\">transition</code> controls timing: duration, easing, delay, "
            "repeat and direction. It applies to initial→animate, gestures and exits alike."
        ),
        sections=[
            {
                "title": "duration & delay",
                "blurb": "Seconds as floats. delay staggers siblings without extra state.",
                "demo": patterns.stagger(items=["0ms", "80ms", "160ms", "240ms"]),
                "code": """transition={{
    "duration": 0.4,
    "delay": 0.08,      # seconds
    "easing": "ease-out",
}}""",
            },
            {
                "title": "easing",
                "blurb": "Named curves: linear, ease, ease-in, ease-out, ease-in-out — or a cubic-bezier string for custom curves.",
                "demo": patterns.entrance(content="cubic-bezier(0.34,1.56,0.64,1)", variant="zoom",
                                          duration=0.7, easing="cubic-bezier(0.34,1.56,0.64,1)"),
                "code": """transition={{
    "duration": 0.7,
    "easing": "cubic-bezier(0.34,1.56,0.64,1)",  # spring overshoot
}}""",
            },
            {
                "title": "repeat & repeatType",
                "blurb": "repeat: Infinity loops forever; repeatType alternates direction for yoyo effects.",
                "demo": patterns.pulse(kind="opacity", content="breathing"),
                "code": """transition={{
    "duration": 1.2,
    "repeat": "Infinity",
    "repeatType": "reverse",   # yoyo
    "easing": "ease-in-out",
}}""",
            },
            {
                "title": "Keyframe timing",
                "blurb": "When animate holds arrays, transition can carry per-keyframe timing via easing arrays.",
                "demo": patterns.shake(axis="x", content="shake!"),
                "code": """animate={{"x": [0, -12, 12, -8, 8, 0]}}
transition={{"duration": 0.5, "easing": "ease-in-out"}}""",
            },
        ],
        prev_href="/animation-playground/api/motion-props",
        prev_label="Motion Props",
        next_href="/animation-playground/api/easings",
        next_label="Easings",
    )(props)
