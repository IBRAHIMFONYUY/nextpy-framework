"""API Reference — Motion Props."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Motion Props",
        intro_html=(
            "<code class=\"font-mono text-[13px] text-zinc-400\">Motion</code> accepts style maps and behavior props. "
            "Style props take scalars or keyframe arrays; behavior props wire gestures, layout tracking and exits."
        ),
        sections=[
            {
                "title": "initial / animate",
                "blurb": "initial applies before mount, animate is the target. Values: opacity, x, y, scale, rotate, width, height, and any CSS property.",
                "demo": patterns.entrance(content="opacity · x · y · scale · rotate", variant="left"),
                "code": """<Motion
    initial={{"opacity": 0, "y": 24, "scale": 0.95}}
    animate={{"opacity": 1, "y": 0, "scale": 1}}
    transition={{"duration": 0.5}}
>
    ...
</Motion>""",
            },
            {
                "title": "exit + AnimatePresence",
                "blurb": "exit defines the leave animation. It only plays when the element is removed inside an AnimatePresence boundary.",
                "demo": patterns.dialog(title="Exit animation", body="Plays before the element leaves the DOM."),
                "code": """<AnimatePresence>
    {if open:
        <Motion
            initial={{"opacity": 0, "scale": 0.9}}
            animate={{"opacity": 1, "scale": 1}}
            exit={{"opacity": 0, "scale": 0.9}}
            transition={{"duration": 0.25}}
        >
            ...
        </Motion>
    }
</AnimatePresence>""",
            },
            {
                "title": "whileHover / whileTap",
                "blurb": "Gesture style maps — same shape as animate. Bound automatically; no event handlers needed.",
                "demo": patterns.gestures(label="Hover & press me"),
                "code": """<Motion
    whileHover={{"scale": 1.06, "y": -3}}
    whileTap={{"scale": 0.94}}
    transition={{"duration": 0.18}}
>
    ...
</Motion>""",
            },
            {
                "title": "layout",
                "blurb": "layout={True} registers the element for FLIP: when siblings resize or reorder, it glides to its new box.",
                "demo": patterns.accordion_open(content="FLIP tracks this panel's box"),
                "code": """<Motion layout={True} transition={{"duration": 0.45}}>
    ...
</Motion>""",
            },
        ],
        prev_href="/animation-playground/get-started/next-steps",
        prev_label="Next Steps",
        next_href="/animation-playground/api/transition",
        next_label="Transition",
    )(props)
