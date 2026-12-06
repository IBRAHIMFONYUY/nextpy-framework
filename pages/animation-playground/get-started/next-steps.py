"""Get Started — Next Steps."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="Next Steps",
        intro_html=(
            "You have the full motion vocabulary now. From here: compose patterns into real UI, "
            "browse the component gallery, and ship."
        ),
        sections=[
            {
                "title": "1. Browse the component gallery",
                "blurb": "67 animated components — accordion, dialog, carousel, data-table and more — each with live demos and copy-paste code.",
                "demo": patterns.burst(),
                "code": """# every gallery page follows the same shape:
#   live demo  →  copy-paste PSX  →  one-line guide

# /animation-playground/components/dialog
# /animation-playground/components/carousel
# /animation-playground/components/data-table""",
            },
            {
                "title": "2. Compose patterns",
                "blurb": "Stack entrance + gesture + presence for production-feeling UI: modals, toasts, lists, loaders.",
                "demo": patterns.dialog(title="Deploy complete", body="Build finished in 42s"),
                "code": """<AnimatePresence>
    {if open:
        <Motion
            initial={{"opacity": 0, "scale": 0.95}}
            animate={{"opacity": 1, "scale": 1}}
            exit={{"opacity": 0, "scale": 0.95}}
            transition={{"duration": 0.2}}
        >
            <Modal>...</Modal>
        </Motion>
    }
</AnimatePresence>""",
            },
            {
                "title": "3. Ship it",
                "blurb": "nextpy build produces a production bundle; deploy to Vercel, Render or any ASGI host.",
                "demo": patterns.progress(pct=100),
                "code": """nextpy build
# or run production directly:
nextpy start --host 0.0.0.0 --port 8080

# Vercel: the scaffolded api/index.py exposes the FastAPI app
# as a serverless function — push and deploy.""",
            },
        ],
        prev_href="/animation-playground/get-started/project-structure",
        prev_label="Project Structure",
        next_href="/animation-playground/api/motion-props",
        next_label="Motion Props",
    )(props)
