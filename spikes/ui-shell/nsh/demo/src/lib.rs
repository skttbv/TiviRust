//! D-pad focus probe for the TiviRust UI-shell spike (AG-001 / ADR-0002).
//!
//! A minimal Rust-only Native Shell (NSH) app: no TSX, no QuickJS, no WebView.
//! It draws ordinary Android views through NSH's Android backend and checks
//! three things on a device:
//!
//! 1. an arrow / D-pad key moves focus into the app and between buttons;
//! 2. the focused button is visibly marked (focus-visible style);
//! 3. Enter / D-pad centre presses the focused button and updates state.
//!
//! Written from the public NSH Rust documentation and the `nsh init
//! --template rust` skeleton only.

use nsh_base::{button, theme};
use nsh_core::element::desktop::window as app_window;
use nsh_core::prelude::*;

/// The app's UI set (`nsh.json` `"rust"`): what a TSX entry may import from
/// `dpad-probe/native`.
#[native_module("dpad-probe/native")]
fn native(registry: &mut Registry) {
    registry.register::<App>();
}

/// Root component: a title, a status line and four focusable buttons.
#[component]
pub fn App() -> impl IntoElement {
    let presses = signal(0_u32);
    let last = signal(0_usize);
    let labels = ["A1", "A2", "B1", "B2"];

    let button_for = move |label: &'static str, index: usize| {
        button()
            .focusable(true)
            .on_press(move || {
                presses.update(|value| *value += 1);
                last.set(index);
            })
            .px_6()
            .py_3()
            .rounded(px(10.0))
            .border_2()
            .border_color(move || theme().border)
            .bg(move || theme().primary)
            // Keyboard focus (a D-pad or arrow key moved it here): invert
            // the fill so the focused button is obvious on a screenshot.
            .focus_visible(move |s| s.bg(move || theme().ring))
            .child(
                text(label)
                    .text_size(px(22.0))
                    .text_color(move || theme().primary_foreground),
            )
    };

    let content = move || {
        view()
            .flex_1()
            .bg(move || theme().background)
            .text_color(move || theme().foreground)
            .p_safe_area()
            .items_center()
            .justify_center()
            .gap_4()
            .child(
                text("NSH D-pad probe")
                    .text_size(px(28.0))
                    .text_color(move || theme().foreground),
            )
            .child(
                text("Arrow keys / D-pad: move focus. Enter / OK: press.")
                    .text_size(px(16.0))
                    .text_color(move || theme().foreground),
            )
            .child(
                text(move || {
                    format!(
                        "Presses: {}  ·  Last: {}",
                        presses.get(),
                        labels[last.get()]
                    )
                })
                .text_size(px(20.0))
                .text_color(move || theme().foreground),
            )
            .child(
                view()
                    .flex_row()
                    .gap_4()
                    .child(button_for("A1", 0))
                    .child(button_for("A2", 1)),
            )
            .child(
                view()
                    .flex_row()
                    .gap_4()
                    .child(button_for("B1", 2))
                    .child(button_for("B2", 3)),
            )
    };

    // One declaration everywhere: off the desktops `window()` shows its
    // content in the app's one surface.
    app_window().id("main").content(content)
}
