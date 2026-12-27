---
name: blood-domain-web
description: "Use to build HTTP servers and clients in Blood: http package, @derive(http.Api), routes, JSON, status codes, timeouts, shutdown, SQL behind an API. Triggers: web server in Blood, REST API, http.serve, http.Client, http.App, http.Status, handler, middleware, SSE, WebSocket."
user-invocable: false
---

# Web Domain

> **Layer 3: Domain Constraints**

## Tell the user first

- The `http` package and its TLS are pre-alpha. **TLS is not audited.** For anything public, put a proven reverse proxy in front, and let it do TLS.
- `http.serve` listens on `127.0.0.1` only.

---

## Constraints → Design

| Rule | Why | Blood |
|---|---|---|
| **input must never cause a trap** | one trap ends the whole server process, and each open request | `checked_*`, `get_view`, `parse_*`, `.check(..)` |
| each request has a limit | memory, slow clients | `max_body` settings, `with_timeout` |
| a handler must be short | the default server runs **all handlers on one thread** | send slow work to a worker (`BodyPlan.Worker`) |
| state must outlive one request | each call to the layer uses it, and workers can run on other threads | `Shared` + `Mutex` in a layer, or a database |
| keys from a request are hostile | slow lookups on purpose | `std.SecureMap` |
| errors have a status | clients must react | `impl http.Status for E` |
| stop without lost requests | deploys | `http.serve_on_signals` |

---

## Server shape

The API is a `service`. The derive makes the router and a client. A layer does the work.

This program is from the `http` README. We found no CI job that compiles README code, so run `blood check` on it.

<!-- src: pkg/http/README.md -->
```blood
@derive(http.Api)
service Notes {
    @http.get(path: "/notes")
    fn list() -> Vec<Note>

    @http.get(path: "/notes/{id}")
    fn get(id: u64) -> Note fails { std.NotFound }

    @http.post(path: "/notes", status: 201)
    @http.body(note)
    fn add(note: Note.Draft) -> Note
}

layer Notes.Memory: Notes {
    let notes: std.sync.Shared<std.sync.Mutex<Vec<Note>>> = std.sync.Shared.new_mutex<Vec<Note>>([])

    fn list() -> Vec<Note> { std.sync.Shared.with_mutex(notes, { ns => ns.clone() }) }

    fn get(id: u64) -> Note fails { std.NotFound } {
        let found = std.sync.Shared.with_mutex(notes, { ns => ns.find({ n => n.id == id }) })
        found ?? fail std.NotFound {}
    }

    fn add(note: Note.Draft) -> Note {
        std.sync.Shared.with_mutex(notes, { mut ns =>
            let made = Note { id: ns.len() + 1, text: note.text.clone() }
            ns.push(made.clone())
            made
        })
    }
}

pub fn main() fails { std.sys.IoError, http.RouteConflict } {
    provide { std.sys.Host, Notes.Memory, Notes.Http.App } {
        std.sys.Stdio.eprintln("http://localhost:8080/notes")
        http.serve(8080)?
    }
}
```

`Note` is `@derive(std.Json, Eq, Show) struct Note { id: u64, text: str }`.

## Test without a socket

<!-- src: pkg/http/README.md -->
```blood
test "a new note can be read back" {
    provide { Notes.Memory, Notes.Http.App, http.Call.Loopback } {
        let api = Notes.Http.Client { base: "http://local" }
        let made = api.add(Note.Draft { text: "milk" })?
        assert api.get(made.id)? == made
        assert api.list()?.len() == 1
    }
}
```

---

## Status codes

| Failure in a derived handler | Answer |
|---|---|
| `std.NotFound` | 404 |
| `std.Malformed`, `std.Overflow` | 400 |
| body is not the expected JSON | 422 |
| `std.sys.IoError` | 500 |
| your type | what `impl http.Status` returns |
| a trap | **no answer: the process exits with 101** |

---

## Client

- Say `needs { http.Client }`. `main` provides `http.Client.Host`; a test provides `http.Client.Stub(.empty())`.
- Set a limit on each request: `.with_timeout(..)` and `.with_max_response_bytes(..)`.
- `filter_status_ok()?` turns a status outside 200 to 299 into a failure.
- Retry with `execute_with_retry`. By default it repeats only idempotent methods.
- It refuses private addresses and plain `http://` unless you allow them. Keep that when a user supplies the URL.

---

## Common Mistakes

| Mistake | Effect | Fix |
|---|---|---|
| `items[i]` with `i` from the path | a user can stop the server | `items.get_view(i)` |
| slow work in a handler | all requests wait | keep it short, or use a worker |
| a `Shared` that nobody releases | refused: `linear_not_consumed` | keep it in a `let` step of the layer, which releases it |
| `http.ANY_ADDR` with no proxy | open to the network | only behind a proxy or in a container |
| test on a real port | slow, and it fails at random | `http.Call.Loopback` |

## Packages

`sql` (`sql.sqlite`, `sql.pg`) · `html` (escapes) · `log`, `metrics`, `otel` · `ratelimit` · `cache`. All run `blood pkg add http` first: it prints the `Dep` and `Grant` lines. → `blood-m11-ecosystem`

A full program that Blood's CI builds: `bench/everyday/todobackend` in the Blood repository.

## Trace ↓

`blood-m06-error-handling` (traps) · `blood-m07-concurrency` (state) · `blood-m12-lifecycle` (shutdown) · `blood-m13-domain-error` (retry)
