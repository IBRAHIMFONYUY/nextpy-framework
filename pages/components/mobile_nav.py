"""Mobile navigation — full-screen menu with active states.

Client-runtime-safe patterns only (verified in headless Chrome):
- ``show``/``path`` state (no underscores in state names)
- unrolled links (the runtime does not bind for-loop variables in
  nested expressions)
- active state via inline Python ternary in ``className``
  (attribute expressions handle string literals; ``{if}``
  conditionals do not)
- HTML-style SVG attributes inside ``{if}``/``{else}`` branches
- no helper-function calls in the template (not registered
  client-side)
"""

from nextpy.psx import (
    interactive_component,
    useState,
    useEffect,
    Link,
    Motion,
    AnimatePresence,
)




@interactive_component
def MobileNav(props=None):
    props = props or {}
    [show, set_show] = useState(False)
    # Start as "" so SSR string-binding doesn't match "/" in attributes;
    # the real path is synced on mount and on every client navigation.
    [path, set_path] = useState("")

   

    def setup():
        set_path(window.location.pathname)

        def on_nav():
            set_path(window.location.pathname)
            set_show(False)

        def on_key(e):
            if e.key == "Escape":
                set_show(False)

        document.addEventListener("nextpy:navigate", on_nav)
        document.addEventListener("keydown", on_key)

    useEffect(setup, [])

    def toggle(e):
        set_show(not show)

    def close(e):
        set_show(False)

    return (
        <div className="md:hidden">
            {/* Hamburger / close button */}
            <button
                type="button"
                onclick={toggle}
                aria-label="Toggle menu"
                aria-expanded={str(show).lower()}
                className="flex items-center justify-center w-10 h-10 text-gray-600 transition-colors rounded-full hover:text-black hover:bg-gray-100"
            >
                {if show:
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                {else:
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
                    </svg>
                }
            </button>

            <AnimatePresence>
                {if show:
                    <Motion
                        initial={{"opacity": 0}}
                        animate={{"opacity": 1}}
                        exit={{"opacity": 0}}
                        transition={{"duration": 0.2}}
                        className={"fixed inset-0 z-40 bg-[rgba(0,0,0,0.4)] backdrop-blur-sm"}
                        onclick={close}
                    />
                }
            </AnimatePresence>

            <AnimatePresence>
                {if show:
                    <Motion
                        initial={{"y": "-100%"}}
                        animate={{"y": 0}}
                        exit={{"y": "-100%"}}
                        transition={{"duration": 0.3, "easing": "cubic-bezier(0.32,0.72,0,1)"}}
                        className="fixed inset-x-0 top-0 z-50 border-b border-gray-200 bg-white shadow-2xl"
                    >
                        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
                            <span className="text-sm font-semibold text-gray-900">Menu</span>
                            <button
                                type="button"
                                onclick={close}
                                aria-label="Close menu"
                                className="flex items-center justify-center w-9 h-9 text-gray-500 transition-colors rounded-full hover:text-black hover:bg-gray-100"
                            >
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                                </svg>
                            </button>
                        </div>

                        <nav className="flex flex-col gap-1 p-4">
                            <Link href="/" onclick={close} className={"flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors " + ("bg-gray-100 text-black font-semibold" if path == "/" else "text-gray-600 hover:bg-gray-50 hover:text-black")}>
                                <span>Home</span>
                            </Link>
                            <Link href="/about" onclick={close} className={"flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors " + ("bg-gray-100 text-black font-semibold" if path == "/about" or path.startswith("/about/") else "text-gray-600 hover:bg-gray-50 hover:text-black")}>
                                <span>About</span>
                            </Link>
                            <Link href="/blog" onclick={close} className={"flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors " + ("bg-gray-100 text-black font-semibold" if path == "/blog" or path.startswith("/blog/") else "text-gray-600 hover:bg-gray-50 hover:text-black")}>
                                <span>Blogs</span>
                            </Link>
                            <Link href="/community" onclick={close} className={"flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors " + ("bg-gray-100 text-black font-semibold" if path == "/community" or path.startswith("/community/") else "text-gray-600 hover:bg-gray-50 hover:text-black")}>
                                <span>Community</span>
                            </Link>
                            <Link href="/documentation" onclick={close} className={"flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors " + ("bg-gray-100 text-black font-semibold" if path == "/documentation" or path.startswith("/documentation/") else "text-gray-600 hover:bg-gray-50 hover:text-black")}>
                                <span>Documentation</span>
                            </Link>
                        </nav>

                        <div className="p-4 pt-2 border-t border-gray-100">
                            <Link
                                href="/contact"
                                onclick={close}
                                className="flex items-center justify-center w-full px-4 py-3 text-sm font-medium text-white transition-colors bg-black rounded-full hover:bg-gray-800"
                            >
                                Book a Demo
                            </Link>
                        </div>
                    </Motion>
                }
            </AnimatePresence>
        </div>
    )
