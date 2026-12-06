"""Get Started — Installation."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="Installation",
        intro_html=(
            "NextPy is a single Python package — no Node.js toolchain, no build step. "
            "Animations are part of the framework: <code class=\"font-mono text-[13px] text-zinc-400\">Motion</code> "
            "compiles to the Web Animations API at runtime."
        ),
        sections=[
            {
                "title": "1. Install the framework",
                "blurb": "One pip install gives you the server, the PSX compiler and the animation runtime.",
                "demo": patterns.spinner(),
                "code": """pip install nextpy-framework

# or, inside a project scaffolded with `nextpy create`:
# requirements.txt already pins nextpy-framework""",
            },
            {
                "title": "2. Scaffold an app",
                "blurb": "The CLI generates pages, components, styles and a ready-to-run main.py.",
                "demo": patterns.typing(text="nextpy create myapp"),
                "code": """nextpy create myapp
cd myapp
nextpy dev        # starts the dev server + opens the browser""",
            },
            {
                "title": "3. Verify the runtime",
                "blurb": "Open the scaffolded homepage — every Motion element on the page is driven by the same runtime you will use.",
                "demo": patterns.entrance(content="It works!", variant="zoom"),
                "code": """# pages/index.py — already scaffolded with PSX
from nextpy.psx import interactive_component as component


@component
def Home(props=None):
    return (
        <div class="p-8 text-center">
            <h1 class="text-3xl font-bold">Hello NextPy</h1>
        </div>
    )


default = Home""",
            },
        ],
        next_href="/animation-playground/get-started/first-animation",
        next_label="Your First Animation",
    )(props)
