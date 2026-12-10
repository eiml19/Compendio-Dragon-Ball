#!/usr/bin/env node
/**
 * sync-web-assets.mjs
 * Sincroniza apenas os arquivos válidos (ignorando qualquer arquivo/pasta com 'ANTIGO',
 * backups, wireframes e arquivos auxiliares) da raiz do Compêndio Z para:
 *   - apps/compendio/web/
 *   - apps/editor/web/ + apps/editor/backend/
 *
 * Também injeta o script leve de verificação de atualizações (`updater-ui.js`)
 * nas páginas HTML copiadas, sem alterar os arquivos originais na raiz.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_ROOT = path.resolve(__dirname, '..');
const SOURCE_ROOT = path.resolve(APP_ROOT, '..');

const COMPENDIO_HTMLS = [
  'Compendio Z.html',
  'Personagens.html',
  'Transformacoes.html',
  'Tecnicas.html',
  'Mundos.html',
  'Comparador.html',
  'Busca.html',
  'Batalhas.html',
  'LinhaDoTempo.html',
];

const COMPENDIO_ASSETS = [
  'shared.css',
  'personagens.js',
  'transformacoes.js',
  'tecnicas.js',
  'mundos.js',
  'db.js',
  'db-adapter.js',
  'filters.js',
  'extras.js',
];

const EDITOR_WEB_FILES = [
  'Editor.html',
  'shared.css',
];

const EDITOR_BACKEND_FILES = [
  'dev_server.py',
  'db_tool.py',
  'image_tool.py',
];

function assertSafeName(relPath) {
  if (/antigo/i.test(relPath)) {
    throw new Error(`Arquivo bloqueado por conter 'ANTIGO': ${relPath}`);
  }
}

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function cleanDir(dir) {
  if (fs.existsSync(dir)) {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  ensureDir(dir);
}

function copyFileSafe(src, dest) {
  assertSafeName(src);
  if (!fs.existsSync(src)) {
    throw new Error(`Arquivo de origem não encontrado: ${src}`);
  }
  ensureDir(path.dirname(dest));
  fs.copyFileSync(src, dest);
}

function copyDirSafe(srcDir, destDir) {
  assertSafeName(srcDir);
  ensureDir(destDir);
  let count = 0;
  for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
    if (/antigo/i.test(entry.name)) continue;
    const src = path.join(srcDir, entry.name);
    const dest = path.join(destDir, entry.name);
    if (entry.isDirectory()) {
      count += copyDirSafe(src, dest);
    } else if (entry.isFile()) {
      fs.copyFileSync(src, dest);
      count++;
    }
  }
  return count;
}

function injectUpdaterScript(htmlPath, scriptTag) {
  let html = fs.readFileSync(htmlPath, 'utf8');
  if (html.includes(scriptTag)) return;
  if (html.includes('</body>')) {
    html = html.replace('</body>', `  ${scriptTag}\n</body>`);
  } else {
    html += `\n${scriptTag}\n`;
  }
  fs.writeFileSync(htmlPath, html, 'utf8');
}

function syncCompendio() {
  const webDir = path.join(APP_ROOT, 'apps', 'compendio', 'web');
  cleanDir(webDir);

  for (const file of COMPENDIO_HTMLS) {
    const dest = path.join(webDir, file);
    copyFileSafe(path.join(SOURCE_ROOT, file), dest);
    injectUpdaterScript(dest, '<script src="updater-ui.js"></script>');
  }

  for (const file of COMPENDIO_ASSETS) {
    copyFileSafe(path.join(SOURCE_ROOT, file), path.join(webDir, file));
  }

  // index.html redireciona imediatamente para Compendio Z.html (entrada padrão do Tauri)
  const indexHtml = `<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Compêndio Z</title>
<meta http-equiv="refresh" content="0; url=Compendio%20Z.html">
<script>window.location.replace('Compendio%20Z.html');</script>
<style>body{background:#121212;color:#e0e0e0;font-family:sans-serif;display:grid;place-items:center;height:100vh;margin:0;}</style>
</head>
<body>Carregando Compêndio Z...</body>
</html>
`;
  fs.writeFileSync(path.join(webDir, 'index.html'), indexHtml, 'utf8');

  // Copia o script de UI do auto-updater
  const updaterSrc = path.join(APP_ROOT, 'apps', 'compendio', 'src-web', 'updater-ui.js');
  if (fs.existsSync(updaterSrc)) {
    fs.copyFileSync(updaterSrc, path.join(webDir, 'updater-ui.js'));
  }

  // Copia images/ (excluindo qualquer coisa com ANTIGO)
  const imgCount = copyDirSafe(path.join(SOURCE_ROOT, 'images'), path.join(webDir, 'images'));
  console.log(`[sync] Compêndio: ${COMPENDIO_HTMLS.length} HTMLs, ${COMPENDIO_ASSETS.length} CSS/JS, ${imgCount} imagens.`);
}

function syncEditor() {
  const webDir = path.join(APP_ROOT, 'apps', 'editor', 'web');
  const backendDir = path.join(APP_ROOT, 'apps', 'editor', 'backend');
  cleanDir(webDir);
  ensureDir(backendDir);

  for (const file of EDITOR_WEB_FILES) {
    copyFileSafe(path.join(SOURCE_ROOT, file), path.join(webDir, file));
  }

  // Copia o wrapper/shell de carregamento do Editor (src-web/index.html + updater-ui.js)
  const editorSrcWeb = path.join(APP_ROOT, 'apps', 'editor', 'src-web');
  if (fs.existsSync(editorSrcWeb)) {
    for (const f of fs.readdirSync(editorSrcWeb)) {
      fs.copyFileSync(path.join(editorSrcWeb, f), path.join(webDir, f));
    }
  }

  for (const file of EDITOR_BACKEND_FILES) {
    copyFileSafe(path.join(SOURCE_ROOT, file), path.join(backendDir, file));
  }

  console.log(`[sync] Editor: ${EDITOR_WEB_FILES.length} arquivos web, ${EDITOR_BACKEND_FILES.length} scripts Python de backend.`);
}

syncCompendio();
syncEditor();
console.log('[sync] Concluído com sucesso.');
