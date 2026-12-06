"""Get Started — Project Structure."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="Project Structure",
        intro_html=(
            "A scaffolded NextPy app is a plain Python project. Pages are file-based routes, "
            "components are reusable PSX functions, and server actions live next to your pages."
        ),
        sections=[
            {
                "title": "1. pages/ — file-based routing",
                "blurb": "pages/index.py → /, pages/about.py → /about, pages/blog/[slug].py → /blog/:slug.",
                "demo": patterns.marquee(items=["/", "/about", "/blog/[slug]", "/api/notes"]),
                "code": """myapp/
├── main.py               # app entry — uvicorn + NextPyApp
├── pages/
│   ├── index.py          # → /
│   ├── about.py          # → /about
│   ├── blog/
│   │   └── [slug].py     # → /blog/:slug
│   └── api/
│       └── notes.py      # → /api/notes
├── components/           # reusable PSX components
├── styles/styles.css     # Tailwind source
└── public/               # static assets""",
            },
            {
                "title": "2. components/ — reusable UI",
                "blurb": "Any @component function can be imported and used as a tag. Keep them prop-driven.",
                "demo": patterns.entrance(content="<Card title=... />", variant="zoom"),
                "code": """# components/Card.py
from nextpy.psx import component


@component
def Card(props=None):
    props = props or {}
    return (
        <div class="rounded-xl border border-zinc-800 p-6">
            <h3 class="font-semibold">{props.get('title')}</h3>
            {props.get('children')}
        </div>
    )


# pages/index.py
from components.Card import Card

<Card title="Hello">
    <p>Composable content</p>
</Card>""",
            },
            {
                "title": "3. Server actions — Python from the browser",
                "blurb": "@server_action functions are callable from PSX via callServerAction. No REST boilerplate.",
                "demo": patterns.toast(message="Saved!"),
                "code": """# pages/actions/notes.py
from nextpy.server_actions import server_action


@server_action()
async def add_note(text: str = ""):
    db = get_session()
    note = Note(text=text)
    db.add(note)
    db.commit()
    return {"success": True, "id": note.id}


# in a component:
callServerAction("add_note", {"text": draft})""",
            },
        ],
        prev_href="/animation-playground/get-started/state-and-events",
        prev_label="State & Events",
        next_href="/animation-playground/get-started/next-steps",
        next_label="Next Steps",
    )(props)
