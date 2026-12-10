#!/usr/bin/env python3
"""
dev_server.py — servidor de desenvolvimento do Compêndio Z.

Serve o site estático (todas as páginas continuam funcionando sem alteração) e
expõe uma API JSON sob /api/ que o Editor.html usa para ler e GRAVAR os dados.

    python dev_server.py            # http://localhost:8765/Editor.html
    python dev_server.py --port 9000

Grava em: db.js (via db_tool), db-adapter.js (5 mapas, upsert cirúrgico),
filters.js (as 23 listas _arc de SAGA_FILTERS). Cada transação tira um snapshot
em _backups/<AAAAMMDD-HHMMSS>/ ANTES de qualquer mutação.

Só stdlib. Pillow é opcional (conversão de imagem), via image_tool.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import defaultdict
from datetime import datetime, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import db_tool as dbt          # noqa: E402  (guarded __main__, sem side effects)
import image_tool as imgt      # noqa: E402

DB_PATH = os.path.join(ROOT, "db.js")
ADAPTER_PATH = os.path.join(ROOT, "db-adapter.js")
FILTERS_PATH = os.path.join(ROOT, "filters.js")
EXTRAS_PATH = os.path.join(ROOT, "extras.js")
BACKUP_DIR = os.path.join(ROOT, "_backups")

WRITE_LOCK = threading.Lock()
PORT = 8765
MAX_BODY = 32 * 1024 * 1024

IMG_SCOPES = {
    "chars":  os.path.join(ROOT, "images"),
    "trans":  os.path.join(ROOT, "images", "transformations"),
    "worlds": os.path.join(ROOT, "images", "worlds"),
}
SAFE_FILENAME = re.compile(r'^[^\\/:*?"<>|\x00-\x1f]{1,120}\.(png|webp|jpe?g)$', re.I)


# ══════════════════════════════════════════════════════════════════ utilidades

class ApiError(Exception):
    def __init__(self, status: int, message: str, **extra):
        super().__init__(message)
        self.status = status
        self.payload = {"error": message, **extra}


def _rev(*paths: str) -> str:
    """Token de concorrência otimista: mtime_ns dos arquivos que o endpoint possui."""
    parts = []
    for p in paths:
        try:
            parts.append(str(os.stat(p).st_mtime_ns))
        except OSError:
            parts.append("0")
    return "-".join(parts)


def _check_rev(sent, *paths: str) -> None:
    if sent is None:
        return  # cliente optou por não usar controle de concorrência
    cur = _rev(*paths)
    if str(sent) != cur:
        raise ApiError(409, "stale", currentRev=cur,
                       detail="O arquivo mudou desde que você carregou. Recarregue o editor.")


REV_FILES = {"db": DB_PATH, "adapter": ADAPTER_PATH, "filters": FILTERS_PATH}


def _check_revs(sent, owned_keys) -> None:
    """Concorrência otimista POR ARQUIVO — cada GET devolve o rev do seu próprio
    arquivo, então o cliente só consegue enviar revs individuais, nunca um composto."""
    if not isinstance(sent, dict):
        return
    for k in owned_keys:
        v = sent.get(k)
        if v is None:
            continue
        cur = _rev(REV_FILES[k])
        if str(v) != cur:
            raise ApiError(409, "stale", which=k, currentRev=cur,
                           detail=f"{os.path.basename(REV_FILES[k])} mudou desde que você "
                                  f"carregou. Recarregue o editor.")


def _num(v):
    """parse_num + normaliza float inteiro para int (evita ruído '1.0' no db.js)."""
    f = dbt.parse_num(v)
    if f == int(f) and abs(f) < 1e16:
        return int(f)
    return f


CHAR_NUM_FIELDS = ("poder", "velocidade", "resistencia", "tecnica", "kiBase", "kiMax", "inteligencia")
STAT4 = ("poder", "velocidade", "resistencia", "tecnica")


def _normalize_char(c: dict) -> dict:
    for k in CHAR_NUM_FIELDS:
        if k in c and c[k] is not None:
            c[k] = _num(c[k])
    for h in c.get("historico") or []:
        if h.get("poder") is not None:
            h["poder"] = _num(h["poder"])
    return c


def _normalize_trans(t: dict) -> dict:
    if t.get("multiplicador") is not None:
        t["multiplicador"] = _num(t["multiplicador"])
    if t.get("personagemId") is not None:
        t["personagemId"] = int(t["personagemId"])
    for key in ("mults", "statsAbs"):
        block = t.get(key)
        if isinstance(block, dict):
            cleaned = {k: _num(v) for k, v in block.items() if k in STAT4 and v is not None}
            if cleaned:
                t[key] = cleaned
            else:
                t.pop(key, None)
    return t


def _trans_rank(t: dict) -> int:
    """0 = forma 'Base*', 1 = outras formas mult 1 (Larva, Forma Gigante), 2 = poderosas."""
    if re.match(r"^base\b", (t.get("nome") or ""), re.I):
        return 0
    return 1 if (t.get("multiplicador") or 1) == 1 else 2


def _recalc_kimax(data: dict, char_ids: set) -> list:
    """kiMax = kiBase × max(multiplicador). Só para os personagens tocados."""
    mult = defaultdict(list)
    for t in data["transformacoes"]:
        mult[t["personagemId"]].append(t.get("multiplicador", 1) or 1)
    changes = []
    for c in data["characters"]:
        if c["id"] not in char_ids:
            continue
        mx = max(mult.get(c["id"], [1]))
        novo = _num((c.get("kiBase") or 0) * max(mx, 1))
        antigo = c.get("kiMax")
        if antigo != novo:
            changes.append({"id": c["id"], "name": c.get("name"), "from": antigo, "to": novo})
            c["kiMax"] = novo
    return changes


# ══════════════════════════════════════════════ validação (pré-escrita, em memória)

def validate_data(data: dict) -> dict:
    """Espelha as checagens 1–4 de db_tool.cmd_validate, mas puro sobre um dict.
    A checagem 5 (arquivos de imagem) depende do disco e só roda pós-escrita."""
    errors, warnings = [], []

    for key in ("characters", "transformacoes", "tecnicas", "mundos"):
        seen = set()
        for x in data.get(key, []):
            i = x.get("id")
            if i in seen:
                errors.append(f"[{key}] id duplicado: {i} ({x.get('name') or x.get('nome')})")
            seen.add(i)

    cids = {c["id"] for c in data["characters"]}
    for t in data["transformacoes"]:
        if t.get("personagemId") not in cids:
            errors.append(f"[trans {t.get('id')}] '{t.get('nome')}' aponta para "
                          f"personagemId inexistente: {t.get('personagemId')}")

    mult = defaultdict(list)
    for t in data["transformacoes"]:
        mult[t["personagemId"]].append(t.get("multiplicador", 1) or 1)
    for c in data["characters"]:
        mx = max(mult.get(c["id"], [1]))
        exp = round((c.get("kiBase", 0) or 0) * mx)
        got = c.get("kiMax", 0) or 0
        if abs(exp - got) > max(1, exp * 0.0001):
            errors.append(f"[{c['name']}] kiMax={got} mas kiBase×maxMult={exp} "
                          f"(kiBase={c.get('kiBase')}, maxMult={mx})")

    for c in data["characters"]:
        if (c.get("kiBase", 0) or 0) != (c.get("poder", 0) or 0):
            warnings.append(f"[{c['name']}] kiBase({c.get('kiBase')}) != poder({c.get('poder')})")

    # Checagens extras que a CLI não faz — específicas do editor
    by_char = defaultdict(list)
    for t in data["transformacoes"]:
        by_char[t["personagemId"]].append(t)
    names = {c["id"]: c.get("name") for c in data["characters"]}
    for cid, ts in by_char.items():
        if not any((t.get("multiplicador") or 1) == 1 for t in ts):
            errors.append(f"[{names.get(cid, cid)}] tem transformações mas nenhuma forma base "
                          f"(multiplicador 1) — o Comparador mostraria o personagem já transformado")
        else:
            first = sorted(ts, key=lambda t: (_trans_rank(t), t["id"]))[0]
            atual = min(ts, key=lambda t: data["transformacoes"].index(t))
            if first["id"] != atual["id"]:
                warnings.append(f"[{names.get(cid, cid)}] forma base não é a primeira do array "
                                f"(será reordenada automaticamente)")

    charnames = {c.get("name") for c in data["characters"]}
    for t in data.get("tecnicas", []):
        for u in t.get("usuarios") or []:
            if u not in charnames:
                warnings.append(f"[técnica '{t.get('nome')}'] usuário órfão: {u!r}")
    for m in data.get("mundos", []):
        for h in m.get("habitantes") or []:
            if h not in charnames:
                warnings.append(f"[mundo '{m.get('nome')}'] habitante órfão: {h!r}")

    return {"ok": not errors, "erros": errors, "avisos": warnings,
            "resumo": {"erros": len(errors), "avisos": len(warnings)}}


def validate_report() -> dict:
    """Validação pós-escrita: relê do disco e inclui a checagem de imagens."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            dbt.cmd_validate()
    except SystemExit:
        pass
    except Exception as e:
        return {"ok": False, "erros": [f"validate falhou: {e}"], "avisos": [],
                "resumo": {"erros": 1, "avisos": 0}}
    try:
        return json.loads(buf.getvalue())
    except Exception:
        return {"ok": False, "erros": ["saída de validate ilegível"], "avisos": [],
                "resumo": {"erros": 1, "avisos": 0}}


def node_check(paths: list) -> dict:
    """node --check em cada .js gravado. Ausência do node não é erro."""
    out = {}
    for p in paths:
        if not p.endswith(".js"):
            continue
        try:
            r = subprocess.run(["node", "--check", p], capture_output=True, text=True, timeout=30)
            out[os.path.basename(p)] = "ok" if r.returncode == 0 else (r.stderr or "erro").strip()[:600]
        except FileNotFoundError:
            out[os.path.basename(p)] = "node ausente (pulado)"
        except Exception as e:
            out[os.path.basename(p)] = f"falhou: {e}"
    return out


# ═══════════════════════════════════════════════════════════════ backups

def snapshot(files: list, meta: dict) -> str:
    """Copia os arquivos que a transação vai tocar ANTES de qualquer mutação."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(BACKUP_DIR, stamp)
    n = 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(BACKUP_DIR, f"{stamp}-{n}")
    os.makedirs(dest, exist_ok=True)
    saved = []
    for f in files:
        if os.path.exists(f):
            shutil.copyfile(f, os.path.join(dest, os.path.basename(f)))
            saved.append(os.path.basename(f))
    with open(os.path.join(dest, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump({"stamp": os.path.basename(dest), "files": saved,
                   "when": datetime.now().isoformat(timespec="seconds"), **meta},
                  fh, ensure_ascii=False, indent=2)
    _prune_backups()
    return os.path.basename(dest)


def _prune_backups(keep: int = 50) -> None:
    try:
        stamps = sorted(d for d in os.listdir(BACKUP_DIR)
                        if os.path.isdir(os.path.join(BACKUP_DIR, d)))
    except OSError:
        return
    cutoff = datetime.now() - timedelta(hours=24)
    for d in stamps[:-keep] if len(stamps) > keep else []:
        p = os.path.join(BACKUP_DIR, d)
        try:
            if datetime.fromtimestamp(os.stat(p).st_mtime) < cutoff:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            pass


def list_backups() -> list:
    out = []
    if not os.path.isdir(BACKUP_DIR):
        return out
    for d in sorted(os.listdir(BACKUP_DIR), reverse=True):
        p = os.path.join(BACKUP_DIR, d)
        if not os.path.isdir(p):
            continue
        man = os.path.join(p, "manifest.json")
        info = {"stamp": d, "files": [], "bytes": 0}
        if os.path.exists(man):
            with contextlib.suppress(Exception):
                info.update(json.load(open(man, encoding="utf-8")))
        info["bytes"] = sum(os.path.getsize(os.path.join(p, f))
                            for f in os.listdir(p) if os.path.isfile(os.path.join(p, f)))
        out.append(info)
    return out


# ═══════════════════════════════════════ filters.js — só as listas _arc

ARC_RE = re.compile(r'\[\s*"((?:[^"\\]|\\.)*)"\s*,\s*_arc\(\[([^\]]*)\]\)\s*\]')
LABEL_RE = re.compile(r'^\s*\["((?:[^"\\]|\\.)*)"\s*,', re.M)
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


def _unesc(raw: str) -> str:
    return json.loads('"' + raw + '"')


def filters_read() -> dict:
    src = open(FILTERS_PATH, encoding="utf-8").read()
    arcs = {}
    for label, body in ARC_RE.findall(src):
        arcs[_unesc(label)] = [_unesc(n) for n in STR_RE.findall(body)]
    order = [_unesc(l) for l in LABEL_RE.findall(src)]
    custom = [l for l in order if l not in arcs]
    era_order, era_branch, race_aliases = [], {}, {}
    m = re.search(r"const ERA_ORDER\s*=\s*\[([\s\S]*?)\];", src)
    if m:
        era_order = [_unesc(x) for x in STR_RE.findall(m.group(1))]
    m = re.search(r"const ERA_BRANCH\s*=\s*\{([\s\S]*?)\n\s*\};", src)
    if m:
        era_branch = {_unesc(k): v for k, v in
                      re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"([^"]*)"', m.group(1))}
    m = re.search(r"const RACE_ALIASES\s*=\s*\{([\s\S]*?)\n\s*\};", src)
    if m:
        race_aliases = {_unesc(k): v for k, v in
                        re.findall(r"'([^']*)'\s*:\s*'([^']*)'", m.group(1))} or \
                       {_unesc(k): v for k, v in
                        re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"([^"]*)"', m.group(1))}
    return {"arcs": arcs, "custom": custom, "order": order,
            "ERA_ORDER": era_order, "ERA_BRANCH": era_branch, "RACE_ALIASES": race_aliases,
            "rev": _rev(FILTERS_PATH)}


def filters_write(arcs: dict, valid_names: set) -> list:
    """Reescreve cirurgicamente só os _arc([...]) pedidos. Os 2 predicados
    customizados são inalcançáveis por esta regex (verificado)."""
    src = open(FILTERS_PATH, encoding="utf-8").read()
    known = {_unesc(l) for l, _ in ARC_RE.findall(src)}
    orfaos = []
    for label, names in arcs.items():
        if label not in known:
            raise ApiError(422, f"rótulo de saga não editável ou inexistente: {label!r}",
                           detail="Predicados customizados devem ser editados à mão em filters.js.")
        for n in names:
            if n not in valid_names:
                orfaos.append({"label": label, "name": n})
    if orfaos:
        raise ApiError(422, "nomes órfãos em filtros de saga", orfaos=orfaos)

    changed = []
    for label, names in arcs.items():
        lit = json.dumps(label, ensure_ascii=False)
        pat = re.compile(r"(\[\s*" + re.escape(lit) + r"\s*,\s*_arc\(\[)([^\]]*)(\]\)\s*\])")
        novo = ",".join(json.dumps(n, ensure_ascii=False) for n in names)  # SEM espaço após a vírgula
        src, n = pat.subn(lambda m: m.group(1) + novo + m.group(3), src, count=1)
        if n != 1:
            raise ApiError(422, f"não consegui localizar a lista _arc de {label!r}")
        changed.append(label)
    with open(FILTERS_PATH, "w", encoding="utf-8") as f:
        f.write(src)
    return changed


# ═══════════════════════════ db-adapter.js — 5 mapas, upsert cirúrgico

MAP_SPECS = {
    "IMG_MAP":       {"key": "str", "q": '"', "scope": "chars"},
    "IMG_POS_MAP":   {"key": "str", "q": '"', "scope": None},
    "TRANS_IMG_MAP": {"key": "int", "q": "'", "scope": "trans"},
    "TRANS_POS_MAP": {"key": "int", "q": "'", "scope": None},
    "MUNDO_IMG_MAP": {"key": "int", "q": "'", "scope": "worlds"},
}


def _map_block(src: str, name: str):
    m = re.search(r"const " + name + r"\s*=\s*\{([\s\S]*?)\n(\s*)\};", src)
    if not m:
        raise ApiError(500, f"bloco {name} não encontrado em db-adapter.js")
    return m


def _entry_pattern(name: str, key):
    """(?<![\\d]) é OBRIGATÓRIO em chaves numéricas: sem ele a chave '1' casa 18
    entradas erradas (11:, 21:, 101: …) e corrompe a imagem de outra forma."""
    spec = MAP_SPECS[name]
    if spec["key"] == "str":
        lit = json.dumps(str(key), ensure_ascii=False)
        return re.compile("(" + re.escape(lit) + r'\s*:\s*)"[^"]*"')
    return re.compile(r"(?<![\d])(" + str(int(key)) + r"\s*:\s*)'[^']*'")


def maps_read() -> dict:
    src = open(ADAPTER_PATH, encoding="utf-8").read()
    out = {}
    for name, spec in MAP_SPECS.items():
        body = _map_block(src, name).group(1)
        if spec["key"] == "str":
            out[name] = {_unesc(k): v for k, v in
                         re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"([^"]*)"', body)}
        else:
            out[name] = {int(k): v for k, v in
                         re.findall(r"(?<![\d])(\d+)\s*:\s*'([^']*)'", body)}
    return out


def maps_write(upserts: dict, deletes: dict) -> dict:
    src = open(ADAPTER_PATH, encoding="utf-8").read()
    report = {"updated": [], "inserted": [], "deleted": [], "missing": []}

    for name, entries in (deletes or {}).items():
        if name not in MAP_SPECS:
            raise ApiError(422, f"mapa desconhecido: {name}")
        for key in entries:
            m = _map_block(src, name)
            body = src[m.start(1):m.end(1)]
            pat = _entry_pattern(name, key)
            hit = pat.search(body)
            if not hit:
                report["missing"].append(f"{name}[{key}]")
                continue
            nb = body[:hit.start()] + body[hit.end():]
            nb = re.sub(r",[ \t]*,", ",", nb)                 # vírgula dupla
            nb = re.sub(r"(?m)^[ \t]*,[ \t]*$\n?", "", nb)    # linha só com vírgula
            # `[ \t]+` (não `*`): o corpo começa com \n, e `*` casaria essa primeira
            # linha vazia e comeria a quebra logo após `{`.
            nb = re.sub(r"(?m)^[ \t]+$\n", "", nb)            # linha que sobrou só com indent
            # O corpo NUNCA termina em quebra/espaço: o `\n  };` de fechamento é quem
            # fornece a quebra final. Sem isso, apagar a última entrada deixa linha vazia.
            nb = nb.rstrip()
            nb = re.sub(r",$", "", nb)                        # vírgula final pendurada
            src = src[:m.start(1)] + nb + src[m.end(1):]
            report["deleted"].append(f"{name}[{key}]")

    for name, entries in (upserts or {}).items():
        if name not in MAP_SPECS:
            raise ApiError(422, f"mapa desconhecido: {name}")
        spec = MAP_SPECS[name]
        for key, value in entries.items():
            value = str(value)
            if spec["q"] in value or "\\" in value or "\n" in value:
                raise ApiError(422, f"valor inválido para {name}[{key}]: {value!r}")
            m = _map_block(src, name)
            body = src[m.start(1):m.end(1)]
            indent = m.group(2) + "  "
            pat = _entry_pattern(name, key)
            q = spec["q"]
            nb, n = pat.subn(lambda mm: mm.group(1) + q + value + q, body, count=1)
            if n:
                report["updated"].append(f"{name}[{key}]")
            else:
                if spec["key"] == "str":
                    entry = f'{indent}{json.dumps(str(key), ensure_ascii=False)}: "{value}"'
                else:
                    entry = f"{indent}{int(key)}: '{value}'"
                nb = body.rstrip()
                if nb and not nb.rstrip().endswith(","):
                    nb += ","
                nb += "\n" + entry
                report["inserted"].append(f"{name}[{key}]")
            src = src[:m.start(1)] + nb + src[m.end(1):]

    if report["updated"] or report["inserted"] or report["deleted"]:
        with open(ADAPTER_PATH, "w", encoding="utf-8") as f:
            f.write(src)
    return report


# ═════════════════════════════════════════════════════════ save transacional

def _op_key(op: dict, i: int) -> str:
    return str(op.get("key") or f"{op.get('kind')}:{i}")


def do_save(payload: dict) -> dict:
    ops = payload.get("ops") or []
    maps = payload.get("maps") or {}
    filters = payload.get("filters") or {}
    force = bool(payload.get("force"))

    touches_db = bool(ops)
    touches_adapter = bool(maps.get("upserts") or maps.get("deletes"))
    touches_filters = bool(filters.get("arcs"))
    if not (touches_db or touches_adapter or touches_filters):
        raise ApiError(422, "nada para salvar")

    owned, owned_keys = [], []
    if touches_db:
        owned.append(DB_PATH); owned_keys.append("db")
    if touches_adapter:
        owned.append(ADAPTER_PATH); owned_keys.append("adapter")
    if touches_filters:
        owned.append(FILTERS_PATH); owned_keys.append("filters")
    _check_revs(payload.get("revs"), owned_keys)

    header, footer, data = dbt.load_db()
    ids, recalc, touched = {}, [], set()

    for i, op in enumerate(ops):
        kind, action = op.get("kind"), op.get("action")
        rec = dict(op.get("record") or {})
        oid = op.get("id")
        if action in ("update", "delete") and not isinstance(oid, int):
            raise ApiError(422, "identificador deve ser numérico (evita match por substring)",
                           op=i, kind=kind)

        if kind == "char":
            arr = data["characters"]
            if action == "create":
                rec.pop("id", None)
                rec.pop("forms", None)  # transformações são ops próprias
                char = dbt.build_char(data, rec)
                _normalize_char(char)
                ids[_op_key(op, i)] = char["id"]
                touched.add(char["id"])
            elif action == "update":
                obj = next((c for c in arr if c["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"personagem {oid} não existe")
                rec["id"] = oid
                obj.clear()
                obj.update(rec)
                _normalize_char(obj)
                touched.add(oid)
            elif action == "delete":
                obj = next((c for c in arr if c["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"personagem {oid} não existe")
                arr.remove(obj)
                data["transformacoes"] = [t for t in data["transformacoes"]
                                          if t.get("personagemId") != oid]
            else:
                raise ApiError(422, f"ação desconhecida: {action}")

        elif kind == "trans":
            arr = data["transformacoes"]
            if action == "create":
                pid = rec.get("personagemId")
                # "@chave" referencia um personagem criado antes nesta MESMA transação,
                # para salvar personagem + formas num único round-trip.
                if isinstance(pid, str) and pid.startswith("@"):
                    ref = pid[1:]
                    if ref not in ids:
                        raise ApiError(422, f"referência '@{ref}' não resolvida "
                                            f"(o personagem precisa ser criado antes nesta lista)", op=i)
                    pid = ids[ref]
                    rec["personagemId"] = pid
                if not isinstance(pid, int):
                    raise ApiError(422, "trans.create exige personagemId numérico", op=i)
                base = {"char": pid, "nome": rec.get("nome", ""),
                        "mult": rec.get("multiplicador", 1),
                        "desc": rec.get("descricao", ""),
                        "status": rec.get("status", "Estimado")}
                entry = dbt.add_trans(data, base)
                for k, v in rec.items():          # overlay dos campos avançados
                    if k not in ("id", "personagemId"):
                        entry[k] = v
                _normalize_trans(entry)
                ids[_op_key(op, i)] = entry["id"]
                touched.add(entry["personagemId"])
            elif action == "update":
                obj = next((t for t in arr if t["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"transformação {oid} não existe")
                touched.add(obj.get("personagemId"))
                rec["id"] = oid
                obj.clear()
                obj.update(rec)
                _normalize_trans(obj)
                touched.add(obj.get("personagemId"))
            elif action == "delete":
                obj = next((t for t in arr if t["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"transformação {oid} não existe")
                touched.add(obj.get("personagemId"))
                arr.remove(obj)
            else:
                raise ApiError(422, f"ação desconhecida: {action}")

        elif kind in ("tec", "mundo"):
            arr = data["tecnicas"] if kind == "tec" else data["mundos"]
            builder = dbt.add_tec if kind == "tec" else dbt.add_mundo
            if action == "create":
                rec.pop("id", None)
                entry = builder(data, rec)
                for k, v in rec.items():
                    if k != "id":
                        entry[k] = v
                ids[_op_key(op, i)] = entry["id"]
            elif action == "update":
                obj = next((x for x in arr if x["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"{kind} {oid} não existe")
                rec["id"] = oid
                obj.clear()
                obj.update(rec)
            elif action == "delete":
                obj = next((x for x in arr if x["id"] == oid), None)
                if obj is None:
                    raise ApiError(422, f"{kind} {oid} não existe")
                arr.remove(obj)
            else:
                raise ApiError(422, f"ação desconhecida: {action}")
        else:
            raise ApiError(422, f"tipo desconhecido: {kind}")

    # ── invariantes ──
    touched.discard(None)
    recalc = _recalc_kimax(data, touched)
    antes = list(data["transformacoes"])
    data["transformacoes"].sort(key=lambda t: (t["personagemId"], _trans_rank(t), t["id"]))
    reordered = antes != data["transformacoes"]

    # ── validação PRÉ-escrita: erro aborta sem gravar nada ──
    pre = validate_data(data)
    if pre["erros"] and not force:
        raise ApiError(422, "validação falhou — nada foi gravado",
                       erros=pre["erros"], avisos=pre["avisos"])

    # ── snapshot ANTES de qualquer mutação ──
    stamp = snapshot(owned, {"ops": len(ops), "maps": bool(touches_adapter),
                             "filters": list((filters.get("arcs") or {}).keys()),
                             "prevalidate": pre["resumo"]})

    written = []
    try:
        if touches_db:
            dbt.save_db(header, footer, data)
            written.append(DB_PATH)
        map_report = {}
        if touches_adapter:
            # resolve chaves "@ref" (id recém-criado nesta transação) nos mapas por id
            ups = {}
            for mname, entries in (maps.get("upserts") or {}).items():
                ups[mname] = {}
                for k, v in entries.items():
                    if isinstance(k, str) and k.startswith("@"):
                        if k[1:] not in ids:
                            raise ApiError(422, f"referência '{k}' não resolvida em {mname}")
                        k = ids[k[1:]]
                    ups[mname][k] = v
            map_report = maps_write(ups, maps.get("deletes"))
            written.append(ADAPTER_PATH)
        changed_filters = []
        if touches_filters:
            valid = {c.get("name") for c in data["characters"]}
            changed_filters = filters_write(filters["arcs"], valid)
            written.append(FILTERS_PATH)
    except ApiError:
        _restore(stamp, owned)
        raise
    except Exception as e:
        _restore(stamp, owned)
        raise ApiError(500, f"erro ao gravar (arquivos restaurados): {e}")

    # ── verificação PÓS-escrita; sintaxe quebrada = auto-restaura ──
    nc = node_check(written)
    bad = {k: v for k, v in nc.items() if v not in ("ok", "node ausente (pulado)")}
    if bad:
        _restore(stamp, owned)
        raise ApiError(500, "sintaxe inválida após gravação — arquivos restaurados",
                       nodeCheck=bad, backup=stamp)

    return {"ok": True, "revs": {k: _rev(REV_FILES[k]) for k in REV_FILES},
            "ids": ids, "recalc": recalc,
            "reordered": reordered, "maps": map_report, "filters": changed_filters,
            "validate": validate_report(), "nodeCheck": nc, "backup": stamp,
            "prevalidate": pre["resumo"]}


def _restore(stamp: str, files: list) -> None:
    src_dir = os.path.join(BACKUP_DIR, stamp)
    for f in files:
        cand = os.path.join(src_dir, os.path.basename(f))
        if os.path.exists(cand):
            with contextlib.suppress(OSError):
                shutil.copyfile(cand, f)


# ═══════════════════════════════════════════════════════════════ imagens

def images_list(scope: str) -> list:
    if scope not in IMG_SCOPES:
        raise ApiError(422, f"scope inválido: {scope}")
    d = IMG_SCOPES[scope]
    maps = maps_read()
    mapname = {"chars": "IMG_MAP", "trans": "TRANS_IMG_MAP", "worlds": "MUNDO_IMG_MAP"}[scope]
    used = defaultdict(list)
    for k, v in maps[mapname].items():
        used[v].append(k)
    out = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if os.path.isfile(p) and re.search(r"\.(png|webp|jpe?g)$", f, re.I):
                out.append({"file": f, "bytes": os.path.getsize(p),
                            "mtime": int(os.stat(p).st_mtime),
                            "mappedTo": used.get(f, [])})
    return out


def image_upload(body: dict) -> dict:
    scope = body.get("scope")
    if scope not in IMG_SCOPES:
        raise ApiError(422, f"scope inválido: {scope}")
    raw_b64 = body.get("dataBase64") or ""
    if "," in raw_b64[:120] and raw_b64.lstrip().startswith("data:"):
        raw_b64 = raw_b64.split(",", 1)[1]
    try:
        data = base64.b64decode(raw_b64, validate=True)
    except Exception as e:
        raise ApiError(422, f"base64 inválido: {e}")
    if len(data) > MAX_BODY:
        raise ApiError(413, "arquivo grande demais")
    if len(data) < 1024:
        raise ApiError(422, "arquivo pequeno demais (<1KB) — provavelmente inválido")

    fmt = imgt.detect_format(data)
    if not fmt:
        raise ApiError(422, "formato não reconhecido (esperado PNG/JPG/GIF/WEBP)")
    converted = False
    if body.get("convert", True) and fmt != "png":
        novo = imgt.try_convert_to_png(data, fmt)
        if novo is not data and novo:
            data, fmt, converted = novo, "png", True

    name = body.get("filename") or ""
    if not name:
        key = body.get("key")
        base = imgt.slugify(str(body.get("slugFrom") or key or "imagem"))
        name = f"{base}.{fmt}"
    name = os.path.basename(str(name))
    stem, _, ext = name.rpartition(".")
    if (ext or "").lower() != fmt.lower():
        name = f"{stem or name}.{fmt}"
    if ".." in name or not SAFE_FILENAME.match(name):
        raise ApiError(422, f"nome de arquivo inválido: {name!r}")

    dest_dir = IMG_SCOPES[scope]
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, name)
    if os.path.exists(dest) and not body.get("overwrite"):
        raise ApiError(409, f"já existe: {name}", file=name)
    with open(dest, "wb") as f:
        f.write(data)

    result = {"ok": True, "file": name, "scope": scope, "bytes": len(data),
              "format": fmt, "converted": converted, "registered": None}

    if body.get("alsoTrans") and scope == "chars":
        os.makedirs(IMG_SCOPES["trans"], exist_ok=True)
        shutil.copyfile(dest, os.path.join(IMG_SCOPES["trans"], name))
        result["copiedToTrans"] = True

    if body.get("register") and body.get("key") is not None:
        mapname = {"chars": "IMG_MAP", "trans": "TRANS_IMG_MAP", "worlds": "MUNDO_IMG_MAP"}[scope]
        posmap = {"chars": "IMG_POS_MAP", "trans": "TRANS_POS_MAP", "worlds": None}[scope]
        ups = {mapname: {body["key"]: name}}
        if body.get("pos") and posmap:
            ups[posmap] = {body["key"]: body["pos"]}
        with WRITE_LOCK:
            snapshot([ADAPTER_PATH], {"image": name, "scope": scope})
            result["registered"] = maps_write(ups, {})
    return result


# ═══════════════════════════════════════════════════════════════ leitura

def read_db() -> dict:
    _h, _f, data = dbt.load_db()
    return {
        "characters": data["characters"],
        "transformacoes": data["transformacoes"],
        "tecnicas": data["tecnicas"],
        "mundos": data["mundos"],
        "nextIds": {"char": dbt.next_id(data["characters"]),
                    "trans": dbt.next_id(data["transformacoes"]),
                    "tec": dbt.next_id(data["tecnicas"]),
                    "mundo": dbt.next_id(data["mundos"])},
        "rev": _rev(DB_PATH),
    }


def read_meta() -> dict:
    _h, _f, data = dbt.load_db()

    def distinct(items, key):
        return sorted({(x.get(key) or "") for x in items} - {""})

    fl = filters_read()
    return {
        "racas": distinct(data["characters"], "raca"),
        "sagas": distinct(data["characters"], "saga"),
        "afiliacoes": distinct(data["characters"], "afiliacao"),
        "planetas": distinct(data["characters"], "planeta"),
        "charStatus": distinct(data["characters"], "status"),
        "transStatus": distinct(data["transformacoes"], "status"),
        "tecTipos": distinct(data["tecnicas"], "tipo"),
        "mundoTipos": distinct(data["mundos"], "tipo"),
        "mundoStatus": distinct(data["mundos"], "status"),
        "tecNomes": sorted({t.get("nome") for t in data["tecnicas"] if t.get("nome")}),
        "charTecTipos": sorted({t.get("tipo") for c in data["characters"]
                                for t in (c.get("tecnicas") or []) if t.get("tipo")}),
        "ERA_ORDER": fl["ERA_ORDER"],
        "ERA_BRANCH": fl["ERA_BRANCH"],
        "RACE_ALIASES": fl["RACE_ALIASES"],
        "eras_historico": sorted({h.get("era") for c in data["characters"]
                                  for h in (c.get("historico") or []) if h.get("era")}),
    }


# ═══════════════════════════════════════════════════════════════ HTTP

class DevHandler(SimpleHTTPRequestHandler):
    server_version = "CompendioZDev/1.0"

    # ---- helpers ----
    def _json(self, code: int, obj) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with contextlib.suppress(BrokenPipeError, ConnectionResetError):
            self.wfile.write(body)

    def _guard(self) -> None:
        """Bloqueia DNS-rebinding: qualquer página aberta no navegador pode dar
        fetch em 127.0.0.1:8765, então validamos Host/Origin/Content-Type."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise ApiError(403, f"Host não permitido: {host!r}")
        origin = self.headers.get("Origin")
        if origin:
            ok = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
            if origin not in ok:
                raise ApiError(403, f"Origin não permitida: {origin!r}")
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if ctype != "application/json":
            raise ApiError(415, "Content-Type deve ser application/json")

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ApiError(413, "corpo grande demais")
        if n <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception as e:
            raise ApiError(422, f"JSON inválido: {e}")

    # ---- estático ----
    def end_headers(self) -> None:
        p = self.path.split("?")[0].lower()
        if p.endswith((".js", ".html", ".json", "/")):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        if re.match(r"^/_backups(/|$)", self.path.split("?")[0]):
            self.send_error(404, "Not Found")
            return None
        return super().send_head()

    def list_directory(self, path):
        return super().list_directory(path)

    def log_message(self, fmt, *args):
        sys.stdout.write("  %s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    # ---- roteamento ----
    def do_GET(self):
        if not self.path.startswith("/api/"):
            return super().do_GET()
        try:
            self._api_get()
        except ApiError as e:
            self._json(e.status, e.payload)
        except Exception as e:
            self._json(500, {"error": str(e)})

    def do_POST(self):
        try:
            self._guard()
            self._api_post()
        except ApiError as e:
            self._json(e.status, e.payload)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._json(500, {"error": str(e)})

    def _api_get(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path)
        route, q = u.path, parse_qs(u.query)

        if route == "/api/health":
            return self._json(200, {"ok": True, "root": ROOT, "port": PORT,
                                    "python": sys.version.split()[0]})
        if route == "/api/db":
            return self._json(200, read_db())
        if route == "/api/meta":
            return self._json(200, read_meta())
        if route == "/api/filters":
            return self._json(200, filters_read())
        if route == "/api/maps":
            return self._json(200, {"maps": maps_read(), "rev": _rev(ADAPTER_PATH)})
        if route == "/api/images":
            return self._json(200, {"images": images_list((q.get("scope") or ["chars"])[0])})
        if route == "/api/validate":
            return self._json(200, validate_report())
        if route == "/api/backups":
            return self._json(200, {"backups": list_backups()})
        raise ApiError(404, f"rota desconhecida: {route}")

    def _api_post(self):
        route = self.path.split("?")[0]
        body = self._body()

        if route == "/api/save":
            with WRITE_LOCK:
                return self._json(200, do_save(body))
        if route == "/api/images/upload":
            return self._json(200, image_upload(body))
        if route == "/api/filters/save":
            with WRITE_LOCK:
                _check_rev(body.get("rev"), FILTERS_PATH)
                _h, _f, data = dbt.load_db()
                snapshot([FILTERS_PATH], {"filters": list((body.get("arcs") or {}).keys())})
                changed = filters_write(body.get("arcs") or {},
                                        {c.get("name") for c in data["characters"]})
                return self._json(200, {"ok": True, "changed": changed,
                                        "rev": _rev(FILTERS_PATH),
                                        "nodeCheck": node_check([FILTERS_PATH])})
        if route == "/api/maps/save":
            with WRITE_LOCK:
                _check_rev(body.get("rev"), ADAPTER_PATH)
                snapshot([ADAPTER_PATH], {"maps": True})
                rep = maps_write(body.get("upserts"), body.get("deletes"))
                nc = node_check([ADAPTER_PATH])
                return self._json(200, {"ok": True, "report": rep,
                                        "rev": _rev(ADAPTER_PATH), "nodeCheck": nc})
        if route == "/api/backups/restore":
            with WRITE_LOCK:
                stamp = body.get("stamp")
                d = os.path.join(BACKUP_DIR, str(stamp))
                if not os.path.isdir(d):
                    raise ApiError(404, f"backup inexistente: {stamp}")
                files = body.get("files") or [f for f in os.listdir(d) if f.endswith(".js")]
                targets = [os.path.join(ROOT, os.path.basename(f)) for f in files]
                snapshot(targets, {"restoreDe": stamp})
                for f in files:
                    shutil.copyfile(os.path.join(d, os.path.basename(f)),
                                    os.path.join(ROOT, os.path.basename(f)))
                return self._json(200, {"ok": True, "restored": files,
                                        "validate": validate_report()})
        raise ApiError(404, f"rota desconhecida: {route}")


def main():
    global PORT
    ap = argparse.ArgumentParser(description="Servidor de desenvolvimento do Compêndio Z")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    PORT = args.port
    os.makedirs(BACKUP_DIR, exist_ok=True)

    handler = partial(DevHandler, directory=ROOT)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    print("─" * 62)
    print("  COMPÊNDIO Z — servidor de desenvolvimento")
    print(f"  Editor : http://localhost:{PORT}/Editor.html")
    print(f"  Site   : http://localhost:{PORT}/Compendio%20Z.html")
    print(f"  Raiz   : {ROOT}")
    print("  Ctrl+C para parar")
    print("─" * 62)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  encerrado.")
        httpd.server_close()


if __name__ == "__main__":
    main()
