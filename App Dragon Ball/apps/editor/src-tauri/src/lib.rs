use serde::Serialize;
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::{Manager, RunEvent};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_updater::UpdaterExt;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x08000000;

struct ServerState {
    child: Mutex<Option<Child>>,
    port: Mutex<Option<u16>>,
    project_root: Mutex<Option<String>>,
}

impl ServerState {
    fn kill_server(&self) {
        if let Ok(mut guard) = self.child.lock() {
            if let Some(mut child) = guard.take() {
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct UpdateInfo {
    available: bool,
    current_version: String,
    version: Option<String>,
    body: Option<String>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct ServerStatus {
    running: bool,
    url: Option<String>,
    project_root: Option<String>,
}

fn find_free_port() -> Result<u16, String> {
    let listener = TcpListener::bind("127.0.0.1:0").map_err(|e| e.to_string())?;
    let port = listener.local_addr().map_err(|e| e.to_string())?.port();
    Ok(port)
}

fn is_valid_project_root(dir: &Path) -> bool {
    dir.join("db.js").is_file() && dir.join("db-adapter.js").is_file()
}

fn detect_project_root() -> Option<PathBuf> {
    let mut candidates: Vec<PathBuf> = Vec::new();
    if let Ok(cwd) = std::env::current_dir() {
        candidates.push(cwd);
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(p) = exe.parent() {
            candidates.push(p.to_path_buf());
        }
    }

    for base in candidates {
        let mut cur = Some(base.as_path());
        for _ in 0..7 {
            if let Some(dir) = cur {
                if is_valid_project_root(dir) {
                    return Some(dir.to_path_buf());
                }
                cur = dir.parent();
            } else {
                break;
            }
        }
    }
    None
}

fn resolve_backend_and_web(app: &tauri::AppHandle) -> Result<(PathBuf, PathBuf), String> {
    // 1) Recursos empacotados (produção)
    if let Ok(res_dir) = app.path().resource_dir() {
        let launcher = res_dir.join("backend").join("server_launcher.py");
        let web = res_dir.join("web");
        if launcher.is_file() {
            return Ok((launcher, web));
        }
    }
    // 2) Modo dev (rodando direto de src-tauri)
    if let Ok(cwd) = std::env::current_dir() {
        let dev_base = if cwd.ends_with("src-tauri") {
            cwd.parent().unwrap_or(&cwd).to_path_buf()
        } else {
            cwd
        };
        let launcher = dev_base.join("backend").join("server_launcher.py");
        let web = dev_base.join("web");
        if launcher.is_file() {
            return Ok((launcher, web));
        }
    }
    Err("Não foi possível localizar backend/server_launcher.py.".into())
}

fn spawn_python_server(
    launcher: &Path,
    project_root: &Path,
    web_dir: &Path,
    port: u16,
) -> Result<Child, String> {
    let python_bins = ["python", "py", "python3"];
    let mut last_err = String::new();

    for bin in python_bins {
        let mut cmd = Command::new(bin);
        if bin == "py" {
            cmd.arg("-3");
        }
        cmd.arg(launcher)
            .arg("--root")
            .arg(project_root)
            .arg("--web")
            .arg(web_dir)
            .arg("--port")
            .arg(port.to_string())
            .stdout(Stdio::null())
            .stderr(Stdio::null());

        #[cfg(target_os = "windows")]
        cmd.creation_flags(CREATE_NO_WINDOW);

        match cmd.spawn() {
            Ok(child) => return Ok(child),
            Err(e) => last_err = format!("{bin}: {e}"),
        }
    }

    Err(format!(
        "Python 3 não encontrado no sistema ({last_err}). Instale Python 3 para usar o Editor."
    ))
}

fn wait_until_listening(port: u16) -> bool {
    for _ in 0..50 {
        if std::net::TcpStream::connect(("127.0.0.1", port)).is_ok() {
            return true;
        }
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    false
}

#[tauri::command]
fn auto_start_editor(app: tauri::AppHandle) -> Result<ServerStatus, String> {
    if let Some(root) = detect_project_root() {
        return start_editor_for_path(app, root.to_string_lossy().to_string());
    }
    Ok(ServerStatus {
        running: false,
        url: None,
        project_root: None,
    })
}

#[tauri::command]
fn start_editor_for_path(app: tauri::AppHandle, path: String) -> Result<ServerStatus, String> {
    let root = PathBuf::from(&path);
    if !is_valid_project_root(&root) {
        return Err(
            "A pasta selecionada não contém 'db.js' e 'db-adapter.js'. Selecione a pasta raiz do Compêndio Z."
                .into(),
        );
    }

    let state = app.state::<ServerState>();
    state.kill_server();

    let (launcher, web_dir) = resolve_backend_and_web(&app)?;
    let port = find_free_port()?;
    let child = spawn_python_server(&launcher, &root, &web_dir, port)?;

    if !wait_until_listening(port) {
        let mut c = child;
        let _ = c.kill();
        return Err("O servidor local do Editor não respondeu a tempo.".into());
    }

    *state.child.lock().map_err(|e| e.to_string())? = Some(child);
    *state.port.lock().map_err(|e| e.to_string())? = Some(port);
    *state.project_root.lock().map_err(|e| e.to_string())? = Some(path.clone());

    Ok(ServerStatus {
        running: true,
        url: Some(format!("http://127.0.0.1:{port}/Editor.html")),
        project_root: Some(path),
    })
}

#[tauri::command]
async fn pick_project_folder(app: tauri::AppHandle) -> Result<Option<ServerStatus>, String> {
    let folder = app
        .dialog()
        .file()
        .set_title("Selecione a pasta raiz do Compêndio Z (onde fica db.js)")
        .blocking_pick_folder();

    let Some(file_path) = folder else {
        return Ok(None);
    };

    let path_str = file_path.to_string();
    let status = start_editor_for_path(app, path_str)?;
    Ok(Some(status))
}

#[tauri::command]
fn get_project_root(app: tauri::AppHandle) -> Option<String> {
    app.state::<ServerState>()
        .project_root
        .lock()
        .ok()
        .and_then(|g| g.clone())
}

#[tauri::command]
async fn check_for_updates(app: tauri::AppHandle) -> Result<UpdateInfo, String> {
    let current_version = app.package_info().version.to_string();
    let updater = app.updater().map_err(|e| e.to_string())?;
    match updater.check().await {
        Ok(Some(update)) => Ok(UpdateInfo {
            available: true,
            current_version,
            version: Some(update.version),
            body: update.body,
        }),
        Ok(None) => Ok(UpdateInfo {
            available: false,
            current_version,
            version: None,
            body: None,
        }),
        Err(e) => Err(e.to_string()),
    }
}

#[tauri::command]
async fn install_update(app: tauri::AppHandle) -> Result<(), String> {
    let updater = app.updater().map_err(|e| e.to_string())?;
    if let Some(update) = updater.check().await.map_err(|e| e.to_string())? {
        update
            .download_and_install(|_chunk, _total| {}, || {})
            .await
            .map_err(|e| e.to_string())?;
        app.restart();
    }
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .manage(ServerState {
            child: Mutex::new(None),
            port: Mutex::new(None),
            project_root: Mutex::new(None),
        })
        .plugin(tauri_plugin_updater::Builder::new().build())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![
            auto_start_editor,
            start_editor_for_path,
            pick_project_folder,
            get_project_root,
            check_for_updates,
            install_update
        ])
        .build(tauri::generate_context!())
        .expect("Erro ao construir o Compêndio Editor");

    app.run(|app_handle, event| {
        if let RunEvent::Exit = event {
            app_handle.state::<ServerState>().kill_server();
        }
    });
}
