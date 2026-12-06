"""Get Started — Your First Animation."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="Your First Animation",
        intro_html=(
            "A complete, copy-pasteable Motion component. Every prop maps to the Web Animations API — "
            "no JavaScript bundle, no build step."
        ),
        sections=[
            {
                "title": "1. The smallest possible animation",
                "blurb": "initial is the from-state, animate the target. The element mounts, plays, and stays.",
                "demo": patterns.entrance(content="Faded in", variant="up"),
                "code": """from nextpy.psx import interactive_component as component, Motion


@component
def FadeIn(props=None):
    return (
        <Motion
            initial={{"opacity": 0, "y": 24}}
            animate={{"opacity": 1, "y": 0}}
            transition={{"duration": 0.5, "easing": "ease-out"}}
            className="rounded-lg bg-blue-600 px-6 py-3 text-white"
        >
            Faded in
        </Motion>
    )


default = FadeIn""",
            },
            {
                "title": "2. Add a transition",
                "blurb": "duration, easing and delay live on transition. Easing accepts names or cubic-bezier curves.",
                "demo": patterns.entrance(content="Spring pop", variant="zoom", duration=0.6,
                                          easing="cubic-bezier(0.34,1.56,0.64,1)"),
                "code": """<Motion
    initial={{"opacity": 0, "scale": 0.8}}
    animate={{"opacity": 1, "scale": 1}}
    transition={{
        "duration": 0.6,
        "easing": "cubic-bezier(0.34,1.56,0.64,1)",  # springy overshoot
        "delay": 0.1,
    }}
>
    Spring pop
</Motion>""",
            },
            {
                "title": "3. Replay it with state",
                "blurb": "Toggle a state value to remount the element — the entrance plays again. This is the playground's Replay pattern.",
                "demo": patterns.stagger(items=["One", "Two", "Three"]),
                "code": """from nextpy.psx import interactive_component as component, useState, Motion


@component
def Replayable(props=None):
    [show, set_show] = useState(True)

    def replay(e):
        set_show(False)
        # remount on the next tick so the entrance replays
        setTimeout(lambda: set_show(True), 50)

    return (
        <div>
            <button onclick={replay}>Replay</button>
            {if show:
                <Motion initial={{"opacity": 0}} animate={{"opacity": 1}}>
                    Hello
                </Motion>
            }
        </div>
    )


default = Replayable""",
            },
        ],
        prev_href="/animation-playground/get-started/installation",
        prev_label="Installation",
        next_href="/animation-playground/get-started/psx-syntax",
        next_label="PSX Syntax",
    )(props)
