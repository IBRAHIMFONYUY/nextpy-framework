"""Get Started — PSX Syntax."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="PSX Syntax",
        intro_html=(
            "PSX is JSX written in Python: HTML-like tags, Python expressions in braces, "
            "and real Python logic — loops, conditionals, function calls — inline."
        ),
        sections=[
            {
                "title": "1. Markup is HTML, logic is Python",
                "blurb": "Tags look like JSX, but {expr} evaluates Python. class (not className) maps to the HTML attribute.",
                "demo": patterns.entrance(content="Styled with Tailwind", variant="fade"),
                "code": """<div class="rounded-xl bg-zinc-900 p-6 text-white">
    <h2 class="text-xl font-bold">{title}</h2>
    <p class="text-zinc-400">{description}</p>
</div>""",
            },
            {
                "title": "2. Expressions and loops",
                "blurb": "{for} and {if} are Python control flow inside markup. Lists re-render when state changes.",
                "demo": patterns.stagger(items=["Alpha", "Beta", "Gamma"]),
                "code": """{for item in items:
    <Motion key={item} initial={{"opacity": 0}} animate={{"opacity": 1}}>
        {item}
    </Motion>
}

{if loading:
    <Spinner />
{else:
    <Results data={data} />
}""",
            },
            {
                "title": "3. Components are Python functions",
                "blurb": "@component turns a function into a reusable element. Props arrive as a dict; default exports the page.",
                "demo": patterns.gestures(label="Reusable button"),
                "code": """from nextpy.psx import component


@component
def Badge(props=None):
    props = props or {}
    label = props.get("label", "New")
    return (
        <span class="rounded-full bg-blue-500/15 px-2.5 py-0.5 text-xs text-blue-300">
            {label}
        </span>
    )


# used elsewhere as: <Badge label="Beta" />""",
            },
        ],
        prev_href="/animation-playground/get-started/first-animation",
        prev_label="Your First Animation",
        next_href="/animation-playground/get-started/state-and-events",
        next_label="State & Events",
    )(props)
