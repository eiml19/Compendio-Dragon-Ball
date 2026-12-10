#!/usr/bin/env python3
"""
db_tool.py — Editor automatizado do db.js do Compêndio Z.

Aceita JSON compacto em stdin ou arquivo. Suporta:
  - Sufixos numéricos: 1.5K, 82M, 5B, 24.6T, 6Qd, 1Qi, 10Sx (também aceita 1e22)
  - IDs auto-incrementados (next-available em cada array)
  - `forms` dentro de um personagem cria automaticamente Base + transformações
    e recalcula kiMax = kiBase × max(multiplicador)
  - Backup automático em db.backup.js antes de escrever
  - Validação JSON pós-escrita

USO:
  python db_tool.py add data.json     # cria novos registros (IDs auto)
  python db_tool.py set data.json     # atualiza campos em registros existentes
  python db_tool.py rename data.json  # renomeia (campo name/nome)
  python db_tool.py remove data.json  # apaga registros; remoção de char cascateia transformações
  python db_tool.py apply data.json   # combina remove → rename → set → add em 1 operação
  python db_tool.py inspect           # imprime contagens e próximos IDs
  python db_tool.py validate          # checa integridade (ids dup, trans órfã, kiMax, imagens)
  python db_tool.py find <texto>      # busca por nome em chars/trans/tecnicas/mundos
  Qualquer comando aceita `-` em vez do arquivo para ler de stdin.

FORMATO `rename`:  {"chars":[{"id":7,"new_name":"Evil Boo"}], ...}
FORMATO `remove`:  {"chars":["Super Boo", 138], "trans":[57], "tecs":[], "mundos":[]}
FORMATO `apply`:   {"remove":{...}, "rename":{...}, "set":{...}, "add":{...}}

FORMATO data.json para `set` (todos os arrays são opcionais):
{
  "chars":  [{"name":"Goku",   "status":"Vivo", ...campos a atualizar}],
  "trans":  [{"id":3,           "status":"Estimado"}],
  "tecs":   [{"nome":"Kamehameha","tipo":"Ofensiva"}],
  "mundos": [{"nome":"Terra",   "status":"Ativo"}]
}
Identificador: `id` (exato) ou `name`/`nome` (case-insensitive, exato → parcial).
Qualquer outra chave é mesclada no registro existente.

FORMATO data.json (todos os arrays são opcionais):
{
  "chars": [
    {
      "name": "Jaco",
      "raca": "Alienígena",
      "saga": "Super",
      "planeta": "Patrulha Galáctica",        // opcional, default "Desconhecido"
      "ki": "1.5K",                            // atalho: define kiBase = kiMax = ki
      "kiBase": "82M", "kiMax": "24.6T",       // ou os dois explícitos
      "stats": "1200/2500/1000/3000",          // poder/vel/res/tec compacto
      "afiliacao": "Patrulha Galáctica",
      "bio": "...",
      "tecnicas": [["Disparo Laser","Ofensiva"]],  // [nome, tipo] cada
      "forms": [                                    // opcional; cria base + estas
        {"nome":"Forma X", "mult":10, "desc":"...", "status":"Oficial"}
      ]
    }
  ],
  "trans": [
    // transformações soltas (raras — normalmente use `forms` dentro do char)
    {"char":"Jaco", "nome":"Forma Y", "mult":50, "desc":"...", "status":"Estimado"}
  ],
  "mundos": [
    {"nome":"Planeta X", "tipo":"Planeta",
     "descricao":"...", "populacao":"Bilhões",
     "status":"Ativo", "sagaEstreia":"Super",
     "habitantes":["A","B"]}
  ],
  "tecs": [
    {"nome":"Kamehameha", "tipo":"Ofensiva", "descricao":"...",
     "usuarios":["Goku","Gohan"]}
  ]
}

`char` em `trans` pode ser o name exato ou o id numérico. Mesma regra para
`usuarios` de uma técnica (aceita names — convertidos para os personagens existentes).
"""
from __future__ import annotations
import json, os, re, sys, shutil
# Garantir UTF-8 no stdout (Windows usa cp1252 por padrão)
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
from typing import Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db.js")
BACKUP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db.backup.js")

SUFFIXES = {"":1, "K":1e3, "M":1e6, "B":1e9, "T":1e12,
            "QD":1e15, "QI":1e18, "SX":1e21}

def parse_num(v: Any) -> float:
    """Aceita int, float, ou string com sufixo. Devolve número."""
    if v is None: return 0
    if isinstance(v, (int, float)): return float(v)
    s = str(v).strip().replace(" ", "").replace(",", ".")
    if not s: return 0
    # Notação científica direta
    if re.fullmatch(r"-?\d+(?:\.\d+)?[eE][+\-]?\d+", s):
        return float(s)
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([A-Za-z]{0,2})?", s)
    if not m:
        raise ValueError(f"Número inválido: {v!r}")
    num = float(m.group(1))
    suf = (m.group(2) or "").upper()
    if suf not in SUFFIXES:
        raise ValueError(f"Sufixo desconhecido em {v!r} (esperado K/M/B/T/Qd/Qi/Sx)")
    return num * SUFFIXES[suf]

def to_js_num(n: float) -> str:
    """Formata número para JSON sem ruído (mantém int quando possível)."""
    if n == int(n) and abs(n) < 1e21:
        return str(int(n))
    return repr(n)

def parse_stats(s: str) -> tuple[float,float,float,float]:
    parts = [p.strip() for p in str(s).split("/")]
    if len(parts) != 4:
        raise ValueError(f"stats deve ter 4 valores separados por /: {s!r}")
    return tuple(parse_num(p) for p in parts)  # type: ignore

# ---------- db.js read / write ----------

DB_OPEN_RE = re.compile(r"const COMPENDIO_DB\s*=\s*(\{.*\})\s*;\s*if",
                        re.DOTALL)

def load_db() -> tuple[str, str, dict]:
    """Retorna (header, footer, data). header+json+footer == arquivo original."""
    src = open(DB_PATH, "r", encoding="utf-8").read()
    m = DB_OPEN_RE.search(src)
    if not m:
        raise RuntimeError("db.js: bloco COMPENDIO_DB não encontrado")
    obj_text = m.group(1)
    data = json.loads(obj_text)
    header = src[:m.start(1)]
    footer = src[m.end(1):]
    return header, footer, data

def save_db(header: str, footer: str, data: dict) -> None:
    shutil.copyfile(DB_PATH, BACKUP_PATH)
    # Indentação 2 espaços para casar com o estilo atual
    body = json.dumps(data, ensure_ascii=False, indent=2)
    # Aumentar indent para alinhar com `const COMPENDIO_DB = `: o json.dumps usa
    # indent partindo da coluna 0 — o estilo atual usa 2 espaços para chaves
    # dentro do objeto raiz. json.dumps já produz isso, mas o objeto raiz começa
    # sem indent — aceitável. Reescrevemos preservando header/footer.
    with open(DB_PATH, "w", encoding="utf-8") as f:
        f.write(header + body + footer)

def next_id(items: list[dict]) -> int:
    return (max((it.get("id", 0) for it in items), default=0) + 1)

# ---------- builders ----------

def find_char_id(data: dict, key) -> int:
    if isinstance(key, int): return key
    s = str(key).strip().lower()
    for c in data["characters"]:
        if c["name"].lower() == s:
            return c["id"]
    # match parcial (primeira ocorrência)
    for c in data["characters"]:
        if s in c["name"].lower():
            return c["id"]
    raise ValueError(f"Personagem não encontrado: {key!r}")

def build_char(data: dict, raw: dict) -> dict:
    cid = next_id(data["characters"])
    data["characters"].append({"id": cid})  # placeholder reserva ID

    # Stats
    if "stats" in raw:
        poder, vel, res, tec = parse_stats(raw["stats"])
    else:
        poder = parse_num(raw.get("poder", 0))
        vel = parse_num(raw.get("velocidade", 0))
        res = parse_num(raw.get("resistencia", 0))
        tec = parse_num(raw.get("tecnica", 0))

    # Ki
    if "ki" in raw:
        ki_base = ki_max = parse_num(raw["ki"])
    else:
        ki_base = parse_num(raw.get("kiBase", poder))
        ki_max = parse_num(raw.get("kiMax", ki_base))

    # Forms → recalcula kiMax
    forms = raw.get("forms", [])
    if forms:
        max_mult = max(float(f.get("mult", 1)) for f in forms)
        max_mult = max(max_mult, 1.0)
        ki_max = ki_base * max_mult

    tecnicas = raw.get("tecnicas", [])
    if tecnicas and isinstance(tecnicas[0], (list, tuple)):
        tecnicas = [{"nome": t[0], "tipo": t[1]} for t in tecnicas]
    elif tecnicas and isinstance(tecnicas[0], str):
        tecnicas = [{"nome": t, "tipo": "Diversos"} for t in tecnicas]

    char = {
        "id": cid,
        "name": raw["name"],
        "raca": raw.get("raca", "Desconhecido"),
        "planeta": raw.get("planeta", "Desconhecido"),
        "saga": raw.get("saga", "Desconhecido"),
        "kiBase": ki_base,
        "kiMax": ki_max,
        "afiliacao": raw.get("afiliacao", "Independente"),
        "poder": poder,
        "velocidade": vel,
        "resistencia": res,
        "tecnica": tec,
        "bio": raw.get("bio", ""),
        "tecnicas": tecnicas,
    }
    # Preserva qualquer campo extra do payload (status, canon, planeta_origem, etc.)
    RESERVED = {"name","raca","planeta","saga","kiBase","kiMax","ki","afiliacao",
                "poder","velocidade","resistencia","tecnica","stats","bio",
                "tecnicas","forms","id"}
    for k, v in raw.items():
        if k not in RESERVED:
            char[k] = v
    # Substituir placeholder
    data["characters"][-1] = char

    # Cria transformações: Base + forms
    if forms:
        tid = next_id(data["transformacoes"])
        data["transformacoes"].append({
            "id": tid, "personagemId": cid,
            "nome": "Base", "multiplicador": 1,
            "descricao": "Forma padrão sem transformação",
            "status": "Oficial",
        })
        for f in forms:
            tid = next_id(data["transformacoes"])
            data["transformacoes"].append({
                "id": tid, "personagemId": cid,
                "nome": f["nome"],
                "multiplicador": float(f.get("mult", 1)),
                "descricao": f.get("desc", ""),
                "status": f.get("status", "Estimado"),
            })
    return char

def add_trans(data: dict, raw: dict) -> dict:
    pid = find_char_id(data, raw.get("char") or raw.get("personagem") or raw["personagemId"])
    tid = next_id(data["transformacoes"])
    entry = {
        "id": tid, "personagemId": pid,
        "nome": raw["nome"],
        "multiplicador": float(raw.get("mult", raw.get("multiplicador", 1))),
        "descricao": raw.get("desc", raw.get("descricao", "")),
        "status": raw.get("status", "Estimado"),
    }
    data["transformacoes"].append(entry)

    # Recalcula kiMax do personagem
    char = next(c for c in data["characters"] if c["id"] == pid)
    forms = [t for t in data["transformacoes"] if t["personagemId"] == pid]
    max_mult = max((t["multiplicador"] for t in forms), default=1)
    char["kiMax"] = char["kiBase"] * max(max_mult, 1)
    return entry

def add_mundo(data: dict, raw: dict) -> dict:
    mid = next_id(data["mundos"])
    entry = {
        "id": mid,
        "nome": raw["nome"],
        "tipo": raw.get("tipo", "Planeta"),
        "descricao": raw.get("descricao", raw.get("desc", "")),
        "populacao": raw.get("populacao", "Desconhecida"),
        "status": raw.get("status", "Ativo"),
        "sagaEstreia": raw.get("sagaEstreia", raw.get("saga", "Desconhecida")),
        "habitantes": raw.get("habitantes", []),
    }
    data["mundos"].append(entry)
    return entry

def add_tec(data: dict, raw: dict) -> dict:
    tid = next_id(data["tecnicas"])
    usuarios = raw.get("usuarios", [])
    # Não converte nomes para IDs aqui — o adapter trata como strings de nomes.
    entry = {
        "id": tid,
        "nome": raw["nome"],
        "tipo": raw.get("tipo", "Diversos"),
        "descricao": raw.get("descricao", raw.get("desc", "")),
        "usuarios": usuarios,
    }
    # Campos opcionais comuns
    for k in ("categoria", "potencial", "primeiraAparicao"):
        if k in raw: entry[k] = raw[k]
    data["tecnicas"].append(entry)
    return entry

# ---------- commands ----------

def cmd_add(path: str):
    if path == "-":
        payload = json.load(sys.stdin)
    else:
        payload = json.load(open(path, "r", encoding="utf-8"))

    header, footer, data = load_db()

    added = {"chars": 0, "trans": 0, "mundos": 0, "tecs": 0}
    for c in payload.get("chars", []):
        build_char(data, c); added["chars"] += 1
    for t in payload.get("trans", []):
        add_trans(data, t); added["trans"] += 1
    for m in payload.get("mundos", []):
        add_mundo(data, m); added["mundos"] += 1
    for k in payload.get("tecs", []):
        add_tec(data, k); added["tecs"] += 1

    save_db(header, footer, data)

    # Validação pós-escrita
    _h, _f, data2 = load_db()
    print(json.dumps({
        "adicionados": added,
        "totais": {
            "characters": len(data2["characters"]),
            "transformacoes": len(data2["transformacoes"]),
            "tecnicas": len(data2["tecnicas"]),
            "mundos": len(data2["mundos"]),
        },
        "proximos_ids": {
            "char": next_id(data2["characters"]),
            "trans": next_id(data2["transformacoes"]),
            "tec": next_id(data2["tecnicas"]),
            "mundo": next_id(data2["mundos"]),
        },
        "backup": os.path.relpath(BACKUP_PATH),
    }, ensure_ascii=False, indent=2))

def _find_one(items: list[dict], name_field: str, key) -> dict | None:
    if isinstance(key, int):
        return next((x for x in items if x.get("id") == key), None)
    s = str(key).strip().lower()
    # exato primeiro, depois parcial
    for it in items:
        if it.get(name_field, "").lower() == s:
            return it
    for it in items:
        if s in it.get(name_field, "").lower():
            return it
    return None

def cmd_set(path: str):
    if path == "-":
        payload = json.load(sys.stdin)
    else:
        payload = json.load(open(path, "r", encoding="utf-8"))
    header, footer, data = load_db()
    report = {"updated": [], "not_found": []}
    _do_set(data, payload, report)
    save_db(header, footer, data)
    _emit(report, data)

SECTIONS = [
    ("chars",  "characters",     "name"),
    ("trans",  "transformacoes", "nome"),
    ("tecs",   "tecnicas",       "nome"),
    ("mundos", "mundos",         "nome"),
]

def _do_rename(data: dict, payload: dict, report: dict) -> None:
    for input_key, db_key, name_field in SECTIONS:
        for upd in payload.get(input_key, []):
            key = upd.get("id") or upd.get(name_field) or upd.get("name")
            new_name = upd.get("new_name") or upd.get("new_nome")
            if not new_name:
                report["errors"].append({"rename": f"{key}: faltando new_name"})
                continue
            it = _find_one(data[db_key], name_field, key)
            if it is None:
                report["not_found"].append({"rename_" + input_key: key})
                continue
            old = it[name_field]
            it[name_field] = new_name
            report["renamed"].append({input_key: f"{old} -> {new_name}", "id": it["id"]})

def _do_remove(data: dict, payload: dict, report: dict) -> None:
    for input_key, db_key, name_field in SECTIONS:
        for key in payload.get(input_key, []):
            it = _find_one(data[db_key], name_field, key)
            if it is None:
                report["not_found"].append({"remove_" + input_key: key})
                continue
            data[db_key].remove(it)
            report["removed"].append({input_key: it[name_field], "id": it["id"]})
            # Cascata: ao remover personagem, remover transformações dele
            if db_key == "characters":
                cid = it["id"]
                cascaded = [t for t in data["transformacoes"] if t.get("personagemId") == cid]
                for t in cascaded:
                    data["transformacoes"].remove(t)
                    report["removed"].append({"trans (cascata)": t["nome"], "id": t["id"]})

def cmd_remove(path: str):
    payload = _load_payload(path)
    header, footer, data = load_db()
    report = {"removed": [], "not_found": [], "errors": []}
    _do_remove(data, payload, report)
    save_db(header, footer, data)
    _emit(report, data)

def cmd_rename(path: str):
    payload = _load_payload(path)
    header, footer, data = load_db()
    report = {"renamed": [], "not_found": [], "errors": []}
    _do_rename(data, payload, report)
    save_db(header, footer, data)
    _emit(report, data)

def cmd_apply(path: str):
    payload = _load_payload(path)
    header, footer, data = load_db()
    report = {"removed": [], "renamed": [], "updated": [], "added": [],
              "not_found": [], "errors": []}
    # Ordem: remove → rename → set → add
    if "remove" in payload: _do_remove(data, payload["remove"], report)
    if "rename" in payload: _do_rename(data, payload["rename"], report)
    if "set" in payload:    _do_set(data, payload["set"], report)
    if "add" in payload:    _do_add(data, payload["add"], report)
    save_db(header, footer, data)
    _emit(report, data)

def _load_payload(path: str) -> dict:
    if path == "-":
        return json.load(sys.stdin)
    return json.load(open(path, "r", encoding="utf-8"))

def _emit(report: dict, data: dict) -> None:
    report["totais"] = {k: len(data[k]) for k in ("characters","transformacoes","tecnicas","mundos")}
    print(json.dumps(report, ensure_ascii=False, indent=2))

def _do_set(data: dict, payload: dict, report: dict) -> None:
    touched_chars = set()  # personagens cuja kiMax precisa de recálculo
    for input_key, db_key, name_field in SECTIONS:
        for upd in payload.get(input_key, []):
            key = upd.get("id") or upd.get(name_field) or upd.get("name")
            it = _find_one(data[db_key], name_field, key)
            if it is None:
                report["not_found"].append({"set_" + input_key: key})
                continue
            for k, v in upd.items():
                if k in ("id", "name", "nome"):
                    continue
                it[k] = v
                # Se mudou multiplicador de uma transformação, marcar char para recalc
                if db_key == "transformacoes" and k in ("multiplicador", "mult"):
                    touched_chars.add(it["personagemId"])
                # Se mudou kiBase de um char, marcar para recalc
                if db_key == "characters" and k == "kiBase":
                    touched_chars.add(it["id"])
            report["updated"].append({input_key: it[name_field], "id": it["id"]})
    # Recalcula kiMax dos personagens afetados
    for cid in touched_chars:
        char = next((c for c in data["characters"] if c["id"] == cid), None)
        if not char: continue
        forms = [t for t in data["transformacoes"] if t["personagemId"] == cid]
        max_mult = max((t["multiplicador"] for t in forms), default=1)
        new_max = char["kiBase"] * max(max_mult, 1)
        if new_max != char.get("kiMax"):
            report.setdefault("recalc_kiMax", []).append(
                {"id": cid, "name": char["name"],
                 "from": char.get("kiMax"), "to": new_max})
            char["kiMax"] = new_max

def _do_add(data: dict, payload: dict, report: dict) -> None:
    for c in payload.get("chars", []):
        x = build_char(data, c); report["added"].append({"chars": x["name"], "id": x["id"]})
    for t in payload.get("trans", []):
        x = add_trans(data, t); report["added"].append({"trans": x["nome"], "id": x["id"]})
    for m in payload.get("mundos", []):
        x = add_mundo(data, m); report["added"].append({"mundos": x["nome"], "id": x["id"]})
    for k in payload.get("tecs", []):
        x = add_tec(data, k); report["added"].append({"tecs": x["nome"], "id": x["id"]})

def cmd_validate():
    """Checa integridade do db.js e referências de imagem no db-adapter.js.
    Sai com código 1 se houver erros (0 se só avisos ou tudo OK)."""
    import re as _re
    _h, _f, data = load_db()
    errors, warnings = [], []

    # 1) IDs duplicados
    for key in ("characters", "transformacoes", "tecnicas", "mundos"):
        seen = {}
        for x in data.get(key, []):
            i = x.get("id")
            if i in seen:
                errors.append(f"[{key}] id duplicado: {i} ({x.get('name') or x.get('nome')})")
            seen[i] = 1

    # 2) Transformações órfãs (personagemId inexistente)
    cids = {c["id"] for c in data["characters"]}
    cname = {c["id"]: c["name"] for c in data["characters"]}
    for t in data["transformacoes"]:
        if t.get("personagemId") not in cids:
            errors.append(f"[trans {t.get('id')}] '{t.get('nome')}' aponta para personagemId inexistente: {t.get('personagemId')}")

    # 3) Invariante kiMax == kiBase × max(multiplicador)
    from collections import defaultdict as _dd
    mult = _dd(list)
    for t in data["transformacoes"]:
        mult[t["personagemId"]].append(t.get("multiplicador", 1) or 1)
    for c in data["characters"]:
        mx = max(mult.get(c["id"], [1]))
        exp = round((c.get("kiBase", 0) or 0) * mx)
        got = c.get("kiMax", 0) or 0
        if abs(exp - got) > max(1, exp * 0.0001):
            errors.append(f"[{c['name']}] kiMax={got} mas kiBase×maxMult={exp} (kiBase={c.get('kiBase')}, maxMult={mx})")

    # 4) kiBase == poder (regra do CLAUDE.md) — apenas aviso
    for c in data["characters"]:
        if (c.get("kiBase", 0) or 0) != (c.get("poder", 0) or 0):
            warnings.append(f"[{c['name']}] kiBase({c.get('kiBase')}) != poder({c.get('poder')})")

    # 5) Referências de imagem quebradas no db-adapter.js
    base = os.path.dirname(os.path.abspath(__file__))
    adapter = os.path.join(base, "db-adapter.js")
    if os.path.exists(adapter):
        a = open(adapter, encoding="utf-8").read()
        def _block(name):
            m = _re.search(name + r"\s*=\s*\{(.*?)\};", a, _re.S)
            return m.group(1) if m else ""
        for fname in _re.findall(r":\s*\"([^\"]+\.png)\"", _block("const IMG_MAP")):
            if not os.path.exists(os.path.join(base, "images", fname)):
                errors.append(f"[IMG_MAP] arquivo inexistente: images/{fname}")
        for fname in _re.findall(r":\s*'([^']+\.png)'", _block("const TRANS_IMG_MAP")):
            if not os.path.exists(os.path.join(base, "images", "transformations", fname)):
                errors.append(f"[TRANS_IMG_MAP] arquivo inexistente: images/transformations/{fname}")
        for fname in _re.findall(r":\s*'([^']+\.png)'", _block("const MUNDO_IMG_MAP")):
            if not os.path.exists(os.path.join(base, "images", "worlds", fname)):
                errors.append(f"[MUNDO_IMG_MAP] arquivo inexistente: images/worlds/{fname}")
        # Personagens sem imagem mapeada (aviso)
        img_keys = set(_re.findall(r"\"([^\"]+)\"\s*:", _block("const IMG_MAP")))
        for c in data["characters"]:
            if c["name"] not in img_keys:
                warnings.append(f"[sem imagem] {c['name']} (id {c['id']})")

    print(json.dumps({
        "ok": not errors,
        "erros": errors,
        "avisos": warnings,
        "resumo": {"erros": len(errors), "avisos": len(warnings)}
    }, ensure_ascii=False, indent=2))
    sys.exit(1 if errors else 0)

def cmd_inspect():
    _h, _f, data = load_db()
    print(json.dumps({
        "totais": {k: len(data[k]) for k in ("characters","transformacoes","tecnicas","mundos")},
        "proximos_ids": {
            "char": next_id(data["characters"]),
            "trans": next_id(data["transformacoes"]),
            "tec": next_id(data["tecnicas"]),
            "mundo": next_id(data["mundos"]),
        }
    }, ensure_ascii=False, indent=2))

def cmd_find(query: str):
    _h, _f, data = load_db()
    q = query.lower()
    hits = {}
    for key, field in (("characters","name"), ("transformacoes","nome"),
                       ("tecnicas","nome"), ("mundos","nome")):
        hits[key] = [{"id":x["id"], field:x[field]} for x in data[key]
                     if q in x[field].lower()]
    print(json.dumps(hits, ensure_ascii=False, indent=2))

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(0)
    cmd = sys.argv[1]
    if cmd == "add":
        cmd_add(sys.argv[2] if len(sys.argv) > 2 else "-")
    elif cmd == "set":
        cmd_set(sys.argv[2] if len(sys.argv) > 2 else "-")
    elif cmd == "remove":
        cmd_remove(sys.argv[2] if len(sys.argv) > 2 else "-")
    elif cmd == "rename":
        cmd_rename(sys.argv[2] if len(sys.argv) > 2 else "-")
    elif cmd == "apply":
        cmd_apply(sys.argv[2] if len(sys.argv) > 2 else "-")
    elif cmd == "inspect":
        cmd_inspect()
    elif cmd == "validate":
        cmd_validate()
    elif cmd == "find":
        cmd_find(" ".join(sys.argv[2:]))
    elif cmd in ("-h","--help","help"):
        print(__doc__)
    else:
        print(f"Comando desconhecido: {cmd}\n"); print(__doc__); sys.exit(2)

if __name__ == "__main__":
    main()
