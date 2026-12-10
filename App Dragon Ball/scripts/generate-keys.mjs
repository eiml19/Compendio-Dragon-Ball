#!/usr/bin/env node
/**
 * generate-keys.mjs
 * Gera um novo par de chaves Ed25519 do Tauri Updater em keys/tauri-updater.key(.pub)
 * e atualiza automaticamente o campo plugins.updater.pubkey nos dois tauri.conf.json.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_ROOT = path.resolve(__dirname, '..');
const KEYS_DIR = path.join(APP_ROOT, 'keys');
const PRIV_KEY = path.join(KEYS_DIR, 'tauri-updater.key');
const PUB_KEY = `${PRIV_KEY}.pub`;
const TAURI_BIN = path.join(
  APP_ROOT,
  'node_modules',
  '.bin',
  process.platform === 'win32' ? 'tauri.cmd' : 'tauri'
);

fs.mkdirSync(KEYS_DIR, { recursive: true });
execFileSync(TAURI_BIN, ['signer', 'generate', '-w', PRIV_KEY, '--ci', '--force'], {
  stdio: 'inherit',
  shell: process.platform === 'win32',
});

const pubkey = fs.readFileSync(PUB_KEY, 'utf8').trim();
const configs = [
  path.join(APP_ROOT, 'apps', 'compendio', 'src-tauri', 'tauri.conf.json'),
  path.join(APP_ROOT, 'apps', 'editor', 'src-tauri', 'tauri.conf.json'),
];

for (const cfgPath of configs) {
  const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
  cfg.plugins = cfg.plugins || {};
  cfg.plugins.updater = cfg.plugins.updater || {};
  cfg.plugins.updater.pubkey = pubkey;
  fs.writeFileSync(cfgPath, JSON.stringify(cfg, null, 2) + '\n', 'utf8');
  console.log(`[keys] pubkey atualizada em: ${path.relative(APP_ROOT, cfgPath)}`);
}
