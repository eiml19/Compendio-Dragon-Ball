(function () {
  if (!window.__TAURI__ || !window.__TAURI__.core) return;
  const invoke = window.__TAURI__.core.invoke;

  // 1) Botão "Pasta do Projeto" na topbar do Editor (#ed-top)
  async function attachFolderButton() {
    const topbar = document.getElementById('ed-top');
    if (!topbar || document.getElementById('cz-pick-folder')) return;

    const btn = document.createElement('button');
    btn.id = 'cz-pick-folder';
    btn.className = 'ed-btn';
    btn.title = 'Trocar pasta raiz do Compêndio Z';
    btn.textContent = 'Pasta...';

    try {
      const curRoot = await invoke('get_project_root');
      if (curRoot) {
        const shortName = curRoot.split(/[\\/]/).filter(Boolean).pop() || curRoot;
        btn.title = `Pasta aberta: ${curRoot} (clique para trocar)`;
        btn.textContent = `📁 ${shortName}`;
      }
    } catch (_) {}

    btn.onclick = async () => {
      try {
        const res = await invoke('pick_project_folder');
        if (res && res.running && res.url) {
          window.location.replace(res.url);
        }
      } catch (e) {
        alert('Erro ao abrir pasta: ' + e);
      }
    };

    const spacer = topbar.querySelector('.spacer');
    if (spacer) {
      topbar.insertBefore(btn, spacer);
    } else {
      topbar.appendChild(btn);
    }
  }

  // 2) Banner de Auto-Updater (GitHub Releases)
  function showUpdateBanner(info) {
    if (document.getElementById('cz-updater-banner')) return;
    const bar = document.createElement('div');
    bar.id = 'cz-updater-banner';
    bar.style.cssText = [
      'position:fixed', 'bottom:16px', 'right:16px', 'z-index:99999',
      'background:#1a1a1a', 'color:#e0e0e0', 'border:1px solid #F85B1A',
      'border-radius:8px', 'padding:12px 16px', 'max-width:340px',
      'box-shadow:0 10px 30px rgba(0,0,0,0.65)', 'font-family:Inter,sans-serif',
      'font-size:12.5px', 'display:flex', 'flex-direction:column', 'gap:8px'
    ].join(';');

    bar.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <strong style="color:#F85B1A;">Editor v${info.version} disponível</strong>
        <button id="cz-upd-close" style="background:none;border:none;color:#888;cursor:pointer;font-size:16px;line-height:1;">&times;</button>
      </div>
      <div style="color:#bbb;font-size:12px;">Versão atual: v${info.currentVersion}. Salve suas alterações antes de atualizar.</div>
      <div style="display:flex;gap:8px;justify-content:flex-end;">
        <button id="cz-upd-later" style="background:#262626;border:1px solid #3a3a3a;color:#ccc;padding:6px 10px;border-radius:5px;cursor:pointer;font-size:11.5px;">Depois</button>
        <button id="cz-upd-now" style="background:#F85B1A;border:1px solid #F85B1A;color:#fff;padding:6px 12px;border-radius:5px;cursor:pointer;font-weight:600;font-size:11.5px;">Atualizar agora</button>
      </div>
    `;

    document.body.appendChild(bar);
    const dismiss = () => bar.remove();
    bar.querySelector('#cz-upd-close').onclick = dismiss;
    bar.querySelector('#cz-upd-later').onclick = dismiss;
    const btnNow = bar.querySelector('#cz-upd-now');
    btnNow.onclick = async () => {
      btnNow.disabled = true;
      btnNow.textContent = 'Baixando...';
      try {
        await invoke('install_update');
      } catch (err) {
        btnNow.disabled = false;
        btnNow.textContent = 'Tentar novamente';
        console.warn('[updater] Falha ao atualizar:', err);
      }
    };
  }

  window.addEventListener('DOMContentLoaded', () => {
    attachFolderButton();
    setTimeout(async () => {
      try {
        const info = await invoke('check_for_updates');
        if (info && info.available) {
          showUpdateBanner(info);
        }
      } catch (_) {}
    }, 2500);
  });
})();
