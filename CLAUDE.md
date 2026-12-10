# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**O Compêndio Z** — interactive Dragon Ball fan database in pure HTML/CSS/JS. No build tool, no bundler. Files load via `<script>` tags directly. Serve over `file://` or any static server.

Current scope: 257 characters, 266 transformations, 318 techniques, 36 mundos (planets/universes/dimensions). All written in Portuguese. Run `python db_tool.py inspect` for live counts.

## Pages

Active pages (everything else with `ANTIGO`/`Wireframes` in the name is archived — don't touch):

| Page | Purpose | Reads from |
|---|---|---|
| `Compendio Z.html` | Home / hero + "Explorar por Categoria" + Personagem do Dia | `COMPENDIO_DB` |
| `Personagens.html` | Character grid + detail panel + ⚡ Fusões sub-tab + favorites | `window.DB` + `COMPENDIO_DB` |
| `Transformacoes.html` | Forms grouped by character | `window.TRANSFORMACOES_DB` |
| `Tecnicas.html` | Techniques list + detail | `window.DB` |
| `Mundos.html` | Planets/universes/dimensions | `COMPENDIO_DB` |
| `Comparador.html` | 1v1 / 3v3 power comparison (FighterZ-style roster) | `COMPENDIO_DB` + `filters.js` |
| `Busca.html` | Advanced + global search (chars/tecs/trans/mundos) | `COMPENDIO_DB` + `filters.js` |
| `Batalhas.html` | Curated iconic battles | `extras.js` |
| `LinhaDoTempo.html` | Horizontal branching timeline | `extras.js` |

## Verifying changes (no test suite / build)

There is no build step or unit tests. After edits, verify with:

- `python db_tool.py validate` — data integrity of `db.js` + image-map references (exit 1 on real errors).
- `node --check <file.js>` for standalone JS (`db.js`, `db-adapter.js`, `filters.js`, `extras.js`).
- For an HTML page, extract its inline `<script>` blocks and `node --check` each (catches syntax errors without a browser).
- Optional live preview: `.claude/launch.json` has two configs — `static` (`python -m http.server 8765`, somente-leitura) and `dev-editor` (`python dev_server.py --port 8766`, serve **e** grava, manda `Cache-Control: no-store` nos `.js`/`.html`, então dispensa hard-refresh). Sobre o `static`, o navegador cacheia `*.js` agressivamente — hard-refresh após editar um `.js` compartilhado.

## Bootstrap Order (CRITICAL)

Every HTML page must load these scripts **in this exact order**:

```html
<script src="personagens.js"></script>      <!-- const PERSONAGENS  (fallback only) -->
<script src="transformacoes.js"></script>   <!-- const TRANSFORMACOES (fallback only) -->
<script src="tecnicas.js"></script>         <!-- const TECNICAS (fallback only) -->
<script src="mundos.js"></script>           <!-- const MUNDOS (fallback only) -->
<script src="db.js"></script>               <!-- window.COMPENDIO_DB — SOURCE OF TRUTH -->
<script src="db-adapter.js"></script>       <!-- exports window.DB + mutates COMPENDIO_DB -->
```

Two more scripts load **after `db-adapter.js`** on the pages that need them (before each page's inline `<script>`): `filters.js` (Personagens, Busca, Comparador) and `extras.js` (Personagens, Batalhas, LinhaDoTempo).

`db.js` is the single source of truth. The `*.js` data files (`personagens.js`, `transformacoes.js`, `tecnicas.js`, `mundos.js`) are legacy fallbacks the adapter only uses when a `COMPENDIO_DB.<section>` array is empty.

## Adapter Contract (`db-adapter.js`)

The adapter does three jobs every page depends on:

1. **Exposes `window.DB`** — the legacy API every HTML page calls (`DB.getById`, `DB.filter`, `DB.getRaces`, `DB.getTransfByCharId`, etc.).
2. **Mutates `COMPENDIO_DB` in place** to inject derived fields read directly by some pages (notably Comparador and Mundos that bypass `window.DB`):
   - `c.img`, `c.imgPos` on each character
   - `t.img`, `t.imgPos` on each transformation
   - `m.img` on each mundo
3. **Exposes `window.TRANSFORMACOES_DB`** — the older API used only by `Transformacoes.html` (`getAllPersonagensComTransformacoes`, `getTransformacoes(personagemNome)`).

When a page reads from `COMPENDIO_DB` directly, it sees adapter-injected fields. When it reads from `window.DB.characters`, those are remapped objects (English aliases like `race`, `planet`, `affiliation`, `stats.{poder,velocidade,resistencia,tecnica,inteligencia}`). Don't mix the two casually.

## Where to Edit What

| Change | File | Notes |
|---|---|---|
| Add/rename/remove a character | `db.js` `characters[]` | IDs are sequential; transformation `personagemId` must match |
| Add/rename/remove a transformation | `db.js` `transformacoes[]` | Each has unique `id` (currently 1–240, with gaps from removals) |
| Add/rename/remove a mundo | `db.js` `mundos[]` | Currently 36 entries (ids 1–36) |
| Map an image to a character | `db-adapter.js` `IMG_MAP` (name → `*.png` in `images/`) | |
| Adjust character image framing | `db-adapter.js` `IMG_POS_MAP` (name → CSS `object-position`) | Default `center 10%` |
| Map an image to a transformation | `db-adapter.js` `TRANS_IMG_MAP` (transformation id → `*.png` in `images/transformations/`) | Base forms auto-fallback to the character's image |
| Adjust transformation image framing | `db-adapter.js` `TRANS_POS_MAP` (transformation id → `object-position`) | |
| Map an image to a mundo | `db-adapter.js` `MUNDO_IMG_MAP` (mundo id → `*.png` in `images/worlds/`) | |
| Saga categories (the 23) / race merging | `filters.js` (`SAGA_FILTERS`, `RACE_ALIASES`, `normalizeRace`) | **Single source of truth** shared by `Personagens.html` and `Busca.html`. Edit here only — both pages read it. Load order: after `db-adapter.js`, before each page's inline `<script>`. |

**Edit `db.js` only.** `personagens.js` / `transformacoes.js` / `tecnicas.js` / `mundos.js` are stale dummy data kept solely as fallback if `COMPENDIO_DB` is empty.

## `dev_server.py` + `Editor.html` — GUI de edição

```bash
python dev_server.py --port 8766
```

Serve o site **e** grava. Editor em `http://localhost:8766/Editor.html`. `dev_server.py` é uma subclasse de `SimpleHTTPRequestHandler` (todas as páginas continuam funcionando sem alteração) + API JSON sob `/api/`. Importa `db_tool` e `image_tool` como módulos — nunca faz shell-out.

**Escreve em:** `db.js` (via `dbt.save_db`), `db-adapter.js` (os 5 mapas, upsert cirúrgico), `filters.js` (as 23 listas `_arc` de `SAGA_FILTERS`). `extras.js` ainda **não** tem escritor (Fusões/Batalhas/Timeline seguem manuais).

Rotas principais: `GET /api/db|meta|filters|maps|images|validate|backups`, `POST /api/save` (a escrita transacional), `/api/images/upload`, `/api/maps/save`, `/api/filters/save`, `/api/backups/restore`.

**`POST /api/save` é transacional** e deliberadamente **não** usa a semântica de comando do `db_tool` (`apply`), porque `_do_set` não consegue deletar chave, `add_trans` descarta `eraDesbloqueio`/`eras`/`mults`/`statsAbs`/`imgBase`, e `_do_add` não respeita a ordenação base-first. O handler: carrega uma vez → aplica ops (updates substituem o registro inteiro, então limpar campo é grátis) → **re-deriva `kiMax` e re-ordena as transformações base-first** → valida em memória (erro ⇒ aborta sem gravar) → snapshot → grava → `node --check` (falhou ⇒ auto-restaura e devolve 500).

- Ops: `{kind:"char|trans|tec|mundo", action:"create|update|delete", id?, key?, record}`. Identificadores devem ser **numéricos** (o `_find_one` do db_tool cai em match por substring — o servidor rejeita string).
- `personagemId: "@chave"` numa `trans.create` referencia um personagem criado na **mesma** transação (salva personagem + formas num round-trip). Vale também para chaves de `TRANS_IMG_MAP`/`TRANS_POS_MAP` em `maps.upserts`.
- Concorrência otimista **por arquivo**: `revs: {db, adapter, filters}` (cada GET devolve o seu). Divergiu ⇒ `409`.
- Backups: `_backups/<AAAAMMDD-HHMMSS>/` com os arquivos tocados + `manifest.json`, gravado **antes** da mutação (o `db.backup.js` de slot único do db_tool continua existindo para o fluxo CLI).

**Invariante dos escritores de fonte:** parse → re-emitir sem edições **tem** que ser byte-idêntico. Verificado para `db.js`, `filters.js` e os 511 pares chave/valor dos 5 mapas. Dois detalhes que quebram isso se mexidos: as listas `_arc` usam separador `","` **sem espaço**, e chaves numéricas dos mapas exigem lookbehind `(?<![\d])` (sem ele a chave `1` casa 18 entradas erradas). Os 2 predicados customizados de `SAGA_FILTERS` são inalcançáveis pela regex do escritor — a GUI os mostra travados.

## Prefer `db_tool.py` for bulk edits

`db_tool.py` is a Python CLI that owns add/inspect on `db.js`. Use it instead of hand-writing JSON when adding ≥3 entries — it auto-assigns IDs, parses numeric suffixes (`1.5K`, `82M`, `5B`, `24.6T`, `6Qd`, `1Qi`, `10Sx`, or plain `1e22`), backs up to `db.backup.js`, and validates after writing.

```bash
python db_tool.py inspect              # contagens + próximos IDs
python db_tool.py validate             # integridade: ids dup, trans órfã, kiMax, imagens quebradas
python db_tool.py find <texto>         # busca por nome (chars/trans/tecs/mundos)
python db_tool.py add data.json        # cria novos registros (IDs auto, ou `-` para stdin)
python db_tool.py set data.json        # atualiza campos em registros existentes
python db_tool.py rename data.json     # renomeia (campo name/nome)
python db_tool.py remove data.json     # apaga registros; remover um char cascateia suas transformações
python db_tool.py apply data.json      # combina remove → rename → set → add em uma operação
```

**Rode `python db_tool.py validate` depois de qualquer edição em `db.js` ou nos mapas de imagem.** Ele falha (exit 1) com `erros` para problemas reais — IDs duplicados, transformações apontando para `personagemId` inexistente, violação de `kiMax = kiBase × max(multiplicador)`, e arquivos PNG referenciados em `IMG_MAP`/`TRANS_IMG_MAP`/`MUNDO_IMG_MAP` que não existem em disco. Os `avisos` (não-fatais) listam `kiBase != poder` e personagens sem imagem mapeada.

`data.json` aceita arrays opcionais `chars` / `trans` / `mundos` / `tecs`. Atalhos úteis:

- `"ki": "82M"` — define `kiBase = kiMax = 82M`
- `"stats": "1200/2500/1000/3000"` — poder/velocidade/resistência/técnica em uma linha
- `"forms": [{nome, mult, desc, status}]` dentro de um char — cria automaticamente a entrada `Base` (mult 1) + cada forma em `transformacoes`, e recalcula `kiMax = kiBase × max(mult)`
- `"tecnicas": [["Nome","Tipo"], …]` ou `["Nome", …]` (default tipo `Diversos`)
- Em `trans` solto, `"char"` aceita o nome (match exato → parcial) ou o `id`

Exemplo mínimo:

```json
{"chars":[{"name":"Foo","raca":"Saiyajin","saga":"Z","ki":"10M","stats":"10M/8M/9M/7M","afiliacao":"Z","bio":"...","forms":[{"nome":"SSJ","mult":50,"desc":"...","status":"Oficial"}]}]}
```

Sempre faça `python db_tool.py inspect` antes para confirmar próximos IDs. Para reverter: `cp db.backup.js db.js`.

## `image_tool.py` — baixar e mapear imagens

Automatiza o que a seção "Image Conventions" abaixo descreve fazer manualmente: baixa imagens de URLs, salva no slug correto em `images/` ou `images/transformations/`, e atualiza `IMG_MAP`/`TRANS_IMG_MAP` em `db-adapter.js` numa operação atômica.

```bash
python image_tool.py suggest > pending.json   # manifesto vazio com todo personagem/transformação sem imagem
python image_tool.py fetch pending.json       # baixa + valida + atualiza o adapter (ou `-` para stdin)
python image_tool.py audit                    # lista quantos faltam
python image_tool.py remap                    # só re-sincroniza IMG_MAP a partir do que já existe em images/
```

Manifesto aceita `{"chars": {"Nome": "url"}, "trans": {"id_ou_nome": "url"}}`; cada entrada pode ser a URL direta ou um objeto `{"url", "slug", "obj_pos"}` para escolher o nome do arquivo ou o `object-position`.

## Image Conventions

- `images/<slug>.png` — character portraits, slug derived from common name (`goku.png`, `vegeta.png`, `freezer.png` for Freeza, `kaioh-norte.png`, etc.). Mappings are explicit in `IMG_MAP`.
- `images/transformations/<character>-<form>.png` — transformation art (`goku-ssj4.png`, `gohan-beast.png`, `cell-perfect.png`).
- `images/worlds/<mundo-slug>.png` — planets/universes/dimensions (`terra.png`, `universo-7.png`, `palacio-zeno.png`).
- `images/dragon-ball.png` — the 4-star Dragon Ball used as the site logo (navbar badge + hero `ki-core`).

Rendering pattern across pages: `<img>` with `onerror` falling back to an aura placeholder (initial letter on colored gradient). When adding new images, prefer `cover` + `object-position: center 10%`; tweak via the `*_POS_MAP` tables instead of hardcoding inline styles.

In `Mundos.html`, mundos whose `tipo` starts with "Universo" get an `is-universe` CSS class that switches `object-fit` from `cover` to `contain` so the full universe artwork shows without cropping.

## Power Scale & `fmt()`

Power values run from 1 to 1e22 ("sextilhões"). Each page defines a `fmt(n)` formatter that abbreviates with K / M / B / T / Qd / Qi / Sx suffixes. Rules baked into the data:

- `kiBase === poder` (always).
- `kiMax === poder × max(multiplicador)` across that character's transformations.
- Base-form multiplicador is always `1`.
- Multipliers are applied to `poder`, never stacked.

When you change a `poder` or a `multiplicador`, the dependent `kiMax` does NOT auto-recompute — recalc and write the new value back to `db.js`.

## Routing / Deep Links

Pages read these URL parameters on load:

- `Personagens.html?char=<id>` — opens the character detail panel
- `Personagens.html?saga=<label>` — pre-selects the saga filter (label must match a `SAGA_FILTERS` entry; used by LinhaDoTempo)
- `Personagens.html?view=fusoes` — opens the Fusões sub-tab directly
- `Tecnicas.html?tech=<id>` — opens the technique detail panel
- `Mundos.html?mundo=<id>` — opens the mundo detail panel (used by global search)
- `Comparador.html?a=<id>&b=<id>` — pre-loads both fighters (used by Batalhas "Reviver no Comparador")

`Compendio Z.html` (home) "Explorar por Categoria" links use these. `Transformacoes.html` doesn't yet handle URL params; the home falls back to `?q=` for it.

## extras.js & the content pages (Batalhas / LinhaDoTempo / Fusões)

`extras.js` holds curated content: `TIMELINE` (an object `{tronco:[...eras], ramificacoes:[{nome,cor,eras:[...]}]}` rendered as a **horizontal** branching timeline in `LinhaDoTempo.html` — `tronco` = Clássico→Z with DBZ films interleaved by year and flagged `filme:true` (purple + "não canônico"); `ramificacoes` = the two post-Z branches Daima/Super vs GT), `BATALHAS` (28 battles for `Batalhas.html`), and `FUSOES`/`FUSOES_METODOS` (the "⚡ Fusões" sub-tab inside `Personagens.html`). Load order: after `db-adapter.js`.

Rules when editing `extras.js`:
- Fighters/components use `{display, char}` where `char` must be an **exact `db.js` character name** (resolved at runtime for portraits/links); `display` is the form nickname shown ("Majin Vegeta" → char "Vegeta"). Removed Boo variants map to `'Majin Boo Gordo (Boo Gordo)'`.
- `sagaFiltros` entries must be exact `SAGA_FILTERS` labels from `filters.js`.
- After editing, validate names with a quick node script (same orphan-name bug class as `tecnicas.usuarios`).

Other client-side state: favorites are stored in `localStorage` key `compendio-favs` (array of character ids, Personagens page); the home's "Personagem do Dia" is seeded deterministically from the date.

## Histórico por época (`historico`) — status E poder ao longo do tempo

A character's top-level `status`/`poder`/`kiBase`/`kiMax` are its **current/peak** values (current behavior unchanged). To capture how a character changed across eras **without duplicating the character**, add an optional unified `historico` array on the character in `db.js`:

```json
"historico": [
  { "era": "Saga Cell (Z)",     "status": "Morto", "poder": 9000000 },
  { "era": "Dragon Ball Super", "status": "Vivo",  "poder": 82000000 }
]
```

Each entry may carry `status` and/or `poder` (the era's base = kiBase for that era), ordered chronologically. `era` is normally a label from `ERA_ORDER` (in `filters.js`, the chronological list shared with the unlock gating), **but** it may also be a free **version label** (e.g. "Criança", "Adolescente", "Adulta", "Criança (Super)") for characters whose stages don't map to canon sagas — Trunks (Presente), Goten, Pan, Mai (Presente). Non-`ERA_ORDER` labels get `eraIndex` 999 / branch `trunk`, so trunk-tagged forms still appear; only use them for characters with no branch-exclusive forms. Three consumers:

- **Personagens detail** renders a "Histórico de Status" strip from entries that have `status` (hidden if none) **and** an **era/version `<select>`** (`#detail-era-select`, in the "Stats de Combate" title). Picking a version swaps Ki Base/Máximo + the stat rows via the local `eraStatsLocal()` (same ratio rule as Comparador), updates the header status badge, and filters the transformations list (`transfAvailLocal()`). The option whose `poder === ` the top-level peak is pre-selected and the generic "Pico atual" option is omitted (avoids a redundant duplicate); otherwise "Pico atual" is shown and selected.
- **Comparador** shows an "Época" selector per fighter (1v1 and 3v3) built from entries that have `poder`. Picking an era swaps the base via `effectiveStats()` (poder→era value; Vel/Res/Téc scale by the same ratio — decision: only one number per era) and **filters the transformations** to those unlocked by/before that era.

**"pico atual" semantics:** the top-level `poder`/`status` is the character's **current/default** version, not necessarily the strongest. E.g. Pan & Mai default to their *Criança* version (canon-current) even though their GT/adult versions have higher `poder` in `historico`.

**Transformation gating (branch-aware):** each transformation can carry `"eraDesbloqueio": "<ERA_ORDER label>"`. `filters.js` defines `ERA_ORDER` (chronological, for sorting/`eraIndex`) **and** `ERA_BRANCH`/`eraBranch()` — eras belong to a branch: `trunk` (shared, Clássico→Boo + "Filme Z" + generic "Dragon Ball Z"), `super`, `daima`, `gt`, `filmez`. Gating in `Comparador.html`'s `transfAvailable(t, era)`:
- `Base` (mult 1) and untagged forms: always.
- trunk-branch forms: available once chronologically reached (`eraIndex(unlock) <= eraIndex(era)`) — so they appear in every later branch.
- branch-exclusive forms (super/daima/gt/filmez): only in the **same branch**. This is why GT/Daima don't show Super forms and vice-versa (different continuities).
- "Pico atual" (no era): shows everything **except** `filmez` forms (non-canon movie forms with a different base).

**Exact-era whitelist (`eras`):** a transformation may carry `"eras": ["<label>", …]` to appear **only** in those exact eras (not cumulatively, and never in "Pico atual"). This overrides `eraDesbloqueio` (checked first in both `transfAvailable` and Personagens' `transfAvailLocal`). Used for transient/era-bound forms like Goku's **Kaioken** (x2/x3/x4 in Saga Saiyajin+Freeza, x10/x20 only Freeza, non-canon Super Kaioken x500 only Saga Cell). The poder is still `effectiveStats(era).poder × multiplicador`, so one "Kaioken x2" entry yields the right number in each whitelisted era. Keep the `multiplicador` below the character's max so `kiMax` is unaffected.

**Per-stat multipliers (`mults`):** by default a form's `multiplicador` scales poder/velocidade/resistência, and técnica is ×1. A form may override with `"mults": {poder, velocidade, resistencia, tecnica}` (any subset). Comparador's `statMults()` reads it. Used e.g. by Hit's "Auto Evolução" (poder ×1.2/1.5/2 but vel/téc ×2/5/10, res ×1). The green "poder em escala log" bar follows the **poder** multiplier.

**Transformation images:** besides `Base`-named forms, a transformation can set `"imgBase": true` to reuse the character's portrait (handled in `db-adapter.js`). Used for forms without dedicated art (Bills "Vestido de Monaka", Bulma "Furiosa", Lunch "Espirro", Hit auto-evoluções…).

**Absolute-stat forms (`statsAbs`) — the "Mini" category:** a transformation can carry `"statsAbs": {poder, velocidade, resistencia, tecnica}` with **final absolute** numbers. When present, `Comparador.html`'s `formStats()` uses them directly, ignoring `effectiveStats × multiplicador` (the `multiplicador` then only drives gating + the `kiMax` rule, and is hidden in the UI via `multSuffix()`). This is how the Daima **Mini** forms work: the former separate characters *Son Goku/Vegeta/Piccolo/Shin (Mini)* were merged into their originals as Daima-branch transformations (`eraDesbloqueio: "Dragon Ball Daima"`, names "Mini" / "Mini — Super Saiyajin …"), preserving each mini form's exact established stats. Their `multiplicador` is set < the character's existing max (Mini base = shrink ratio vs the Daima base; sub-forms keep the lore ×50/×100/×400/×4000) so `kiMax` is unaffected. Mini base portraits live in **both** `images/` and `images/transformations/` (copied) because `TRANS_IMG_MAP` resolves under `images/transformations/`. Characters with absolute-stat forms must still have a real `Base` (mult 1) so the default selected form is correct (e.g. Shin gained an explicit `Base`).

**Base-form invariant:** every character that has any transformation **must** have a `Base` (mult 1) form, and the transformations array is sorted so the base comes **first** per character (rank: `^base` name → other mult-1 forms like Larva/Forma Gigante → powered forms by id). Comparador's default form is `getTransfByCharId(id)[0]`, so a missing/misordered base would show the character pre-transformed. Base forms (nome `^base\b`, e.g. "Base", "Base Gotenks") are **hidden in `Transformacoes.html`** (filtered out when building the list + the char dropdown) since they're just the plain character; other mult-1 forms (Larva, Forma Gigante, Forma Final) stay visible.

The adapter passes `historico` through; `Comparador.html` loads `filters.js`. Seeded so far: Goku, Vegeta, Piccolo, Kuririn, Gohan, Freeza, Trunks do Futuro, Broly, Tenshinhan, Yamcha, Vegito, Gogeta, Pan, Mestre Kame, Androide 17/18, Goten, Trunks (Presente), Mai (Presente), Paragus. **Low-effort & additive**: only recurring characters need it; single-era villains keep their one value. One poder per era; tag forms incrementally.

## Field Naming (Portuguese ↔ English)

Source data uses Portuguese (`raca`, `planeta`, `afiliacao`, `nome`, `descricao`, `categoria`, `tipo`). The adapter aliases to English (`race`, `planet`, `affiliation`, `name`, `desc`, `type`) on `window.DB.characters[]` but keeps Portuguese on `COMPENDIO_DB`. Read code carefully — both shapes coexist depending on the entry point.

## Backups & "ANTIGO" Files

`*ANTIGO.html`, `db ANTIGO.js`, and the `uploads/` and `scraps/` folders are archived snapshots. **Don't edit them.** They aren't loaded by any current page.
