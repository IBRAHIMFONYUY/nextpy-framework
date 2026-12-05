<div align="center">

<img src="./public/images/icon.png" alt="NextPy Logo" width="120"/>



# NextPy Framework

### The Full-Stack Python Framework

![PyPI](https://img.shields.io/pypi/v/nextpy-framework)
![Python](https://img.shields.io/pypi/pyversions/nextpy-framework)
![License](https://img.shields.io/github/license/RahimStudios/nextpy-framework)
![Stars](https://img.shields.io/github/stars/RahimStudios/nextpy-framework)
![Status](https://img.shields.io/badge/status-production--ready-brightgreen)
![Version](https://img.shields.io/badge/version-5.3.2-blue)



Build modern web applications using Python, PSX, file-based routing, server-side rendering, static generation, React-style hooks, and integrated AI development tools.

**NextPy v5 is production-grade**: SSR/SSG/ISR rendering, streaming SSR, selective hydration, server actions, built-in authentication, admin panel, ORM, background tasks, WebSocket real-time, middleware, plugins, security hardening, and a fully documented API — all in a single Python package with no Node.js toolchain required.

[Documentation](https://nextpy.dev) •
[Examples](https://nextpy.dev/examples) •
[Discord](https://discord.gg/nextpy) •
[GitHub Discussions](https://github.com/RahimStudios/nextpy/discussions)

</div




---

## Getting Started

NextPy is a Python-first full-stack framework inspired by the developer experience of Next.js while introducing powerful innovations such as:

* PSX (Python Syntax Extension) — JSX-style components written in pure Python
* File-based routing with layouts, loading, error, and not-found boundaries
* Server-side rendering (SSR), static generation (SSG), incremental static regeneration (ISR), and streaming SSR
* Selective hydration with fine-grained signals and `requestAnimationFrame` batching
* React-style hooks in Python (useState, useEffect, useReducer, useRef, useContext + Provider, and 15+ custom hooks)
* Server Actions for type-safe client→server calls
* Built-in authentication (JWT + sessions), role guards, and password hashing
* Auto-generated admin panel for SQLAlchemy models
* ORM with models, sessions, pagination, and query helpers
* Background task queues with retries
* WebSocket real-time channels and server-driven state sync
* Middleware stack: CSRF origin checks, rate limiting, caching, security headers
* Plugin system for the compilation pipeline
* Production CLI: `nextpy dev`, `build`, `start`, `export`, `deploy`, `createsuperuser`, `routes`
* Modern CLI tooling
* Enterprise-ready architecture

### Installation

```bash
pip install nextpy-framework
```

### Create a Project

```bash
nextpy create my-app
cd my-app
nextpy dev
```

Visit:

```text
http://localhost:8000
```

### Deploy Anywhere

Every project created with `nextpy create` ships with deployment targets built in — no extra setup:

* **Vercel (serverless, full-stack)** — pages, API routes, server actions, and auth run as a standard FastAPI function. Set `DATABASE_URL` to hosted Postgres and deploy from Git.
* **Docker / containers** — a ready-made `Dockerfile` + `.dockerignore` for Railway, Render, Fly.io, ECS, or any container host.
* **Static export** — `nextpy export` emits the `out/` directory for CDN hosting (SSG pages only).
* **VPS / bare server** — `nextpy start` behind Nginx or Caddy.

For projects created before deployment support was added, run `nextpy deploy vercel` inside the project to generate the Vercel entry point (`api/index.py`), `Dockerfile`, and `DEPLOYMENT.md` with step-by-step instructions.

---

## Why NextPy?

### Python First

Build full-stack applications without switching languages.

### PSX

Write component-based user interfaces using NextPy's Python Syntax Extension.


---

## Example psx 

```python
from nextpy.psx import interactive_component, useState

@interactive_component
def Home(props=None):
    [count, setCount] = useState(0)

    def handle_increment(e):
        setCount(count + 1)

    return (
        <div>
            <h1>Welcome to NextPy</h1>
            <button onclick={handle_increment}>
                Count: {count}
            </button>
        </div>
    )

default = Home
```


### Full-Stack by Default

* Frontend with PSX components and selective hydration
* Backend with FastAPI
* Server Actions for client-server communication
* API Routes with automatic routing (`/api` prefix + file-based routes)
* Database Integration with SQLAlchemy ORM
* State Synchronization with WebSocket support
* Authentication & Authorization (JWT, sessions, role guards)
* Real-time updates via channels and state sync
* Auto-generated admin CRUD panel
* Background jobs, caching, rate limiting, and security middleware
* Everything in one framework

---

## Production Readiness

NextPy v5 is built for production deployments:

- **Rendering**: SSR, SSG, ISR with stale-while-revalidate, streaming SSR, and SPA fragment navigation
- **Security**: automatic security headers (CSP, X-Frame-Options, Referrer-Policy), CSRF origin validation, rate limiting, input sanitization, and debug-gated error pages
- **Reliability**: bounded caches, connection cleanup, graceful websocket disconnects, and startup warnings for default secrets
- **Operations**: `nextpy build`/`start`/`export`/`deploy`, ASGI entry point (`main:app`), health endpoints, and environment-based configuration
- **Deployment**: Vercel serverless (FastAPI preset), Docker containers, static export, and VPS — deployment files scaffolded by `nextpy create` and `nextpy deploy vercel`
- **Quality**: 110-test suite covering routing, rendering, hydration, server actions, websockets, and utilities

See the [deployment guide](http://localhost:5000/documentation/howto/deployment) and [middleware guide](http://localhost:5000/documentation/howto/middleware-guide) for production details.



## Documentation

Full documentation ships with the framework — run `nextpy dev` and visit `/documentation`, or browse the source at `pages/documentation/`:

* Tutorials — first app, todo app, blog, AI chat, dashboard
* Getting Started — installation, project structure, layouts/pages, linking, data fetching, error handling, styling, route handlers
* How-to Guides — auth, database, API, state, forms, background tasks, real-time, admin panel, middleware, plugins, streaming, debugging, testing, deployment
* Core Concepts — architecture, PSX internals, routing engine, rendering, state model, compilation, security, comparisons
* API Reference — CLI, config, components, PSX API, hooks, events, server actions, auth, state sync, utils, security, caching

---

## Community

The NextPy community can be found on GitHub Discussions where you can ask questions, share projects, suggest features, and connect with other developers.

* GitHub Discussions
* Discord Community
* X (Twitter)
* YouTube

Please read and follow our Code of Conduct when participating in community spaces.

---

## Contributing

Contributions are welcome and greatly appreciated.

Before contributing, please read:

* Contribution Guidelines
* Code of Conduct

- Go through this to know exactly what each file does https://github.com/RahimStudios/nextpy-framework/blob/main/.nextpy_framework/nextpy/docs/COMPLETE_FILE_DOCUMENTATION.md 

- Go through this to see all what is implemented fully, partially and what is not, so it can guide you on anywhere to start 
https://github.com/RahimStudios/nextpy-framework/blob/main/.nextpy_framework/nextpy/docs/FRAMEWORK_ANALYSIS.md

Good first issues are available for new contributors looking to get involved.

---

## Security

If you discover a security vulnerability, please do not create a public issue.

Instead, contact:

[security@rahimstudios.com](mailto:security@rahimstudios.com)

We will investigate and respond as quickly as possible.

---

## License

Licensed under the MIT License.

---

<div align="center">

### Built with ❤️ by RahimStudios

The future of AI-native Python development.

</div>
