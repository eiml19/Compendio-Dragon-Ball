# App Dragon Ball — Executáveis Desktop Windows (Tauri v2)

Dois aplicativos Windows nativos e independentes construídos com **Tauri v2**, mantendo todos os arquivos originais da raiz intactos e ignorando automaticamente qualquer arquivo ou pasta contendo `ANTIGO`.

1. **Compêndio Dragon Ball** (`apps/compendio`): empacota as 9 páginas ativas, CSS, JS e as 491 imagens com todas as funcionalidades de visualização, busca, comparador e filtros.
2. **Compêndio Dragon Ball Editor — Modo Desenvolvedor** (`apps/editor`): executável separado com o `Editor.html` + backend local (`dev_server.py`, `db_tool.py`, `image_tool.py`). Detecta automaticamente a pasta do Compêndio (ou permite escolher via diálogo nativo) e mantém 100% das funções de edição transacional, upload de imagens, validação e backups.

---

## Pré-requisitos para compilar os `.exe` localmente no Windows

Para gerar os executáveis Tauri v2 diretamente na sua máquina Windows, instale:
1. **Node.js** *(já instalado)*
2. **Rust (`rustup`)**: https://rustup.rs/
3. **Microsoft C++ Build Tools (MSVC)**: https://visualstudio.microsoft.com/visual-cpp-build-tools/ (marque *"Desenvolvimento para desktop com C++"*)
4. **Python 3** *(já instalado — usado em tempo de execução pelo App Editor)*

> **Alternativa sem instalar Rust/MSVC localmente:** use o workflow pronto em `.github/workflows/release.yml` (mova-o para a raiz do seu repositório GitHub) — o GitHub Actions compila e assina os dois `.exe` automaticamente no runner `windows-latest`.

---

## Comandos de Build Independentes

Execute dentro da pasta `App Dragon Ball/`:

```powershell
# 1. Sincronizar os arquivos válidos da raiz (exclui ANTIGO/backups)
npm run sync

# 2. Gerar apenas o executável do App Principal (Compêndio Dragon Ball)
$env:TAURI_SIGNING_PRIVATE_KEY = Get-Content -Raw "keys\tauri-updater.key"
npm run build:compendio

# 3. Gerar apenas o executável do App Editor (Modo Desenvolvedor)
npm run build:editor

# Ou gerar ambos em sequência
npm run build:all
```

Os instaladores `.exe` (NSIS) e assinaturas `.exe.sig` são gerados separadamente em:
- `apps/compendio/src-tauri/target/release/bundle/nsis/`
- `apps/editor/src-tauri/target/release/bundle/nsis/`

---

## Configuração do Auto-Updater (GitHub Releases)

1. **Substitua os placeholders do seu repositório GitHub** em:
   - `apps/compendio/src-tauri/tauri.conf.json` → `plugins.updater.endpoints`
   - `apps/editor/src-tauri/tauri.conf.json` → `plugins.updater.endpoints`
   Troque `SEU_USUARIO/SEU_REPOSITORIO` pelo caminho real do seu repositório.

2. **Chaves de assinatura Ed25519 (já geradas):**
   - Chave privada: `keys/tauri-updater.key` *(**nunca suba para o Git** — já está no `.gitignore`)*
   - Chave pública: `keys/tauri-updater.key.pub` *(já inserida nos dois `tauri.conf.json`)*
   - Para gerar novas chaves no futuro: `npm run keys:generate`

3. **Secrets no GitHub (para CI/CD):**
   Em *Settings → Secrets and variables → Actions*, adicione:
   - `TAURI_SIGNING_PRIVATE_KEY`: conteúdo do arquivo `keys/tauri-updater.key`
   - `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`: *(deixe vazio se a chave foi gerada sem senha)*

4. **Publicando uma nova versão:**
   Suba no GitHub Release os arquivos `.exe` gerados + os manifestos `latest-compendio.json` e `latest-editor.json` (use os modelos em `updater-templates/` preenchendo `signature` com o conteúdo do respectivo `.exe.sig`).
