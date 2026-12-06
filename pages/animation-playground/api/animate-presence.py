"""API Reference — AnimatePresence."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="AnimatePresence",
        intro_html=(
            "<code class=\"font-mono text-[13px] text-zinc-400\">AnimatePresence</code> wraps conditional content so that "
            "<code class=\"font-mono text-[13px] text-zinc-400\">exit</code> animations play before elements leave the DOM. "
            "Without it, removed elements vanish instantly."
        ),
        sections=[
            {
                "title": "Conditional exit",
                "blurb": "Toggle state; the element plays its exit animation, then unmounts.",
                "demo": patterns.dialog(title="Exit on close", body="Backdrop fades, panel shrinks."),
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
                "title": "List removal",
                "blurb": "Removing an item from a {for} list inside AnimatePresence animates its exit; siblings reflow.",
                "demo": patterns.toast(message="Item removed with exit"),
                "code": """<AnimatePresence>
    {for item in items:
        <Motion key={item.id}
                initial={{"opacity": 0, "x": -20}}
                animate={{"opacity": 1, "x": 0}}
                exit={{"opacity": 0, "x": 20}}
                transition={{"duration": 0.3}}>
            {item.label}
        </Motion>
    }
</AnimatePresence>""",
            },
            {
                "title": "Mode: wait",
                "blurb": "For enter/exit pairs (tabs, steppers), sequence them: exit completes before enter starts.",
                "demo": patterns.tabs_indicator(),
                "code": """<AnimatePresence mode="wait">
    {if tab == "a":
        <Motion key="a" initial={{"opacity": 0}} animate={{"opacity": 1}} exit={{"opacity": 0}}>
            Panel A
        </Motion>
    {else:
        <Motion key="b" initial={{"opacity": 0}} animate={{"opacity": 1}} exit={{"opacity": 0}}>
            Panel B
        </Motion>
    }
</AnimatePresence>""",
            },
        ],
        prev_href="/animation-playground/api/layout-flip",
        prev_label="Layout (FLIP)",
        next_href="/animation-playground/api/dynamic-values",
        next_label="Dynamic Values",
    )(props)
