from nextpy.psx import interactive_component, useState


@interactive_component
def Counter(props=None):
    [count, setCount] = useState(0)

    return (
        <div class="text-center p-8">
            <h1 class="text-4xl font-bold">{count}</h1>
            <button
                type="button"
                onclick={lambda e: setCount(count + 1)}
                class="mt-4 px-6 py-2 bg-blue-500 text-white rounded-lg cursor-pointer
                select-none transform transition-all duration-150 ease-out hover:bg-blue-700 hover:scale-105 hover:shadow-md active:scale-95"
            >
                Increment
            </button>
            <button
                type="button"
                onclick={lambda e: setCount(0)}
                class="ml-4 mt-4 px-6 py-2 bg-red-500 text-white rounded-lg cursor-pointer
                select-none transform transition-all duration-150 ease-out hover:bg-red-700 hover:scale-105 hover:shadow-md active:scale-95"
            >
                Reset
            </button>
        </div>
    )


default = Counter
