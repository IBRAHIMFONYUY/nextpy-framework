"""API Reference — Gestures."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Gestures",
        intro_html=(
            "<code class=\"font-mono text-[13px] text-zinc-400\">whileHover</code> and "
            "<code class=\"font-mono text-[13px] text-zinc-400\">whileTap</code> bind pointer gestures automatically — "
            "no event handlers, no state. They accept the same style maps as <code class=\"font-mono text-[13px] text-zinc-400\">animate</code>, "
            "including keyframe arrays."
        ),
        sections=[
            {
                "title": "whileHover",
                "blurb": "Plays on mouseenter, reverses on mouseleave. Combine transforms for tactile feedback.",
                "demo": patterns.gestures(label="Hover me"),
                "code": """<Motion
    whileHover={{"scale": 1.06, "y": -3}}
    transition={{"duration": 0.18}}
>
    ...
</Motion>""",
            },
            {
                "title": "whileTap",
                "blurb": "Plays while the pointer is pressed — the 'press' feel. Pair with whileHover for buttons.",
                "demo": patterns.gestures(label="Press and hold", hover={"scale": 1.05, "y": -2}, tap={"scale": 0.92}),
                "code": """<Motion
    whileHover={{"scale": 1.05, "y": -2}}
    whileTap={{"scale": 0.92}}
    transition={{"duration": 0.15}}
>
    ...
</Motion>""",
            },
            {
                "title": "Gesture + entrance together",
                "blurb": "initial/animate run on mount; gestures layer on top. One element, full lifecycle.",
                "demo": patterns.entrance(content="hover after it lands", variant="up", duration=0.5),
                "code": """<Motion
    initial={{"opacity": 0, "y": 16}}
    animate={{"opacity": 1, "y": 0}}
    whileHover={{"scale": 1.04}}
    whileTap={{"scale": 0.97}}
    transition={{"duration": 0.4}}
>
    ...
</Motion>""",
            },
        ],
        prev_href="/animation-playground/api/easings",
        prev_label="Easings",
        next_href="/animation-playground/api/layout-flip",
        next_label="Layout (FLIP)",
    )(props)
