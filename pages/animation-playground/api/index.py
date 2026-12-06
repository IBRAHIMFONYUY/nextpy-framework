"""API Reference — index."""

from nextpy.psx import component, Link


PAGES = [
    ("motion-props", "Motion Props", "initial, animate, exit, whileHover, whileTap and layout."),
    ("transition", "Transition", "duration, easing, delay, repeat and spring curves."),
    ("easings", "Easings", "Named curves and cubic-bezier presets."),
    ("gestures", "Gestures", "Pointer-driven whileHover and whileTap animations."),
    ("layout-flip", "Layout (FLIP)", "layout={True} animates elements to new positions."),
    ("animate-presence", "AnimatePresence", "Exit animations before elements leave the DOM."),
    ("dynamic-values", "Dynamic Values", "Animate targets driven by component state."),
]


@component
def Page(props=None):
    return (
        <div class="mx-auto max-w-5xl px-6 py-16">
            <nav class="mb-6 flex items-center gap-2 text-sm text-zinc-500">
                <Link href="/animation-playground" className="hover:text-zinc-300">Playground</Link>
                <span class="text-zinc-700">/</span>
                <span class="font-medium text-zinc-200">API Reference</span>
            </nav>
            <header class="mb-10">
                <h1 class="text-2xl font-semibold tracking-tight text-white">Motion API Reference</h1>
                <p class="mt-2 max-w-2xl text-[15px] leading-relaxed text-zinc-500">
                    Every prop <code class="font-mono text-[13px] text-zinc-400">Motion</code> and{" "}
                    <code class="font-mono text-[13px] text-zinc-400">AnimatePresence</code> accept — with live demos
                    and copy-paste PSX for each.
                </p>
            </header>
            <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {for item in PAGES:
                    <Link href={f"/animation-playground/api/{item[0]}"}
                          className="group rounded-xl border border-zinc-800 bg-zinc-900/40 p-4 transition-colors hover:border-blue-500/40 hover:bg-zinc-900">
                        <h3 className="text-sm font-semibold text-zinc-200 group-hover:text-blue-400">{item[1]}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-zinc-500">{item[2]}</p>
                    </Link>
                }
            </div>
        </div>
    )
