"""API Reference — Layout (FLIP)."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Layout (FLIP)",
        intro_html=(
            "<code class=\"font-mono text-[13px] text-zinc-400\">layout={True}</code> opts an element into FLIP: the runtime snapshots its "
            "bounding box before DOM mutations and animates it to the new box after — First, Last, Invert, Play. "
            "Ideal for accordions, reordering lists, tabs and responsive reflows."
        ),
        sections=[
            {
                "title": "layout={True}",
                "blurb": "Any Motion with layout tracks its box. When siblings above it resize, it glides instead of jumping.",
                "demo": patterns.accordion_open(content="This panel's box is tracked"),
                "code": """<Motion layout={True} transition={{"duration": 0.45, "easing": "ease-in-out"}}>
    ...
</Motion>""",
            },
            {
                "title": "Accordion pattern",
                "blurb": "Wrap each row in layout Motion; toggle content height with state — rows below slide smoothly.",
                "demo": patterns.accordion_open(content="Row two moves up when row one collapses"),
                "code": """{for item in items:
    <Motion layout={True} transition={{"duration": 0.4}}>
        <button onclick={item.toggle}>{item.title}</button>
        {if item.open:
            <div>{item.body}</div>
        }
    </Motion>
}""",
            },
            {
                "title": "Reorderable lists",
                "blurb": "Swap array order in state; every layout-tracked row animates to its new position.",
                "demo": patterns.stagger(items=["Row A", "Row B", "Row C"]),
                "code": """def move_up(i):
    items = list(state_items)
    items[i], items[i - 1] = items[i - 1], items[i]
    set_items(items)

{for item in items:
    <Motion layout={True} transition={{"duration": 0.35}}>
        {item}
    </Motion>
}""",
            },
        ],
        prev_href="/animation-playground/api/gestures",
        prev_label="Gestures",
        next_href="/animation-playground/api/animate-presence",
        next_label="AnimatePresence",
    )(props)
