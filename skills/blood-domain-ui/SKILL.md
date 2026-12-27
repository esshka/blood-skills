---
name: blood-domain-ui
description: "Use to build user interfaces in Blood: native desktop windows with the ui package, terminal apps with the tui package. Triggers: ui.app.run, ui.View, ui.Box, ui.kit, tui.run, tui.View, TestApp, FakeShell, GUI in Blood, TUI in Blood, window, widget, terminal app."
user-invocable: false
---

# UI Domain

> **Layer 3: Domain Constraints**

## Select

| Target | Package | Start |
|---|---|---|
| desktop window (macOS, Linux; Windows is experimental) | `ui`, `ui.app` | `ui.app.run` |
| terminal, full screen or inline | `tui` | `tui.run` |
| iOS, web | `ui` | `ui.App<Msg>` |
| one line of colour | none | `std.sys.Stdio` |

These APIs change fast. **Read `blood guide ui` for the installed version before you write UI code.**

---

## The loop

Both packages use the same loop:

```
state ──draw(state, view)──► screen
  ▲                            │ user acts
  └────on(state, message)◄─────┘
```

| Rule | Why |
|---|---|
| `draw` only reads the state | it can run at any time, many times |
| only the update function changes the state | one place to look for a bug |
| a message is a small `enum`, `@derive(Copy)` if it can be | easy to test |
| a key is stable for each item | focus, scroll and animation stay correct |

---

## Desktop

<!-- src: pkg/ui/app/guide_tests.blood -->
```blood
@derive(Copy, Eq) pub enum Msg { Flip }
@derive(Copy) pub struct Prefs { checked: bool = false }
fn draw(s: Prefs, mut v: ui.View<Msg>) {
    v.col("s", ui.Box { gap: 8.0 }) { mut v => ui.kit.switch(mut v, "s", "On", s.checked, Msg.Flip, .Dark) }
}
fn on(mut s: Prefs, move msg: Msg, mut _cmds: ui.Cmds<Msg>) { match move msg { Msg.Flip => s.checked = !s.checked } }
pub fn main() -> u8 { provide { ui.WindowHost } { ui.app.run("Prefs", 320.0, 200.0, Prefs {}, draw, on) } }
```

- `ui` contains native code. The `Dep` needs `allow_ffi: true` and one callback name. `blood pkg add ui` prints the lines.
- Look in `ui.kit` for a control before you draw one.
- Do not keep a `StyleId` from one frame to the next.

## Terminal

Draw into memory and look at the text. No terminal is necessary:

<!-- src: pkg/tui/harness_tests.blood -->
```blood
priv fn draw_demo(mut w: View<u32>) {
    w.col_keyed("root", width: .Fill, height: .Fill, gap: 1) { v =>
        v.text("Hello harness")
        v.button("ok", "OK", 0u32)
    }
}
```

(This file is inside `namespace tui`. In your package, write `tui.View<Msg>`.)

- Test with `tui.TestApp.new<Msg>(cols, rows)`: `app.draw { mut v => .. }`, `app.press(key, 0)`, `app.contains("text")`.
- **Text from outside goes through `v.text_untrusted`.** A file name can contain terminal control codes.
- `main` needs `ffi: Ffi {}` in `package.blood`, because the terminal host calls C.
- A first full program is in `pkg/tui/README.md` in the Blood repository.

---

## Different defaults

| | `ui.Box` | `tui.Box` |
|---|---|---|
| width | `.Fill` | `.Hug` |
| height | `.Hug` | `.Hug` |
| unit | points (`8.0`) | whole cells (`1`) |

This is the usual reason for "my layout is too narrow" after you move code between them.

---

## Tests

| Package | Tool |
|---|---|
| `ui` | `ui.FakeShell {}`, `ui.Window.headless(.Dark)` |
| `tui` | `tui.TestApp` |

Test the update function first. It is pure: state and message in, state out.

## Common Mistakes

| Mistake | Fix |
|---|---|
| file or network work in `draw` | send a message from a task, then update the state |
| `v.end(..)` by hand | use the block form: `v.col(..) { mut v => .. }` |
| list index as key while items move | the ID of the item |
| state kept in the view | one state struct |

## Trace ↓

`blood-m07-concurrency` (work in tasks) · `blood-m11-ecosystem` (grants) · `blood-ffi-checker` · `blood-testing`
