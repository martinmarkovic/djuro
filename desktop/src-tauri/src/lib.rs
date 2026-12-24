// The desktop shell has no commands of its own: the page talks to the backend
// over HTTP, so the entry point only starts the Tauri application.

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .run(tauri::generate_context!())
    .expect("error while running tauri application");
}
