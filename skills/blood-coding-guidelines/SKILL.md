---
name: blood-coding-guidelines
description: "Use for Blood style and naming: pub/priv, function and type names, as_/to_/into_/from_, get/get_view, Options/Config/Error, file and package layout, doc comments, blood lint, blood-lint.json. Triggers: name this in Blood, Blood style, visibility, folder structure, lexicon."
user-invocable: false
---

# Blood Coding Guidelines

These are the rules that are easy to get wrong. Full text: `blood guide style`, `blood guide naming`.

## Visibility

**A bare item is public today, and it will become private later.** So always say what you mean:

- `pub` on each item and struct field that other files use.
- `priv` on everything else.
- `priv fn helper` is visible to other files of the same package and namespace by its short name.
- `priv fn Type.method` is visible **only in its own file**.

## Names

The path is the first word. Do not repeat it.

| Write | Not |
|---|---|
| `csv.parse_row` | `csv.parse_csv_row` |
| `sql.Error` | `sql.SqlError`, `SqlErr` |
| `service Fs` | `service FsService` |
| `layer Fs.Memory` | `layer MemoryFsLayer` |
| `Order.Draft`, `Order.Kind` (belongs to one type) | `OrderDraft`, `OrderKind` |
| `OrderId` (a typed ID stays one word) | `Order.Id` |
| `Options`, `Config`, `Context` | `Opts`, `Cfg`, `Ctx` |
| `timeout()` | `get_timeout()` |

`fails` and `needs` already tell the reader about errors and I/O. Do not add `try_`, `_async`, `io_` or `_exn`.

| Kind | Case |
|---|---|
| types, variants, traits, services | `UpperCamel` |
| functions, fields, files | `snake_case` |
| constants | `SCREAMING_SNAKE_CASE` |
| app folders and app packages | `kebab-case` |
| test files | `*_tests.blood` |

## The verb tells the ownership

| Prefix | Promise |
|---|---|
| `as_*` | borrows, returns a view, no allocation |
| `to_*` | borrows, returns an owned value |
| `into_*` | consumes, reuses the storage |
| `from_*` | constructs, may declare `fails` |
| `with_*` | returns a configured value |
| `try_*` | tries now, never waits, never grows |

| Verb | Promise |
|---|---|
| `Vec`: `remove` / `swap_remove` | keeps the order / fills the gap with the last item |
| `Map`, `Set`: `remove` / `shift_remove` | **can change the order** / keeps the order |
| `take` / `pop` / `clear` | empties a slot / removes the end / keeps the capacity |
| `close` / `release` / `finish` | ends I/O / drops the last handle / returns the product |

## Values

- Let the slot give the type: `x + 1`, not `x + 1u64`. Give one cue where nothing fixes it: `let i: u64 = 0`.
- Use `[]`, `Map.new()`, `.Some(x)`, `'\n'`, `x += 1`.
- One statement on each line. No `;` at the end.
- Use a comprehension for a simple collect: `[e.name.clone() for e in entries if e.ok]`.
- Per-call choices go in an `Options` struct with defaults. A call can then label them: `list("ab", offset: 5)`.

## Files

- One concept in one file. Three or more `x_*` files become a folder `x/`.
- No `util`, `common`, `misc` or `helpers`.
- A subfolder keeps the namespace of its parent, unless it has its own `package.blood`.
- Make a new package only at a real boundary: host access, C code, an optional dependency, an architecture, or a format, codec or driver.
- Tests go next to the code: `foo.blood`, `foo_tests.blood`.

## Comments

- `///` above a definition: only what the signature cannot say (unit, range, order, who closes it).
- `//` inside a body: why, not what.
- A test title is a sentence: `test "a failed save keeps the original note"`.

## Tools

`blood lint` checks. There is no format command. Put `{"lexicon": true}` in `blood-lint.json` to check names in your own code too.

## Related

`blood-m15-anti-pattern` (review list) · `blood-m09-domain` (where things go) · `blood-m04-zero-cost` (derives)
