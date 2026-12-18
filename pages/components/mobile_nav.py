"""Mobile navigation — full-screen menu with active states.

Rendered via ``interactive_component`` so ``useState``/``useEffect``
hooks drive the open/close state and the current-path highlighting.
The overlay animates with ``Motion`` + ``AnimatePresence``.
"""

from nextpy.psx import (
    interactive_component,
    useState,
    useEffect,
    Link,
    Motion,
    AnimatePresence,
)

LINKS = [
    ("/", "Home"),
    ("/about", "About"),
    ("/blog", "Blogs"),
    ("/community", "Community"),
    ("/documentation", "Documentation"),
]


@interactive_component
def MobileNav(props=None):
    props = props or {}
    [open_, set_open] = useState(False)
    # SSR has no `window` — start at "/" and sync the real path on mount.
    [path, set_path] = useState("/")

    def setup():
        set_path(window.location.pathname)

        def on_nav():
            set_path(window.location.pathname)
            set_open(False)

        def on_key(e):
            if e.key == "Escape":
                set_open(False)

        document.addEventListener("nextpy:navigate", on_nav)
        document.addEventListener("keydown", on_key)

        def cleanup():
            document.removeEventListener("nextpy:navigate", on_nav)
            document.removeEventListener("keydown", on_key)

        return cleanup

    useEffect(setup, [])

    def lock_scroll():
        if open_:
            document.body.style.overflow = "hidden"
        else:
            document.body.style.overflow = ""

        def cleanup():
            document.body.style.overflow = ""

        return cleanup

    useEffect(lock_scroll, [open_])

    def toggle(e):
        set_open(not open_)

    def close(e):
        set_open(False)

    def is_active(href):
        if href == "/":
            return path == "/"
        return path == href or path.startswith(href + "/")

    def link_class(href):
        base = "flex items-center justify-between rounded-xl px-4 py-3.5 text-[15px] font-medium transition-colors"
        if is_active(href):
            return base + " bg-gray-100 text-black font-semibold"
        return base + " text-gray-600 hover:bg-gray-50 hover:text-black"

    return (
        <div className="md:hidden">
            {/* Hamburger / close button */}
            <button
                type="button"
                onclick={toggle}
                aria-label="Toggle menu"
                aria-expanded={str(open_).lower()}
                className="flex items-center justify-center w-10 h-10 text-gray-600 transition-colors rounded-full hover:text-black hover:bg-gray-100"
            >
                {if open_:
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                {else:
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                    </svg>
                }
            </button>

            <AnimatePresence>
                {if open_:
                    <Motion
                        initial={{"opacity": 0}}
                        animate={{"opacity": 1}}
                        exit={{"opacity": 0}}
                        transition={{"duration": 0.2}}
                        className="fixed inset-0 z-40 bg-[rgba(0,0,0,0.4)] backdrop-blur-sm"
                        onclick={close}
                    />
                }
            </AnimatePresence>

            <AnimatePresence>
                {if open_:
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
                                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                                </svg>
                            </button>
                        </div>

                        <nav className="flex flex-col gap-1 p-4">
                            {for item in LINKS:
                                <Link
                                    href={item[0]}
                                    onclick={close}
                                    className={link_class(item[0])}
                                >
                                    <span>{item[1]}</span>
                                    {if is_active(item[0]):
                                        <span className="h-1.5 w-1.5 rounded-full bg-black" />
                                    }
                                </Link>
                            }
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
 