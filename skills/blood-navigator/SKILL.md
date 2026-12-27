---
name: blood-navigator
description: "Use to find and change code in a Blood project: where is a symbol defined, who calls it, what implements a trait, package dependencies, project map, rename or replace a symbol everywhere. Triggers: go to definition, find references, call graph, impact of a change, rename in Blood, blood map, blood show, blood rewrite."
argument-hint: "<symbol or question>"
---

# Blood Navigator

The compiler answers these questions. It resolves names, so it is better than a text search.

## Find

| Question | Command |
|---|---|
| What is in this project? | `blood map` |
| What is in this file or namespace? | `blood map src/cart.blood --sig`, `blood map 'shop.*' --sig` |
| Outline with docs | `blood map src --outline --docs` |
| Where is it, and what does it look like? | `blood show shop.cart.Line` |
| Only the signature | `blood show --sig shop.cart.Line.total` |
| The code after derives | `blood show --expanded shop.cart.Status` |
| **Who calls it?** | `blood show --callers shop.cart.Line.total` |
| Who uses the type? | `blood show --callers --kind types shop.cart.Line` |
| What implements the trait? | `blood show --callers --kind impls http.Status` |
| Package dependencies | `blood map --deps`, `blood pkg why NAME` |
| Large or central code | `blood map --hotspots` |
| Code that nobody reaches | `blood lint --dead` |
| Functions in `std` or a package | `blood map --sig 'std.text.*'` |

Use the full dotted name. There are no imports, so the full name is also what you see in the code.

`blood lsp` gives errors, hover, go to definition, symbols and folding. It has **no** rename, completion or find-references yet. Use the commands above.

If `blood` is not installed, use a text search on the full dotted name. Then say that short names inside the same namespace can be missing.

---

## Before you change a public item

1. `blood show --callers NAME`
2. Name the callers to the user if the change breaks them.
3. `blood map --deps`: does another package use it?

---

## Rename or replace everywhere

For one or two places, edit by hand. For many, write a rule file:

```text
Migration { rules: [
  .Rename { from: "shop.cart.Line", to: "shop.cart.Item" }
  .Replace { pattern: r#"cart.old($x)"#, to: r#"cart.new($x)"# }
] }
```

```sh
blood rewrite rules.blood            # preview
blood rewrite rules.blood --apply    # needs a clean Git tree
blood test && blood check && blood lint
```

- `.Rename` can miss `x.method()` calls. Look at the preview, then run `blood check`.
- It works on Linux and macOS only.
- `blood rewrite --list` shows the ready-made passes, for example `leading-dot` and `explicit-visibility`.
- Do not run `flip-visibility`. It is reserved.

## Move code

- To move a function to another file of the **same namespace**, move the text. Callers do not change.
- `priv fn Type.method` works only in its own file. Move its callers too, or make it a free `priv fn`.
- To move it to **another namespace**, each caller must change its path. In the same package it can still read `priv` fields of the old namespace, but it cannot write them, build the struct or destructure it.

## Extract a function

1. What the block only reads → a plain parameter.
2. What it changes → `mut`. What it uses up → `move`.
3. What it raises and needs → copy to `fails` and `needs`.
4. A `return` or `break` inside the block → return an `Option` or an `enum`.

---

## Report format

```
shop.cart.Line.total   src/cart.blood:12
  callers (3): shop.order.price  src/order.blood:40
               …
  tests: "a line total"  src/cart_tests.blood:8
```

## Related

`blood-m15-anti-pattern` (what to change) · `blood-coding-guidelines` (new names) · `blood-learner` (version migrations)
