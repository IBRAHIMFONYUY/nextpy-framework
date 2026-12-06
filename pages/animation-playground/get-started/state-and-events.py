"""Get Started — State & Events."""

from nextpy.psx import component
from pages._anim.guide import guide_page
from pages._anim import patterns


@component
def Page(props=None):
    props = props or {}
    return guide_page(
        group="get-started",
        name="State & Events",
        intro_html=(
            "Interactive components use hooks: <code class=\"font-mono text-[13px] text-zinc-400\">useState</code> for state, "
            "<code class=\"font-mono text-[13px] text-zinc-400\">useEffect</code> for side effects, and plain Python functions "
            "for event handlers. State changes re-render the component — and re-run its animations."
        ),
        sections=[
            {
                "title": "1. useState",
                "blurb": "Destructured like a tuple: [value, setter]. The setter triggers a re-render.",
                "demo": patterns.progress(pct=42),
                "code": """from nextpy.psx import interactive_component as component, useState


@component
def Counter(props=None):
    [count, set_count] = useState(0)

    return (
        <div class="text-center">
            <p class="text-4xl font-bold">{count}</p>
            <button onclick={lambda e: set_count(count + 1)}>
                +1
            </button>
        </div>
    )


default = Counter""",
            },
            {
                "title": "2. Event handlers",
                "blurb": "onclick, oninput, onsubmit... take a Python callable. The event is passed as the first argument.",
                "demo": patterns.gestures(label="Click me"),
                "code": """def handle_submit(e):
    e.prevent_default()
    callServerAction("save", {"text": text})

<form onsubmit={handle_submit}>
    <input value={text} oninput={lambda e: set_text(e.target.value)} />
    <button type="submit">Save</button>
</form>""",
            },
            {
                "title": "3. Animating with state",
                "blurb": "Pass state into animate — the element tweens to the new target whenever state changes.",
                "demo": patterns.progress(pct=72),
                "code": """[x, set_x] = useState(0)

<Motion
    animate={{"x": x * 100}}
    transition={{"duration": 0.4, "easing": "ease-out"}}
    className="h-10 w-10 rounded-lg bg-blue-500"
/>

# later: set_x(1)  → the box slides 100px""",
            },
        ],
        prev_href="/animation-playground/get-started/psx-syntax",
        prev_label="PSX Syntax",
        next_href="/animation-playground/get-started/project-structure",
        next_label="Project Structure",
    )(props)
