from nextpy.psx import component, Link, psx, interactive_component, use_clipboard, useState
import html


@interactive_component
def EnhancedCodeBlock(props=None):
    """Enhanced code block component for displaying code snippets"""
    props = props or {}
    [copy, copied] = use_clipboard()
    snippet = props.get("snippet", props.get("code", ""))
    if isinstance(snippet, str):
        snippet = snippet.replace('_RAW_CODE:', '')
        snippet = snippet.replace('&#10;', '\n')
        snippet = snippet.replace('\\n', '\n')

    lang = props.get("lang", "python")
    filename = props.get("filename", None)

    # Pre-compute values to avoid html module in browser
    lang_display = str(lang).upper()
    code_class = f"language-{lang} font-mono block whitespace-pre"

    filename_html = ''
    if filename:
        filename_html = (
            '<span class="text-xs font-mono font-medium text-zinc-300/90 select-none tracking-tight truncate max-w-[280px] inline-block align-bottom">'
            + str(filename) + '</span>'
        )

    def copy_to_clipboard_handler():
        copy(snippet)


    return psx(f"""
        <div class="my-6 overflow-hidden rounded-2xl border border-zinc-800/70 bg-[#0a0a0c] font-sans shadow-[0_8px_30px_rgb(0,0,0,0.35)] antialiased group ring-1 ring-white/[0.03]">
            <div class="flex items-center justify-between pl-4 pr-3 py-2.5 border-b border-zinc-800/60 bg-gradient-to-b from-zinc-900/70 to-zinc-900/30 select-none">
                <div class="flex items-center gap-3.5 min-w-0">
                    <div class="flex items-center gap-1.5 shrink-0" aria-hidden="true">
                        <span class="w-3 h-3 rounded-full bg-[#ff5f57] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                        <span class="w-3 h-3 rounded-full bg-[#febc2e] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                        <span class="w-3 h-3 rounded-full bg-[#28c840] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                    </div>
                    <div class="flex items-center gap-2.5 min-w-0">
                        {filename_html}
                        <span class="shrink-0 px-1.5 py-0.5 text-[10px] font-mono font-semibold tracking-wider text-zinc-500 uppercase bg-zinc-900/80 rounded-md border border-zinc-800/80">
                            {lang_display}
                        </span>
                    </div>
                </div>
                <button
                    class="shrink-0 ml-3 inline-flex items-center gap-1.5 px-2.5 py-1 text-[11px] font-medium text-zinc-400 hover:text-zinc-100 bg-zinc-900/60 hover:bg-zinc-800/70 border border-zinc-800/70 hover:border-zinc-700 rounded-lg transition-all duration-150"
                    onclick="copy_to_clipboard_handler"
                >
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"/></svg>
                    <span class="cb-label">{{"Copied!" if copied else "Copy"}}</span>
                </button>
            </div>
            <code class="block p-5 overflow-x-auto text-[13px] leading-[1.7] text-zinc-200 scrollbar-thin bg-[#0a0a0c] selection:bg-blue-500/25 selection:text-blue-100 {code_class}">{{snippet}}</code>
        </div>
    """)


@interactive_component
def LiveExamples(props=None):
    """Live Python application examples with tab switching and interactive previews"""
    props = props or {}
    [active_tab, set_active_tab] = useState("chatbot")
    [count, setCount]=useState(0)
    [messages, set_messages] = useState([
        ["user", "What is NextPy?"],
        ["bot", "NextPy is a Python-first full-stack framework for building reactive web apps with zero JavaScript."],
    ])
    [input_value, set_input_value] = useState("")

    

    chatbot_code = '''from nextpy.psx import component, useState, psx

@component
def Chatbot(props=None):
    props = props or {}
    [messages, set_messages] = useState([
        ("user", "What is NextPy?"),
        ("bot", "A Python-first full-stack framework."),
    ])
    [input_value, set_input_value] = useState("")

    def send_message():
        if input_value.strip():
            set_messages(messages + [("user", input_value), ("bot", "NextPy handles the rest!")])
            set_input_value("")

    def clear_chat():
        set_messages([])

    return (
        <div class="flex flex-col h-full">
            <button onclick={clear_chat}>Clear</button>
            <div class="flex-1 overflow-y-auto">
                {for msg in messages:
                    <div class={"self-end" if msg[0] == "user" else "self-start"}>
                        {msg[1]}
                    </div>
                }
            </div>
            <form onsubmit={send_message}>
                <input value={input_value} oninput={set_input_value} placeholder="Ask me anything" />
                <button type="submit">Send</button>
            </form>
        </div>
    )'''

    forms_code = '''from nextpy.psx import component, useState, psx

@component
def ContactForm():
    [name, set_name] = useState("")
    [email, set_email] = useState("")
    [submitted, set_submitted] = useState(False)

    def handle_submit():
        set_submitted(True)

    return psx("""
        <form onsubmit={handle_submit}>
            <input value={name} oninput={set_name} placeholder="Name" />
            <input value={email} oninput={set_email} placeholder="Email" />
            <button type="submit">Submit</button>
            {if submitted:
                <p>Thanks, {name}!</p>
            }
        </form>
    """)'''

    image_gen_code = '''from nextpy.psx import component, useState, psx

@component
def ImageGenerator():
    [prompt, set_prompt] = useState("")
    [image_url, set_image_url] = useState("")

    def generate():
        # Call your AI image API here
        set_image_url("https://example.com/generated.png")

    return psx("""
        <div>
            <input value={prompt} oninput={set_prompt} placeholder="Describe an image..." />
            <button onclick={generate}>Generate</button>
            {if image_url:
                <img src={image_url} alt="Generated" />
            }
        </div>
    """)'''

    charts_code = '''from nextpy.psx import component, useState, psx

@component
def Dashboard():
    [data, set_data] = useState([10, 25, 18, 32, 28])

    def refresh():
        set_data([15, 30, 22, 35, 40])

    return (
        <div>
            <button onclick={refresh}>Refresh Data</button>
            <div class="chart">
                {for value in data:
                    <div style={"height: " + str(value) + "px"} />
                }
            </div>
        </div>
    )'''

    custom_code = '''from nextpy.psx import component, useState, psx

@component
def CustomApp(props=None):
    props or {}
    [counter, set_count] = useState(0)

    def increment():
        set_count(counter + 1)

    return (
        <div>
            <h1>Count: {counter}</h1>
            <button onclick={increment}>Increment</button>
        </div>
    )'''

    # Tab definitions
    tabs = [
        ("forms", "Forms"),
        ("chatbot", "Chatbot"),
        ("image_gen", "Image Gen"),
        ("charts", "Charts"),
        ("custom", "Custom"),
    ]

    # Code snippets per tab
    code_snippets = {
        "forms": forms_code,
        "chatbot": chatbot_code,
        "image_gen": image_gen_code,
        "charts": charts_code,
        "custom": custom_code,
    }

    def select_tab(tab_name):
        set_active_tab(tab_name)

    def handle_send_message():
        if input_value.strip():
            new_messages = messages + [["user", input_value], ["bot", "NextPy handles the rest!"]]
            set_messages(new_messages)
            set_input_value("")

    def handle_clear_chat():
        set_messages([])

    def handle_input_change(e):
        set_input_value(e.target.value)

    # Current code snippet — derived ternary chain (client-resolvable) so the
    # code panel updates live on every tab switch.  The snippet variables are
    # constant strings registered as derived expressions, so the browser can
    # resolve them by name.
    current_code = (
        chatbot_code if active_tab == "chatbot"
        else forms_code if active_tab == "forms"
        else image_gen_code if active_tab == "image_gen"
        else charts_code if active_tab == "charts"
        else custom_code
    )

    # Named tab handlers for PSX event binding
    def handle_select_forms(): set_active_tab("forms")
    def handle_select_chatbot_tab(): set_active_tab("chatbot")
    def handle_select_image_gen(): set_active_tab("image_gen")
    def handle_select_charts(): set_active_tab("charts")
    def handle_select_custom(): set_active_tab("custom")

    # Derived values for tab styling — same sliding-pill pattern as
    # pages/examples.py: a shared base string plus a per-tab state suffix,
    # all expressed as client-resolvable derived variables.
    forms_active = active_tab == "forms"
    chatbot_active = active_tab == "chatbot"
    image_gen_active = active_tab == "image_gen"
    charts_active = active_tab == "charts"
    custom_active = active_tab == "custom"

    # Same pattern as pages/examples.py: one full class string per state,
    # bound through unquoted psx expressions (class={forms_tab_class}) so the
    # client re-evaluates the derived expression on every active_tab change.
    # NOTE: full literals (no shared base var / f-string holes) — the client
    # evaluator cannot resolve f-string holes that reference string variables.
    forms_tab_class = (
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover: sm:px-4 sm:text-sm bg-black text-white shadow-sm"
        if forms_active else
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover:bg-gray-200 sm:px-4 sm:text-sm text-gray-600 hover:text-gray-900"
    )
    chatbot_tab_class = (
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover: sm:px-4 sm:text-sm bg-black text-white shadow-sm"
        if chatbot_active else
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover:bg-gray-200 sm:px-4 sm:text-sm text-gray-600 hover:text-gray-900"
    )
    image_gen_tab_class = (
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover: sm:px-4 sm:text-sm bg-black text-white shadow-sm"
        if image_gen_active else
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover:bg-gray-200 sm:px-4 sm:text-sm text-gray-600 hover:text-gray-900"
    )
    charts_tab_class = (
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover: sm:px-4 sm:text-sm bg-black text-white shadow-sm"
        if charts_active else
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover:bg-gray-200 sm:px-4 sm:text-sm text-gray-600 hover:text-gray-900"
    )
    custom_tab_class = (
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover: sm:px-4 sm:text-sm bg-black text-white shadow-sm"
        if custom_active else
        "relative z-10 inline-flex items-center justify-center rounded-lg "
        "text-xs font-medium transition-all duration-200 px-2 py-2 cursor-pointer "
        "hover:bg-gray-200 sm:px-4 sm:text-sm text-gray-600 hover:text-gray-900"
    )

    tab_pill_class = (
        "absolute top-1 bottom-1 left-[4px] w-[calc(20%_-_7.2px)] bg-black rounded-lg shadow-sm transition-all duration-300 ease-out pointer-events-none"
        if active_tab == "forms"
        else "absolute top-1 bottom-1 left-[calc(20%_+_4.8px)] w-[calc(20%_-_7.2px)] bg-black rounded-lg shadow-sm transition-all duration-300 ease-out pointer-events-none"
        if active_tab == "chatbot"
        else "absolute top-1 bottom-1 left-[calc(40%_+_5.6px)] w-[calc(20%_-_7.2px)] bg-black rounded-lg shadow-sm transition-all duration-300 ease-out pointer-events-none"
        if active_tab == "image_gen"
        else "absolute top-1 bottom-1 left-[calc(60%_+_6.4px)] w-[calc(20%_-_7.2px)] bg-black rounded-lg shadow-sm transition-all duration-300 ease-out pointer-events-none"
        if active_tab == "charts"
        else "absolute top-1 bottom-1 left-[calc(80%_+_7.2px)] w-[calc(20%_-_7.2px)] bg-black rounded-lg shadow-sm transition-all duration-300 ease-out pointer-events-none"
    )

    return psx(f"""
        <section aria-label="Live Python application examples" class="w-full bg-white py-2">
            <div class="editorial-container mx-auto w-full max-w-[73.5rem] px-6 pb-12 sm:pb-16">
                <p class="mb-5 text-center text-sm text-gray-500">Try a live app. Read the Python.</p>
                <div class="relative flex w-full min-w-0 flex-col">
                    <div class="relative flex min-h-0 flex-col overflow-hidden rounded-2xl border border-gray-200 bg-white lg:h-[36rem]">
                        <div class="flex w-full justify-center border-b border-gray-200 bg-white px-3 py-3 sm:px-5 overflow-x-auto">
                            <div aria-label="Choose a Python application example" class="relative grid w-full max-w-full min-w-[340px] grid-cols-5 gap-1 rounded-lg bg-gray-100 p-1" role="group">
                                <div class={{tab_pill_class}}></div>
                                <button type="button" aria-pressed="{str(forms_active).lower()}" onclick="handle_select_forms" class={{forms_tab_class}}>Forms</button>
                                <button type="button" aria-pressed="{str(chatbot_active).lower()}" onclick="handle_select_chatbot_tab" class={{chatbot_tab_class}}>Chatbot</button>
                                <button type="button" aria-pressed="{str(image_gen_active).lower()}" onclick="handle_select_image_gen" class={{image_gen_tab_class}}>Image Gen</button>
                                <button type="button" aria-pressed="{str(charts_active).lower()}" onclick="handle_select_charts" class={{charts_tab_class}}>Charts</button>
                                <button type="button" aria-pressed="{str(custom_active).lower()}" onclick="handle_select_custom" class={{custom_tab_class}}>Custom</button>
                            </div>
                        </div>

                        <div class="relative flex min-h-0 flex-1 flex-col overflow-hidden lg:flex-row">
                            <div class="flex min-h-0 w-full items-center justify-center overflow-y-auto bg-gray-50 p-4 sm:p-8 lg:w-1/2 lg:border-r lg:border-gray-200 lg:p-10">
                                <div class="flex flex-col gap-4 p-6 rounded-xl bg-white w-full h-full min-h-0 max-h-[30rem] shadow-sm border border-gray-200 overflow-y-auto">
                                    {{if active_tab == "chatbot":
                                        <div class="flex flex-col h-full min-h-0">
                                            <div class="flex flex-row justify-end w-full mb-4 shrink-0">
                                                <button onclick="handle_clear_chat" class="inline-flex items-center justify-center whitespace-nowrap text-sm font-medium transition-colors cursor-pointer box-border px-2 h-8 rounded-md gap-2 bg-gray-100 hover:bg-gray-200 shrink-0">
                                                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M19.5 5.5L18.8803 15.5251C18.7219 18.0864 18.6428 19.3671 18.0008 20.2879C17.6833 20.7431 17.2747 21.1273 16.8007 21.416C15.8421 22 14.559 22 11.9927 22C9.42312 22 8.1383 22 7.17905 21.4149C6.7048 21.1257 6.296 20.7408 5.97868 20.2848C5.33688 19.3626 5.25945 18.0801 5.10461 15.5152L4.5 5.5" stroke-linecap="round" stroke-linejoin="round"></path><path d="M3 5.5H21M16.0557 5.5L15.3731 4.09173C14.9196 3.15626 14.6928 2.68852 14.3017 2.39681C14.215 2.3321 14.1231 2.27454 14.027 2.2247C13.5939 2 13.0741 2 12.0345 2C10.9688 2 10.436 2 9.99568 2.23412C9.8981 2.28601 9.80498 2.3459 9.71729 2.41317C9.32164 2.7167 9.10063 3.20155 8.65861 4.17126L8.05292 5.5" stroke-linecap="round" stroke-linejoin="round"></path><path d="M9.5 16.5L9.5 10.5" stroke-linecap="round" stroke-linejoin="round"></path><path d="M14.5 16.5L14.5 10.5" stroke-linecap="round" stroke-linejoin="round"></path></svg>
                                                </button>
                                            </div>
                                            <div class="flex flex-1 min-h-0 w-full overscroll-contain">
                                                <div class="flex flex-col gap-2 w-full min-h-0">
                                                    {{for msg in messages:
                                                        <div class={{"rounded-[10px] px-3 py-2 border max-w-[80%] " + ("bg-gray-100 border-gray-200 ml-[20%] self-end" if msg[0] == "user" else "bg-blue-50 border-blue-200 mr-[20%] self-start")}}>
                                                            <p class="text-sm leading-6 font-medium text-gray-900">{{msg[1]}}</p>
                                                        </div>
                                                    }}
                                                </div>
                                            </div>
                                            <form onsubmit="handle_send_message" class="flex flex-row gap-2 w-full items-center mt-4 shrink-0">
                                                <div class="flex-1 min-w-0">
                                                    <input value={{input_value}} oninput="handle_input_change" placeholder="Ask me anything" class="outline-none bg-transparent text-gray-900 placeholder:text-gray-400 text-sm leading-normal w-full px-2.5 h-9 rounded-md border border-gray-300 focus-within:border-blue-500" type="text" />
                                                </div>
                                                <button class="inline-flex items-center justify-center whitespace-nowrap text-sm font-medium transition-colors cursor-pointer box-border px-2.5 h-9 rounded-md gap-2 bg-gray-900 hover:bg-gray-800 text-white shrink-0" type="submit">
                                                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M17.9998 15C17.9998 15 13.5809 9.00001 11.9998 9C10.4187 8.99999 5.99985 15 5.99985 15" stroke-linecap="round" stroke-linejoin="round"></path></svg>
                                                </button>
                                            </form>
                                        </div>
                                    }}
                                    {{if active_tab == "forms":
                                        <div class="flex flex-col gap-4 p-6">
                                            <h3 class="text-lg font-semibold text-gray-900">Contact Form</h3>
                                            <div class="flex flex-col gap-3">
                                                <input placeholder="Name" class="px-3 py-2 border border-gray-300 rounded-md text-sm" type="text" />
                                                <input placeholder="Email" class="px-3 py-2 border border-gray-300 rounded-md text-sm" type="email" />
                                                <textarea placeholder="Message" class="px-3 py-2 border border-gray-300 rounded-md text-sm h-24"></textarea>
                                                <button class="px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700">Submit</button>
                                            </div>
                                        </div>
                                    }}
                                    {{if active_tab == "image_gen":
                                        <div class="flex flex-col gap-4 p-6 items-center justify-center h-full">
                                            <div class="w-32 h-32 bg-gradient-to-br from-purple-400 to-pink-400 rounded-lg flex items-center justify-center">
                                                <span class="text-white text-4xl">🎨</span>
                                            </div>
                                            <input placeholder="Describe an image..." class="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" type="text" />
                                            <button class="px-4 py-2 bg-purple-600 text-white rounded-md text-sm font-medium hover:bg-purple-700">Generate</button>
                                        </div>
                                    }}
                                    {{if active_tab == "charts":
                                        <div class="flex flex-col gap-4 p-6">
                                            <h3 class="text-lg font-semibold text-gray-900">Dashboard</h3>
                                            <div class="flex items-end gap-2 h-32">
                                                <div class="flex-1 bg-blue-500 rounded-t" style="height: 40%"></div>
                                                <div class="flex-1 bg-blue-500 rounded-t" style="height: 65%"></div>
                                                <div class="flex-1 bg-blue-500 rounded-t" style="height: 50%"></div>
                                                <div class="flex-1 bg-blue-500 rounded-t" style="height: 80%"></div>
                                                <div class="flex-1 bg-blue-500 rounded-t" style="height: 60%"></div>
                                            </div>
                                            <button class="px-4 py-2 bg-gray-200 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-300">Refresh</button>
                                        </div>
                                    }}
                                    {{if active_tab == "custom":
                                        <div class="flex flex-col gap-4 p-6 items-center justify-center h-full">
                                            <h1 class="text-4xl font-bold text-gray-900">{{count}}</h1>
                                            <button onclick={{lambda e: setCount(count + 1)}} class="px-6 py-3 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700">Increment</button>
                                        </div>
                                    }}
                                </div>
                            </div>

                            <div aria-label="Python source for the selected example" class="focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring group/code relative flex h-80 min-h-0 w-full overflow-auto border-t border-gray-200 bg-white lg:h-auto lg:w-1/2 lg:border-t-0 scroll-mask-y scroll-mask-x [scrollbar-width:thin] [scrollbar-color:var(--border-strong)_transparent]" role="region" tabindex="0">
                                <div class="my-6 overflow-auto rounded-2xl border border-zinc-800/70 bg-[#0a0a0c] font-sans shadow-[0_8px_30px_rgb(0,0,0,0.35)] antialiased group ring-1 ring-white/[0.03]">
                                    <div class="flex items-center justify-between pl-4 pr-3 py-2.5 border-b border-zinc-800/60 bg-gradient-to-b from-zinc-900/70 to-zinc-900/30 select-none">
                                        <div class="flex items-center gap-3.5 min-w-0">
                                            <div class="flex items-center gap-1.5 shrink-0" aria-hidden="true">
                                                <span class="w-3 h-3 rounded-full bg-[#ff5f57] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                                                <span class="w-3 h-3 rounded-full bg-[#febc2e] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                                                <span class="w-3 h-3 rounded-full bg-[#28c840] shadow-[inset_0_0_0_0.5px_rgba(0,0,0,0.3)]"></span>
                                            </div>
                                            <div class="flex items-center gap-2.5 min-w-0">
                                                <span class="text-xs font-mono font-medium text-zinc-300/90 select-none tracking-tight truncate max-w-[280px] inline-block align-bottom">example.py</span>
                                                <span class="shrink-0 px-1.5 py-0.5 text-[10px] font-mono font-semibold tracking-wider text-zinc-500 uppercase bg-zinc-900/80 rounded-md border border-zinc-800/80">PYTHON</span>
                                            </div>
                                        </div>
                                    </div>
                                    <code data-live-code class="block p-5 overflow-x-auto text-[13px] leading-[1.7] text-zinc-200 scrollbar-thin bg-[#0a0a0c] selection:bg-blue-500/25 selection:text-blue-100 language-python font-mono whitespace-pre">{{current_code}}</code>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <p class="mt-4 text-center text-xs leading-5 text-gray-400">Run the examples in an initialized NextPy project. Other examples show patterns for integrations and external services.</p>
            </div>
        </section>
    """)


@interactive_component
def Page(props=None):
    props = props or {}
    [copy, copied] = use_clipboard()
    title = props.get("title", "NextPy - The Python Framework")

    description = props.get(
        "description",
        "NextPy is a Python-first full-stack framework. Build reactive interfaces, "
        "render pages on the server, and power your entire application with Python."
    )

    counter_code = (
        "from nextpy.psx import component, useState\n\n"
        "@component\n"
        "def Counter(props=None):\n"
        "    [count, set_count] = useState(0)\n\n"
        "    def increment():\n"
        "        set_count(count + 1)\n\n"
        "    return (\n"
        "        <div>\n"
        "            <h1>{count}</h1>\n"
        "            <button onclick={increment}>\n"
        "                Increment\n"
        "            </button>\n"
        "        </div>\n"
        "    )"
    )

    def copy_install_command_handler():
        copy('pip install nextpy-framework')


    return (
        <div class="font-sans antialiased text-gray-900 bg-white">

            {/* Hero */}
            <section class="relative flex flex-col items-center justify-center min-h-[90vh] px-4 py-32 mx-auto text-center sm:px-6 lg:px-8 bg-white bg-[linear-gradient(to_right,gray-100_1px,transparent_1px),linear-gradient(to_bottom,#f3f4f6_1px,transparent_1px)] bg-[size:24px_24px] overflow-hidden">
    
                
                {/* Content Wrapper (keeps all text and buttons cleanly above the grid) */}
                <div class="relative z-10 flex flex-col items-center w-full">
                    {/* Headline */}
                    <h1 class="text-5xl font-medium tracking-tight text-gray-950 sm:text-6xl lg:text-7xl leading-[1.1] max-w-4xl mx-auto">
                        Write Python.<br />
                        Build the modern web.
                    </h1>

                    {/* Subtitle */}
                    <p class="max-w-2xl mx-auto mt-8 text-lg leading-relaxed text-gray-500 sm:text-xl">
                        The full-stack Python framework for reactive interfaces and server-rendered apps. Build your frontend, backend, and APIs in one language - no JavaScript required.

                    </p>

                    {/* Action Buttons */}
                    <div class="flex flex-col items-center justify-center w-full gap-4 mt-12 sm:flex-row sm:w-auto">
                        <Link 
                            href="/documentation" 
                            className="group w-full sm:w-auto px-8 py-3.5 text-sm font-medium text-white transition-all duration-200 ease-in-out bg-black rounded-lg hover:shadow-lg flex items-center justify-center gap-2"
                        >
                            Get Started 
                            <svg className="w-4 h-4 transition-transform duration-200 ease-in-out group-hover:translate-x-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                            </svg>
                        </Link>

                        <Link 
                            href="/documentation" 
                            className="w-full sm:w-auto px-8 py-3.5 text-sm font-medium text-gray-800 transition-all duration-200 ease-in-out bg-white border border-gray-200 rounded-lg shadow-sm hover:bg-gray-50 hover:-translate-y-0.5 hover:shadow-md"
                        >
                            Explore Docs
                        </Link>
                    </div>

                    {/* Functional Copy Terminal Snippet */}
                    <div class="flex items-center justify-center mt-16">
                        <button
                            type="button"
                            onclick={copy_install_command_handler}
                            class="group inline-flex items-center gap-2.5 px-4 py-2.5 font-mono text-sm text-gray-500 transition-all duration-200 bg-gray-50/90 backdrop-blur-xs border border-gray-200 rounded-lg hover:bg-gray-100 hover:text-gray-900 hover:border-gray-300"
                            title="Copy to clipboard"
                        >
                            <svg class="w-4 h-4 text-gray-400 transition-colors group-hover:text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                            </svg>
                            <span class="transition-colors copy-text">{"Copied!" if copied else "$ pip install nextpy-framework"}</span>
                        </button>
                    </div>

                    {/* Footer Text */}
                    <p class="mt-16 text-sm text-gray-400">
                        Built with NextPy · Python UI · A single Python-first development experience
                    </p>
                </div>
            </section>

            {/* Live Examples */}
            
                <LiveExamples />
            

            {/* Capabilities */}
            <section class="py-24 bg-gray-50">
                <div class="px-6 mx-auto max-w-7xl lg:px-8">
                    <div class="max-w-2xl mx-auto lg:text-center">
                        <p class="text-sm font-semibold tracking-wider text-blue-600 uppercase">Everything included</p>
                        <h2 class="mt-3 text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">One framework, every layer</h2>
                        <p class="mt-4 text-lg text-gray-600">NextPy covers rendering, reactivity, data and deployment — so you can focus on product, not plumbing.</p>
                    </div>

                    <div class="grid max-w-6xl grid-cols-1 gap-6 mx-auto mt-16 sm:grid-cols-2 lg:grid-cols-3">
                        <Link href="/documentation/concepts/rendering" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Rendering</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">SSR, SSG and supported revalidation — pick per page with getServerSideProps, getStaticProps and getStaticPaths.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation/concepts/psx-internals" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-indigo-500 to-indigo-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 22.5 12 13.5H3.75z" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Reactive UI</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">Build interactive interfaces with PSX — useState, useEffect and useRef with fine-grained DOM updates.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation/getting-started/layouts-pages" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-violet-500 to-violet-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Routing</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">Organize applications using file-based routing — drop a .py file in pages/ and it's a route.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation/reference/server-actions" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-purple-500 to-purple-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M17.25 6.75L22.5 12l-5.25 5.25m-10.5 0L1.5 12l5.25-5.25m7.5-3l-4.5 16.5" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Server Actions</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">Connect frontend interactions to Python logic — callServerAction with built-in loading and error state.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation/howto/api" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-pink-500 to-pink-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M20.25 6.375c0 2.278-3.694 4.125-8.25 4.125S3.75 8.653 3.75 6.375m16.5 0c0-2.278-3.694-4.125-8.25-4.125S3.75 4.097 3.75 6.375m16.5 0v11.25c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125V6.375m16.5 3.75c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125m16.5 0v3.75m-16.5-3.75v3.75m16.5 0v3.75C20.25 16.153 16.556 18 12 18s-8.25-1.847-8.25-4.125v-3.75m16.5 0c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">API Development</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">Build application endpoints in Python — REST APIs under pages/api plus streaming for real-time.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation/howto/database" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-rose-500 to-rose-600 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M20.25 6.375c0 2.278-3.694 4.125-8.25 4.125S3.75 8.653 3.75 6.375m16.5 0c0-2.278-3.694-4.125-8.25-4.125S3.75 4.097 3.75 6.375m16.5 0v11.25c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125V6.375m16.5 3.75c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125m16.5 0v3.75m-16.5-3.75v3.75m16.5 0v3.75C20.25 16.153 16.556 18 12 18s-8.25-1.847-8.25-4.125v-3.75m16.5 0c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Data & Auth</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">SQLAlchemy models, sessions, and protected routes built in — write queries in Python, render results in PSX.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>

                        <Link href="/documentation" className="group block p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-xl">
                            <div class="flex items-center justify-center w-12 h-12 text-white shadow-lg bg-gradient-to-br from-blue-500 to-cyan-500 rounded-xl">
                                <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor">
                                    <path stroke-linecap="round" stroke-linejoin="round" d="M17.25 6.75L22.5 12l-5.25 5.25m-10.5 0L1.5 12l5.25-5.25m7.5-3l-4.5 16.5" />
                                </svg>
                            </div>
                            <h3 class="mt-6 text-lg font-bold text-gray-900">Developer Experience</h3>
                            <p class="mt-2 text-sm leading-6 text-gray-600">CLI, debugging and development tooling — fast iteration with hot reload and error overlays.</p>
                            <span class="inline-block mt-4 text-sm font-semibold text-blue-600 group-hover:text-blue-700">Learn more →</span>
                        </Link>
                    </div>
                </div>
            </section>

            {/* How it works */}
            <section class="py-24 bg-white">
                <div class="px-6 mx-auto max-w-7xl lg:px-8">
                    <div class="grid items-center grid-cols-1 gap-12 lg:grid-cols-2 lg:gap-20">
                        <div>
                            <p class="text-sm font-semibold tracking-wider text-blue-600 uppercase">How it works</p>
                            <h2 class="mt-3 text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">One language. Your entire application.</h2>
                            <p class="mt-4 text-lg text-gray-600">NextPy isn't just a backend framework with HTML templates. It's a complete Python-first development experience.</p>

                            <div class="mt-8 space-y-4">
                                <div class="flex items-start gap-4">
                                    <div class="flex items-center justify-center flex-shrink-0 w-8 h-8 font-bold text-white bg-blue-600 rounded-full">1</div>
                                    <div>
                                        <h3 class="text-lg font-semibold text-gray-900">Write components in Python</h3>
                                        <p class="text-sm text-gray-600">Use PSX markup to create reactive UI components with useState, useEffect and useRef.</p>
                                    </div>
                                </div>
                                <div class="flex items-start gap-4">
                                    <div class="flex items-center justify-center flex-shrink-0 w-8 h-8 font-bold text-white bg-blue-600 rounded-full">2</div>
                                    <div>
                                        <h3 class="text-lg font-semibold text-gray-900">Define routes and layouts</h3>
                                        <p class="text-sm text-gray-600">File-based routing with dynamic segments, layouts and nested pages.</p>
                                    </div>
                                </div>
                                <div class="flex items-start gap-4">
                                    <div class="flex items-center justify-center flex-shrink-0 w-8 h-8 font-bold text-white bg-blue-600 rounded-full">3</div>
                                    <div>
                                        <h3 class="text-lg font-semibold text-gray-900">Fetch and manage data</h3>
                                        <p class="text-sm text-gray-600">getServerSideProps, getStaticProps and SQLAlchemy for data fetching and ORM.</p>
                                    </div>
                                </div>
                                <div class="flex items-start gap-4">
                                    <div class="flex items-center justify-center flex-shrink-0 w-8 h-8 font-bold text-white bg-blue-600 rounded-full">4</div>
                                    <div>
                                        <h3 class="text-lg font-semibold text-gray-900">Render and hydrate</h3>
                                        <p class="text-sm text-gray-600">SSR, SSG and ISR with selective hydration for optimal performance.</p>
                                    </div>
                                </div>
                                <div class="flex items-start gap-4">
                                    <div class="flex items-center justify-center flex-shrink-0 w-8 h-8 font-bold text-white bg-blue-600 rounded-full">5</div>
                                    <div>
                                        <h3 class="text-lg font-semibold text-gray-900">Build and deploy</h3>
                                        <p class="text-sm text-gray-600">nextpy build produces production-ready output for any platform.</p>
                                    </div>
                                </div>
                            </div>

                            <a href="/documentation/tutorials/first-app" className="inline-flex items-center mt-8 text-sm font-semibold text-blue-600 hover:text-blue-700" data-nextpy-link="true" data-nextpy-prefetch="true">Follow the first-app tutorial →</a>
                        </div>

                        <div class="relative">
                            <EnhancedCodeBlock
                                snippet={counter_code}
                                lang="Python"
                                filename="pages/counter.py"
                            />
                        </div>
                    </div>
                </div>
            </section>

            {/* Real Applications */}
            <section class="py-24 border-gray-200 bg-gray-50 border-y">
                <div class="px-6 mx-auto max-w-7xl lg:px-8">
                    <div class="max-w-2xl mx-auto lg:text-center">
                        <p class="text-sm font-semibold tracking-wider text-blue-600 uppercase">Built for real applications</p>
                        <h2 class="mt-3 text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">Production-ready by design</h2>
                        <p class="mt-4 text-lg text-gray-600">NextPy powers real applications — from SaaS dashboards to AI apps and real-time systems.</p>
                    </div>

                    <div class="grid max-w-5xl grid-cols-1 gap-6 mx-auto mt-16 sm:grid-cols-2 lg:grid-cols-3">
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">SaaS Dashboards</h3>
                            <p class="mt-2 text-sm text-gray-600">Build data-rich dashboards with SQLAlchemy, server actions and reactive components.</p>
                        </div>
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">AI Applications</h3>
                            <p class="mt-2 text-sm text-gray-600">Streaming responses, API routes and server-side logic for AI-powered features.</p>
                        </div>
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">Blogs & Publishing</h3>
                            <p class="mt-2 text-sm text-gray-600">SSG and ISR for fast, SEO-friendly content sites with markdown support.</p>
                        </div>
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">Business Systems</h3>
                            <p class="mt-2 text-sm text-gray-600">CRUD applications with authentication, database ORM and file-based routing.</p>
                        </div>
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">Real-time Apps</h3>
                            <p class="mt-2 text-sm text-gray-600">WebSocket support and streaming for live updates and collaborative features.</p>
                        </div>
                        <div class="p-8 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg">
                            <h3 class="text-lg font-bold text-gray-900">E-commerce</h3>
                            <p class="mt-2 text-sm text-gray-600">Product catalogs, checkout flows and inventory management in Python.</p>
                        </div>
                    </div>
                </div>
            </section>

            {/* Developer Experience */}
            <section class="py-24 bg-white">
                <div class="px-6 mx-auto max-w-7xl lg:px-8">
                    <div class="grid items-center grid-cols-1 gap-12 lg:grid-cols-2 lg:gap-20">
                        <div>
                            <p class="text-sm font-semibold tracking-wider text-blue-600 uppercase">Developer Experience</p>
                            <h2 class="mt-3 text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">Get started in seconds</h2>
                            <p class="mt-4 text-lg text-gray-600">Install NextPy and start building immediately. No JavaScript toolchain required.</p>

                            <div class="p-6 mt-8 font-mono text-sm bg-gray-900 border border-gray-800">
                                <div class="flex items-center justify-between mb-4">
                                    <span class="text-gray-500"># Install</span>
                                    <button class="text-xs text-blue-400 hover:text-blue-300">Copy</button>
                                </div>
                                <p class="text-gray-300"><span class="text-blue-400">$</span> pip install nextpy-framework</p>
                                <div class="flex items-center justify-between mt-4 mb-4">
                                    <span class="text-gray-500"># Create project</span>
                                    <button class="text-xs text-blue-400 hover:text-blue-300">Copy</button>
                                </div>
                                <p class="text-gray-300"><span class="text-blue-400">$</span> nextpy create my-app</p>
                                <div class="flex items-center justify-between mt-4 mb-4">
                                    <span class="text-gray-500"># Run dev server</span>
                                    <button class="text-xs text-blue-400 hover:text-blue-300">Copy</button>
                                </div>
                                <p class="text-gray-300"><span class="text-blue-400">$</span> cd my-app && nextpy dev</p>
                            </div>

                            <p class="mt-4 text-sm text-gray-500">From zero to a running full-stack app in under a minute.</p>
                        </div>

                        <div class="overflow-hidden bg-white border border-gray-200 shadow-2xl">
                            <div class="flex items-center gap-2 px-5 py-3 border-b border-gray-200 bg-gray-50">
                                <span class="w-2.5 h-2.5 bg-red-400"></span>
                                <span class="w-2.5 h-2.5 bg-yellow-400"></span>
                                <span class="w-2.5 h-2.5 bg-green-400"></span>
                                <span class="ml-3 font-mono text-xs text-gray-500">terminal</span>
                            </div>
                            <div class="p-6 space-y-3 font-mono text-sm bg-gray-900">
                                <p class="text-gray-400"># Create a new NextPy project</p>
                                <p class="text-blue-400">$ nextpy create my-app</p>
                                <p class="text-gray-600">✓ Project created successfully</p>
                                <p class="text-blue-400">$ cd my-app && nextpy dev</p>
                                <p class="text-gray-600">✓ Server running at http://localhost:8000</p>
                                <p class="mt-4 text-gray-400"># Hot reload enabled — changes apply instantly</p>
                                <p class="text-blue-400">$ nextpy build</p>
                                <p class="text-gray-600">✓ Production build complete</p>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* Ecosystem */}
            <section class="py-24 border-gray-200 bg-gray-50 border-y">
                <div class="px-6 mx-auto max-w-7xl lg:px-8">
                    <div class="max-w-2xl mx-auto lg:text-center">
                        <p class="text-sm font-semibold tracking-wider text-blue-600 uppercase">Ecosystem & Community</p>
                        <h2 class="mt-3 text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">Built in the open</h2>
                        <p class="mt-4 text-lg text-gray-600">NextPy is open source and community-driven. Contribute, learn, and build together.</p>
                    </div>

                    <div class="grid max-w-4xl grid-cols-1 gap-6 mx-auto mt-16 sm:grid-cols-2 lg:grid-cols-4">
                        <a href="https://github.com/RAHIMSTUDIOS/nextpy-framework" target="_blank" className="group block p-6 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg text-center">
                            <h3 class="text-lg font-bold text-gray-900">GitHub</h3>
                            <p class="mt-2 text-sm text-gray-600">Source code, issues and pull requests.</p>
                        </a>
                        <Link href="/documentation" className="group block p-6 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg text-center">
                            <h3 class="text-lg font-bold text-gray-900">Documentation</h3>
                            <p class="mt-2 text-sm text-gray-600">Tutorials, guides and API reference.</p>
                        </Link>
                        <Link href="/examples" className="group block p-6 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg text-center">
                            <h3 class="text-lg font-bold text-gray-900">Examples</h3>
                            <p class="mt-2 text-sm text-gray-600">Interactive demos and code samples.</p>
                        </Link>
                        <a href="https://github.com/RAHIMSTUDIOS/nextpy-framework/discussions" target="_blank" className="group block p-6 transition-all bg-white border border-gray-200 hover:border-blue-300 hover:shadow-lg text-center">
                            <h3 class="text-lg font-bold text-gray-900">Community</h3>
                            <p class="mt-2 text-sm text-gray-600">Discussions and support.</p>
                        </a>
                    </div>
                </div>
            </section>

            {/* Final CTA */}
            <section class="py-32 bg-gradient-to-b from-blue-50 to-white">
                <div class="max-w-4xl px-6 mx-auto text-center lg:px-8">
                    <h2 class="text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl lg:text-6xl">
                        The web is evolving.<br />
                        <span class="text-blue-600">Build it with Python.</span>
                    </h2>
                    <p class="mt-6 text-lg text-gray-600">Start building your next application with NextPy today.</p>
                    <div class="flex flex-wrap items-center justify-center gap-4 mt-10">
                        <Link href="/documentation" className="bg-blue-600 px-8 py-4 text-base font-semibold text-white transition-colors hover:bg-blue-700 shadow-lg shadow-blue-600/30">
                            Get Started →
                        </Link>
                        <a href="https://github.com/RAHIMSTUDIOS/nextpy-framework" target="_blank" className="border border-gray-300 bg-white px-8 py-4 text-base font-semibold text-gray-700 transition-colors hover:bg-gray-50">
                            Explore GitHub
                        </a>
                    </div>
                </div>
            </section>

        </div>
    )


