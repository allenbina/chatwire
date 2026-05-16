// Chatwire desktop app — wraps the web UI at localhost:8723.
//
// System tray: "C" icon. Left-click opens the window, right-click shows Quit.
// The web UI (bridge + web server) must be running separately via launchd
// agents — this app is just the native window wrapper.
//
// Build: cargo tauri build
// Dev:   cargo tauri dev   (requires chatwire web server running)

#![cfg_attr(
    all(not(debug_assertions), target_os = "macos"),
    windows_subsystem = "windows"
)]

use tauri::{
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    Manager,
};

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            // Build tray menu: just Quit
            let quit = MenuItem::with_id(app, "quit", "Quit Chatwire", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&quit])?;

            // Build system tray
            TrayIconBuilder::new()
                .menu(&menu)
                .tooltip("Chatwire")
                .on_menu_event(|app, event| {
                    if event.id.as_ref() == "quit" {
                        app.exit(0);
                    }
                })
                .on_tray_icon_event(|tray, event| {
                    // Left-click: show/focus the main window
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        if let Some(window) = tray.app_handle().get_webview_window("main") {
                            let _ = window.show();
                            let _ = window.set_focus();
                        }
                    }
                })
                .build(app)?;

            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Chatwire");
}
