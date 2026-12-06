"""Get Started — index."""

from nextpy.psx import component, Link


PAGES = [
    ("installation", "Installation", "Install NextPy and scaffold your first app."),
    ("first-animation", "Your First Animation", "A complete Motion component, end to end."),
    ("psx-syntax", "PSX Syntax", "JSX-style markup, expressions and Python logic in PSX."),
    ("state-and-events", "State & Events", "useState, event handlers and re-rendering."),
    ("project-structure", "Project Structure", "Where pages, components and actions live."),
    ("next-steps", "Next Steps", "From playground demos to production patterns."),
]


@component
def Page(props=None):
    return (
        <div class="mx-auto max-w-5xl px-6 py-16">
            <nav class="mb-6 flex items-center gap-2 text-sm text-zinc-500">
                <Link href="/animation-playground" className="hover:text-zinc-300">Playground</Link>
                <span class="text-zinc-700">/</span>
                <span class="font-medium text-zinc-200">Get Started</span>
            </nav>
            <header class="mb-10">
                <h1 class="text-2xl font-semibold tracking-tight text-white">Get Started</h1>
                <p class="mt-2 max-w-2xl text-[15px] leading-relaxed text-zinc-500">
                    From zero to your first animated NextPy page — install, syntax, state, structure.
                </p>
            </header>
            <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {for item in PAGES:
                    <Link href={f"/animation-playground/get-started/{item[0]}"}
                          className="group rounded-xl border border-zinc-800 bg-zinc-900/40 p-4 transition-colors hover:border-blue-500/40 hover:bg-zinc-900">
                        <h3 className="text-sm font-semibold text-zinc-200 group-hover:text-blue-400">{item[1]}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-zinc-500">{item[2]}</p>
                    </Link>
                }
            </div>
        </div>
    )
