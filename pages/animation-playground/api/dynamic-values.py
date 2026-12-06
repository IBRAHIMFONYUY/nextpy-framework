"""API Reference — Dynamic Values."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="api",
        name="Dynamic Values",
        intro_html=(
            "Animation targets can be driven by component state: pass state into <code class=\"font-mono text-[13px] text-zinc-400\">animate</code> "
            "and the element tweens whenever the value changes. No imperative animation code — just reactive props."
        ),
        sections=[
            {
                "title": "State-driven targets",
                "blurb": 'animate={{"x": x * 100}} — the box slides to a new position on every state change.',
                "demo": patterns.progress(pct=64),
                "code": """[x, set_x] = useState(0)

<Motion
    animate={{"x": x * 100, "opacity": 1}}
    transition={{"duration": 0.4, "easing": "ease-out"}}
    className="h-10 w-10 rounded-lg bg-blue-500"
/>

# buttons: set_x(0) / set_x(1) / set_x(2)""",
            },
            {
                "title": "Conditional styles",
                "blurb": "Pick different animate maps per state — the runtime tweens between them.",
                "demo": patterns.pulse(kind="scale", content="toggle me"),
                "code": """[active, set_active] = useState(False)

<Motion
    animate={{"scale": 1.1 if active else 1, "backgroundColor": "#3b82f6" if active else "#27272a"}}
    transition={{"duration": 0.3}}
>
    ...
</Motion>""",
            },
            {
                "title": "Derived values",
                "blurb": "Compute targets from state — progress percentages, positions, rotations — and let Motion interpolate.",
                "demo": patterns.progress(pct=88),
                "code": """[progress, set_progress] = useState(0)

# bar width follows state
<Motion animate={{"width": f"{progress}%"}} transition={{"duration": 0.3}}>
    ...
</Motion>

# callServerAction updates progress → UI animates automatically""",
            },
        ],
        prev_href="/animation-playground/api/animate-presence",
        prev_label="AnimatePresence",
        next_href="/animation-playground/basics",
        next_label="Basics",
    )(props)
