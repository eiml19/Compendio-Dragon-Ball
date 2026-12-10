#!/usr/bin/env python3
"""
image_tool.py — Baixador e mapeador de imagens para o Compêndio Z.

Lê um manifesto JSON com pares nome→URL, baixa cada imagem, salva com slug
correto em images/ ou images/transformations/, valida o conteúdo, e atualiza
IMG_MAP / TRANS_IMG_MAP no db-adapter.js — tudo numa única operação atômica.

USO:
  python image_tool.py suggest               # imprime manifesto vazio com
                                             # TODOS os personagens/transformações
                                             # sem imagem (cola URLs e devolve)
  python image_tool.py suggest > pending.json
  python image_tool.py fetch manifest.json   # baixa + valida + atualiza adapter
  python image_tool.py fetch -               # lê manifesto de stdin
  python image_tool.py audit                 # quantos faltam, listados
  python image_tool.py remap                 # só atualiza IMG_MAP a partir
                                             # dos arquivos já em images/

FORMATO manifesto.json:
{
  "chars": {
    "Jaco":               "https://exemplo.com/jaco.png",
    "Evil Boo":           "https://exemplo.com/evil-boo.png",
    "Tao Pai Pai":        {"url":"https://...","slug":"tao-pai-pai.png"},
    "Algum":              {"url":"https://...","obj_pos":"center 20%"}
  },
  "trans": {
    "171":                "https://exemplo.com/gamma2-sacrificio.png",
    "Autossacrifício Heroico": "https://..."   // aceita id OR nome de transf.
  }
}

NOTAS:
  - URLs podem apontar para PNG/JPG/WEBP. Convertemos JPG/WEBP para PNG via
    Pillow se disponível; senão salvamos o formato baixado mas trocamos
    extensão (renderização HTML aceita).
  - Validação: arquivo > 1 KB, magic bytes batem com PNG/JPG/WEBP.
  - O slug default segue a convenção: lowercase, espaços → '-', acentos
    removidos, "Androide 17" → "android-17.png", etc. (matcha CLAUDE.md).
  - Backup do db-adapter.js antes de modificar: db-adapter.backup.js
  - Não sobrescreve mapeamentos pré-existentes a menos que --force seja passado.
"""
from __future__ import annotations
import json, os, re, sys, shutil, urllib.request, urllib.error, unicodedata
from typing import Any
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT, "db.js")
ADAPTER_PATH = os.path.join(ROOT, "db-adapter.js")
ADAPTER_BACKUP = os.path.join(ROOT, "db-adapter.backup.js")
IMG_DIR = os.path.join(ROOT, "images")
TRANS_DIR = os.path.join(ROOT, "images", "transformations")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
MAGIC = {
    b"\x89PNG\r\n\x1a\n": "png",
    b"\xff\xd8\xff": "jpg",
    b"GIF87a": "gif", b"GIF89a": "gif",
    b"RIFF": "webp",  # checagem secundária para WEBP (precisa olhar offset 8)
}

# ---------- helpers ----------

def slugify(name: str) -> str:
    """Converte 'Tao Pai Pai' -> 'tao-pai-pai'; 'Androide 17' -> 'android-17'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    s = s.lower()
    # Casos especiais consistentes com IMG_MAP existente
    s = s.replace("androide ", "android-")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s

def load_db() -> dict:
    src = open(DB_PATH, "r", encoding="utf-8").read()
    m = re.search(r"const COMPENDIO_DB\s*=\s*(\{.*\})\s*;\s*if", src, re.DOTALL)
    return json.loads(m.group(1))

def load_adapter() -> tuple[str, dict, dict]:
    src = open(ADAPTER_PATH, "r", encoding="utf-8").read()
    # Regex robusta: aceita qualquer whitespace antes do `};` (a versão antiga
    # exigia `\n  };` exato, o que quebrava se a edição manual removia a quebra).
    img_match = re.search(r"const IMG_MAP\s*=\s*\{([\s\S]*?)\}\s*;", src)
    trans_match = re.search(r"const TRANS_IMG_MAP\s*=\s*\{([\s\S]*?)\}\s*;", src)
    if not img_match or not trans_match:
        raise RuntimeError("Não encontrei IMG_MAP / TRANS_IMG_MAP em db-adapter.js")
    img = dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', img_match.group(1)))
    trans = {int(k): v for k, v in re.findall(r"(\d+)\s*:\s*'([^']+)'", trans_match.group(1))}
    return src, img, trans

def save_adapter(new_src: str) -> None:
    shutil.copyfile(ADAPTER_PATH, ADAPTER_BACKUP)
    open(ADAPTER_PATH, "w", encoding="utf-8").write(new_src)

def update_adapter_maps(src: str, img: dict, trans: dict) -> str:
    # Reconstrói IMG_MAP preservando ordem alfabética por nome
    ordered = sorted(img.items())
    body = ",\n".join(f'    "{n}": "{f}"' for n, f in ordered)
    new_img_block = f"const IMG_MAP = {{\n{body}\n  }};"
    src = re.sub(r"const IMG_MAP\s*=\s*\{[\s\S]*?\}\s*;", new_img_block, src, count=1)

    # Reconstrói TRANS_IMG_MAP em ordem numérica, 4 por linha (estilo atual)
    items = sorted(trans.items())
    lines = []
    for i in range(0, len(items), 4):
        chunk = items[i:i+4]
        lines.append("    " + ", ".join(f"{k}: '{v}'" for k, v in chunk))
    new_trans_block = f"const TRANS_IMG_MAP = {{\n" + ",\n".join(lines) + "\n  };"
    src = re.sub(r"const TRANS_IMG_MAP\s*=\s*\{[\s\S]*?\}\s*;", new_trans_block, src, count=1)
    return src

def detect_format(data: bytes) -> str | None:
    for sig, fmt in MAGIC.items():
        if data.startswith(sig):
            if fmt == "webp":
                if data[8:12] == b"WEBP": return "webp"
                continue
            return fmt
    return None

def download(url: str, timeout: int = 30) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                "Accept": "image/*,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if len(data) < 1024:
        raise ValueError(f"Arquivo muito pequeno ({len(data)} bytes) — provavelmente erro")
    fmt = detect_format(data)
    if not fmt:
        raise ValueError(f"Formato não reconhecido (primeiros bytes: {data[:8]!r})")
    return data, fmt

def try_convert_to_png(data: bytes, fmt: str) -> bytes:
    """Se Pillow estiver disponível, converte para PNG. Senão devolve original."""
    if fmt == "png":
        return data
    try:
        from PIL import Image
        from io import BytesIO
        img = Image.open(BytesIO(data))
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
        else:
            img = img.convert("RGB")
        out = BytesIO()
        img.save(out, format="PNG", optimize=True)
        return out.getvalue()
    except ImportError:
        return data

# ---------- bulk (autônomo via wikis públicas) ----------

# Mapeamento PT (db.js) -> nome canônico EN usado nas URLs de wiki.
# Quem não está aqui usa o próprio name com espaços->underscore.
PT_TO_EN_NAME = {
    # Forma renomeada / fundida
    "Evil Boo": "Evil_Buu",
    "Majin Boo Gordo (Boo Gordo)": "Majin_Buu",
    # Trunks distinção
    "Trunks do Futuro": "Future_Trunks",
    "Trunks (Criança)": "Trunks",
    # Mai
    "Mai (Presente)": "Mai",
    "Mai (Futuro)": "Future_Mai",
    # Família
    "Vovô Gohan": "Grandpa_Gohan",
    "Vovó Uranai": "Fortuneteller_Baba",
    # Reis e mestres
    "Mestre Karin": "Korin",
    "Mestre Tsuru": "Master_Shen",
    "Tao Pai Pai": "Mercenary_Tao",
    "Piccolo Daimaoh": "King_Piccolo",
    "Rei Cutelo (Gyumao)": "Ox-King",
    "Rei Cold": "King_Cold",
    "Rei Vegeta": "King_Vegeta",
    "Rei Yemma (Enma Daioh)": "King_Yemma",
    "Senhor Kaioh do Norte": "King_Kai",
    "Grande Senhor Kaio": "Grand_Kai",
    "Kaioshin do Leste / Shin": "Supreme_Kai",
    "Velho Kaioshin (Elder Kai)": "Old_Kai",
    "Grande Kaioshin": "Grand_Supreme_Kai",
    "Kaioshin do Sul": "South_Supreme_Kai",
    "Kaioshin de Kibito (Kibito Kai)": "Kibito_Kai",
    "Guru (Grande Ancião)": "Grand_Elder_Guru",
    "Sr. Popo": "Mr._Popo",
    # Red Ribbon
    "Comandante Red": "Commander_Red",
    "General Blue": "General_Blue",
    "Conselheiro Black": "Staff_Officer_Black",
    "Dr. Gero": "Dr._Gero",
    "Dr. Hedo": "Dr._Hedo",
    # Androides numerados ficam direto (Androide_8 -> Android_8 via slugify)
    "Androide 8": "Android_8",
    "Androide 13": "Android_13",
    "Androide 14": "Android_14",
    "Androide 15": "Android_15",
    # Saiyajins
    "Bardock": "Bardock",
    "Tora": "Tora",
    "Fasha": "Fasha",
    "Shugesh": "Shugesh",
    "Borgos": "Borgos",
    "Gine": "Gine",
    "Tarble": "Tarble",
    "Turles (Tullece)": "Turles",
    # Forças Ginyu
    "Capitão Ginyu": "Captain_Ginyu",
    "Rikum": "Recoome",
    # Freeza family
    "Tartaruga": "Master_Roshi%27s_turtle",
    # DBS deuses
    "Bills": "Beerus",
    "Vermoud (Belmod)": "Belmod",
    "Cabba / Kyabe": "Cabba",
    "Paikuhan (Pikkon)": "Pikkon",
    "Zamasu Fundido": "Fused_Zamasu",
    "Zeno-Sama": "Zen-Oh",
    "Grande Sacerdote / Daishinkan": "Grand_Priest",
    # Filmes / specials
    "Lorde Slug": "Lord_Slug",
    "Hirudegarn (1ª Forma)": "Hirudegarn",
    "Janemba": "Janemba",
    "Patriarca Moori": "Moori",
    "Saibaiman": "Saibaman",
    # Dragões malignos GT
    "Nuova Shenron (Shenron do Fogo)": "Nuova_Shenron",
    "Eis Shenron (Shenron do Gelo)": "Eis_Shenron",
    "Oceanus Shenron": "Princess_Oto",
    # Outros
    "Mr. Satan / Mr. Satan": "Mr._Satan",
    "Sr. Satan / Mr. Satan": "Mr._Satan",
    "Mestre Kame": "Master_Roshi",
    "Freeza": "Frieza",
    "Kuririn": "Krillin",
    "Tenshinhan": "Tien_Shinhan",
    "Chaos": "Chiaotzu",
    "Chi-Chi": "Chi-Chi",
    "Yajirobe": "Yajirobe",
    "Shenlong": "Shenron",
    # Dragões novos
    "Porunga": "Porunga",
    "Super Shenlong": "Super_Shenron",
    "Toronbo": "Toronbo",
    "Shenlong Vermelho (Ultimate Shenron)": "Ultimate_Shenron",
    "Shenlong Negro (Black Smoke Shenron)": "Black_Smoke_Shenron",
    "Porunga Demoníaco (Daima)": "Demon_Realm_Dragon_Balls",
    # Heeters
    "Elec": "Elec",
    "Macki": "Macki",
    "Oil": "Oil",
    # U-anjos
    "Cus": "Cus",
    "Mojito": "Mojito",
    "Awamo": "Awamo",
    "Cucatail": "Cukatail",
    "Korn": "Korn",
    "Martinu": "Martinu",
    "Campari": "Campari",
    "Cognac": "Cognac",
    "Sour": "Sour",
    "Vados": "Vados",
    # Destruidores
    "Iwan": "Iwne",
    "Arak": "Arak",
    "Liquiir": "Liquiir",
    "Giin": "Giin",
    "Quitela": "Quitela",
    "Helles": "Heles",
    "Sidra": "Sidra",
    # Shinjins
    "Anat": "Anat",
    "Pell": "Pell",
    "Ea": "Ea",
    "Kuru": "Kuru",
    "Iru": "Iru",
    "Roh": "Roh",
    "Ugg": "Ugg",
    "Marcarita": "Marcarita",
    # DBS / Granolah
    "Granolah": "Granolah",
    "Gas": "Gas",
    "Merus": "Merus",
    "Moro": "Moro",
    "Seven-Three": "Seven-Three",
    "Saganbo": "Saganbo",
    "Cheelai": "Cheelai",
    "Lemo": "Lemo",
    # U6
    "Botamo": "Botamo",
    "Auta Magetta": "Auta_Magetta",
    "Saonel": "Saonel",
    "Pirina": "Pirina",
    "Hit": "Hit",
    "Frost": "Frost",
    "Caulifla": "Caulifla",
    "Kale": "Kale",
    "Kefla": "Kefla",
    # U9
    "Bergamo": "Bergamo",
    "Basil": "Basil",
    "Lavender": "Lavender",
    # U2
    "Brianne de Chateau": "Brianne_de_Chateau",
    "Sanka Kuu": "Sanka_Ku",
    "Suu Rose": "Su_Roas",
    # U3
    "Anilaza": "Anilaza",
    "Paparoni": "Paparoni",
    "Catopesra": "Catopesra",
    "Maji Kayo": "Maji_Kayo",
    # U10
    "Obni": "Obni",
    # U4
    "Ganos": "Ganos",
    # Toppo & Jiren universe
    "Toppo": "Toppo",
    "Dyspo": "Dyspo",
    "Jiren": "Jiren",
    "Whis": "Whis",
    # Cell
    "Cell Max": "Cell_Max",
    "Gamma 1": "Gamma_1",
    "Gamma 2": "Gamma_2",
    "Magenta": "Magenta",
    "Carmine": "Carmine",
    # Saqueadores GT
    "Baby": "Baby_(Dragon_Ball)",
    "Super Androide 17": "Super_17",
    "Omega Shenron": "Syn_Shenron",
    "Dr. Myuu": "Dr._Myuu",
    "General Rilldo": "General_Rilldo",
    "Giru": "Giru",
    "Ledgic": "Ledgic",
    "Pan": "Pan_(Dragon_Ball)",
    # Outros
    "Mira": "Mira_(Dragon_Ball)",
    "Towa": "Towa",
    "Babidi": "Babidi",
    "Dabura": "Dabura",
    "Bibidi": "Bibidi",
    "Gohan do Futuro": "Future_Gohan",
    "Pilaf": "Pilaf",
    "Mai (Futuro)": "Future_Mai",
    "Shu": "Shu",
    "Lunch": "Launch",
    "Oolong": "Oolong",
    "Puar": "Puar",
    "Mutaito": "Mutaito",
    "Cymbal": "Cymbal",
    "Piano": "Piano",
    "Drum": "Drum",
    "Tamboline": "Tambourine",
    "Spopovich": "Spopovich",
    "Yamu": "Yamu",
    "Pui Pui": "Pui_Pui",
    "Yakon": "Yakon",
    "Zangya": "Zangya",
    "Bojack": "Bojack",
    "Kogu": "Kogu",
    "Bido": "Bido",
    "Bujin": "Bujin",
    "Salza": "Salza",
    "Neiz": "Neiz",
    "Dore": "Dore",
    "Chilled": "Chilled",
    "Cooler": "Cooler",
    "Metal Cooler": "Meta-Cooler",
    "Hatchiyack": "Hatchiyack",
    "Hoi": "Hoi",
    "Tapion": "Tapion",
    "Minotia": "Minotia",
    "Dr. Wheelo": "Dr._Wheelo",
    "Garlic Jr.": "Garlic_Jr.",
    "Paragus": "Paragus",
    "Cui": "Cui",
    "Zarbon": "Zarbon",
    "Dodoria": "Dodoria",
    "Burter": "Burter",
    "Jeice": "Jeice",
    "Guldo": "Guldo",
    "Appule": "Appule",
    "Tagoma": "Tagoma",
    "Shisami": "Shisami",
    "Sorbet": "Sorbet",
    "Monaka": "Monaka",
    "Zuno": "Zuno",
    "Nail": "Nail",
    "Dende": "Dende",
    "Bulma": "Bulma",
    "Videl": "Videl",
    "Goku Jr.": "Goku_Jr.",
    "Vegeta Jr.": "Vegeta_Jr.",
    "Goku Black": "Goku_Black",
    "Goten": "Goten",
    "Gotenks": "Gotenks",
    "Gogeta": "Gogeta",
    "Vegito": "Vegito",
    "Raditz": "Raditz",
    "Nappa": "Nappa",
    "Yamcha": "Yamcha",
    "Kami-Sama": "Kami",
    "Olibu": "Olibu",
    "Fazendeiro": "East_City_farmer",
    "Aka": "Aka",
    "Abo": "Abo",
    "Kado": "Kado",
    "Nam": "Nam",
    "Bora": "Bora",
    "Upa": "Upa",
    "Pirozhki": None,        # sem página dedicada — pula
    "Personagem 117": None,  # placeholder fictício
    "Jaco": "Jaco",
    # Dragon Ball Daima
    "Glorio": "Glorio",
    "Rei Gomah": "Gomah",
    "Degesu": "Degesu",
    "Dra. Arinsu": "Arinsu",
    "Panzy": "Panzy",
    "Neva": "Neva",
    "Tamagami Nº 1": "Tamagami_No._1",
    "Tamagami Nº 2": "Tamagami_No._2",
    "Tamagami Nº 3": "Tamagami_No._3",
    "Rei Kadan": "Kadan",
    "Son Goku (Mini)": "Goku",
    "Vegeta (Mini)": "Vegeta",
    "Piccolo (Mini)": "Piccolo",
    "Supremo Senhor Kaioh / Shin (Mini)": "Supreme_Kai",
    "Senhor Warp": "Mr._Warp",
    "Hybis": "Hybis",
    "Marba": "Marba",
    "Majin Kyu": "Kyu",
    "Majin Duu": "Duu",
}

# Mapeamento para transformações comuns que têm páginas dedicadas.
# Chave é o nome (case-insensitive, lowercase) — valor é o slug da wiki.
TRANS_NAME_TO_EN = {
    "super saiyajin": "Super_Saiyan",
    "super saiyajin (filler)": "Super_Saiyan_(Filler)",
    "oozaru (grande macaco)": "Great_Ape",
    "shiyo-ken (quatro braços)": "Multi-Form",
    "instinto superior dominado (avatar de energia)": "Ultra_Instinct",
    "forma final (5ª)": "Cooler_Final_Form",
    "fruta da árvore do poder": "Fruit_of_the_Tree_of_Might",
    "super androide 13": "Super_Android_13",
    "majuub": "Majuub",
    "forma monstro": "Monster_Form",
    "ribrianne": "Ribrianne",
    "super ribrianne": "Super_Ribrianne",
    "ribrianne infinite love (gigante)": "Infinite_Love_Cannon",
    "kakunsa": "Kakunsa",
    "roasie": "Roasie",
    "forma pássaro": "Bird_Form",
    "ciborgue": "Cyborg_Tao",
    "forma gigante (super garlic)": "Super_Garlic_Jr.",
    "forma full power": "Full_Power",
    "forma gigante absorvida": "Wolfgang_Pressure",
    "modo drogado (roxa)": "Wolfgang_Penetrator",
    "modo s (velocidade)": "S_Mode",
    "modo b (bruto)": "B_Mode",
    "modo u (supremo)": "U_Mode",
    "cópia ativa": "Seven-Three",
    "hipertrofia mágica": "Saganbo",
    "gárgula real": "Princess_Oto",
    "gigantificação elétrica": "Rage_Shenron",
    "assimilação de hospedeiro": "Naturon_Shenron",
    "fundido com a terra": "Earth_Absorbed_Moro",
    "full power": "Full_Power",
    "full power (max power)": "Max_Power",
    "forma idosa (energia drenada)": "Old_Moro",
    "forma jovem": "Young_Moro",
    "ferido": "Wounded_Cell_Max",
    "forma gorda (fat janemba)": "Fat_Janemba",
    "super herói": "Super_Hero",
    "corpo modificado": "Cyborg_Magenta",
    "mortal (pós-patrulha)": "Mortal_Merus",
    "o mais poderoso do universo": "Strongest_in_the_Universe",
    "fruta da árvore do poder": "Fruit_of_the_Tree_of_Might",
    "primeira forma": "Frost_First_Form",
    "forma de ataque (intermediária)": "Frost_Assault_Form",
    "corpo de goku (limitado)": "Goku-Ginyu",
    "corpo de tagoma": "Tagoma-Ginyu",
    "base controlada": "Broly_(DBS)",
    "base vegito": "Vegito",
    "base gogeta": "Gogeta",
    "base gotenks": "Gotenks",
    "base (corpo de goku com alma de zamasu)": "Goku_Black",
    "autossacrifício heroico": "Gamma_2",
    "divisão celular (7 dragões malignos)": "Shadow_Dragons",
    "fórmula sexta": "Seven-Three",
}

# 4 wikis (Open Graph image em todas). Cada uma tem prefixo de wiki próprio.
SOURCES = [
    ("dbfandom",  "https://dragonball.fandom.com/wiki/"),
    ("dbsfandom", "https://dragonballsuper.fandom.com/wiki/"),
    ("dbu",       "https://dragonballuniverse.fandom.com/wiki/"),
    ("wikipedia", "https://en.wikipedia.org/wiki/"),
]

OG_IMAGE_RE = re.compile(
    r'<meta\s+(?:property|name)=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
    re.IGNORECASE)

# Hashes MD5 de imagens "default" / "cast collage" das wikis que aparecem
# para múltiplas páginas e não representam o personagem específico.
# Detectados rodando bulk e identificando arquivos duplicados em images/.
import hashlib
BLOCKED_HASHES = {
    "aab2c237ac96d5672df353b3d4d74c28",  # Wikipedia "Dragon_Ball_Cast.PNG" (Jaco, Garlic Jr, etc.)
    "fe0634f86b33e8f838752f6c52368d6f",  # Wikipedia collage Shadow Dragons (4 shenrons GT)
    "83414530bfb079673db7aa9701b2ce30",  # Wikipedia collage Red Ribbon (Blue + Tao)
    "a9a2efb22f74cf4086a8d0515e641e6e",  # Bardock crew collage (Borgos, Shugesh)
}

# Substring de URLs sabidamente genéricas — bloqueio antes mesmo de baixar.
BLOCKED_URL_SUBSTRINGS = (
    "Dragon_Ball_Cast",
    "Wikipedia-logo",
    "Wiki.png",
)

def _candidates_for(name: str, is_trans: bool=False) -> list[str]:
    """Gera variações de slug para tentar nas wikis."""
    cands = []
    if is_trans:
        en = TRANS_NAME_TO_EN.get(name.lower())
        if en: cands.append(en)
    else:
        en = PT_TO_EN_NAME.get(name)
        if en is None and name in PT_TO_EN_NAME:
            return []  # mapeado explicitamente para None (pular)
        if en: cands.append(en)
    # Slug do próprio nome — limpo, com underscores
    raw = name
    # Remove parênteses de desambiguação local: "Trunks (Criança)" -> "Trunks"
    bare = re.sub(r"\s*\([^)]*\)", "", raw).strip()
    if bare and bare != raw:
        cands.append(bare.replace(" ", "_"))
    cands.append(raw.replace(" ", "_"))
    # Variações com Wikipedia disambiguator
    if not is_trans:
        cands.append(f"{(en or bare or raw).split('_')[0]}_(Dragon_Ball)")
    # Dedup mantendo ordem
    seen = set(); out = []
    for c in cands:
        if c and c not in seen:
            seen.add(c); out.append(c)
    return out

def _try_one_url(url: str, timeout: int=20) -> tuple[bytes, str] | None:
    """Faz HEAD/GET na página e extrai og:image, depois baixa essa imagem."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                    "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            html = r.read(200_000).decode("utf-8", errors="ignore")
        m = OG_IMAGE_RE.search(html)
        if not m: return None
        img_url = m.group(1).replace("&amp;", "&")
        # Pré-filtro por URL: rejeita collages/logos sabidamente genéricos
        if any(s in img_url for s in BLOCKED_URL_SUBSTRINGS):
            return None
        # Fandom serve via /revision/latest com query params; remove pra pegar arquivo limpo
        clean = re.sub(r"/revision/.*$", "", img_url)
        for u in (clean, img_url):
            try:
                data_bytes, fmt = download(u)
                # Pós-filtro por hash: rejeita conteúdo idêntico a um conhecido
                h = hashlib.md5(data_bytes).hexdigest()
                if h in BLOCKED_HASHES:
                    return None
                return data_bytes, fmt
            except Exception:
                continue
    except urllib.error.HTTPError as e:
        return None
    except Exception:
        return None
    return None

import time
def _resolve_image(name: str, is_trans: bool=False) -> tuple[bytes, str, str, str] | None:
    """Tenta cada (fonte, candidato) até achar. Retorna (bytes, fmt, source, url)."""
    cands = _candidates_for(name, is_trans=is_trans)
    if not cands: return None
    for src_name, base_url in SOURCES:
        for slug in cands:
            url = base_url + urllib.request.quote(slug, safe="_()-.%/")
            result = _try_one_url(url)
            if result is not None:
                data_bytes, fmt = result
                return data_bytes, fmt, src_name, url
            time.sleep(0.4)
    return None

def cmd_bulk(phase: str="all", force: bool=False):
    data = load_db()
    adapter_src, img_map, trans_map = load_adapter()
    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(TRANS_DIR, exist_ok=True)

    report = {"baixados": [], "sem_mapeamento": [], "erros": [],
              "por_fonte": {s[0]: 0 for s in SOURCES}}

    targets_chars = []
    targets_trans = []
    if phase in ("chars", "all"):
        targets_chars = [c for c in data["characters"]
                         if force or c["name"] not in img_map]
    if phase in ("trans", "all"):
        targets_trans = [t for t in data["transformacoes"]
                         if t["nome"].lower() != "base" and (force or t["id"] not in trans_map)]

    print(f"[bulk] phase={phase}  chars_alvo={len(targets_chars)}  trans_alvo={len(targets_trans)}",
          file=sys.stderr, flush=True)

    for i, c in enumerate(targets_chars, 1):
        name = c["name"]
        if name in PT_TO_EN_NAME and PT_TO_EN_NAME[name] is None:
            report["sem_mapeamento"].append({"name": name, "motivo": "pulado intencionalmente"})
            continue
        print(f"  [{i}/{len(targets_chars)}] {name} ...", file=sys.stderr, flush=True, end=" ")
        result = _resolve_image(name, is_trans=False)
        if result is None:
            print("FAIL", file=sys.stderr)
            report["erros"].append({"name": name, "tipo": "char"})
            continue
        data_bytes, fmt, source, url = result
        try:
            data_bytes = try_convert_to_png(data_bytes, fmt)
            filename = f"{slugify(name)}.png"
            open(os.path.join(IMG_DIR, filename), "wb").write(data_bytes)
            img_map[name] = filename
            report["baixados"].append({"name": name, "file": filename,
                                        "source": source, "bytes": len(data_bytes)})
            report["por_fonte"][source] += 1
            print(f"OK ({source}, {len(data_bytes)} bytes)", file=sys.stderr)
        except Exception as e:
            print(f"FAIL save: {e}", file=sys.stderr)
            report["erros"].append({"name": name, "erro": str(e)})

    by_id = {c["id"]: c for c in data["characters"]}
    for i, t in enumerate(targets_trans, 1):
        char = by_id.get(t["personagemId"])
        cname = char["name"] if char else "?"
        # Para trans tentamos primeiro o nome da forma; se falhar, char+forma
        print(f"  [{i}/{len(targets_trans)}] {cname} :: {t['nome']} ...",
              file=sys.stderr, flush=True, end=" ")
        result = _resolve_image(t["nome"], is_trans=True)
        if result is None and char:
            # Fallback: tenta o slug "Char_in_Form"
            combined = f"{slugify(cname)}-{slugify(t['nome'])}"
            result = _resolve_image(combined, is_trans=True)
        if result is None:
            print("FAIL", file=sys.stderr)
            report["erros"].append({"name": t["nome"], "trans_id": t["id"],
                                     "char": cname, "tipo": "trans"})
            continue
        data_bytes, fmt, source, url = result
        try:
            data_bytes = try_convert_to_png(data_bytes, fmt)
            filename = f"{slugify(cname)}-{slugify(t['nome'])}.png"
            open(os.path.join(TRANS_DIR, filename), "wb").write(data_bytes)
            trans_map[t["id"]] = filename
            report["baixados"].append({"trans": t["nome"], "id": t["id"],
                                        "char": cname, "file": filename,
                                        "source": source, "bytes": len(data_bytes)})
            report["por_fonte"][source] += 1
            print(f"OK ({source}, {len(data_bytes)} bytes)", file=sys.stderr)
        except Exception as e:
            print(f"FAIL save: {e}", file=sys.stderr)
            report["erros"].append({"name": t["nome"], "trans_id": t["id"], "erro": str(e)})

    # Persiste no adapter
    new_src = update_adapter_maps(adapter_src, img_map, trans_map)
    save_adapter(new_src)

    total = len(targets_chars) + len(targets_trans)
    sucessos = len(report["baixados"])
    report["taxa_sucesso"] = f"{sucessos}/{total} = {100*sucessos/max(total,1):.1f}%"
    print(json.dumps(report, ensure_ascii=False, indent=2))

# ---------- commands ----------

def collect_missing() -> dict:
    data = load_db()
    _, img_map, trans_map = load_adapter()
    chars = [c for c in data["characters"] if c["name"] not in img_map]
    # Trans cujo nome começa com "Base..." usam auto-fallback para a imagem
    # do personagem (vide db-adapter.js:431). Tratamos como já cobertas.
    transs = [t for t in data["transformacoes"]
              if not re.match(r"^base\b", t["nome"], re.IGNORECASE)
              and t["id"] not in trans_map]
    return {"chars": chars, "trans": transs}

def cmd_audit():
    miss = collect_missing()
    print(f"Personagens sem imagem: {len(miss['chars'])}")
    for c in miss["chars"]:
        print(f"  - [{c['id']}] {c['name']}")
    print()
    print(f"Transformações sem imagem: {len(miss['trans'])}")
    for t in miss["trans"]:
        char_name = next((c['name'] for c in load_db()['characters']
                          if c['id'] == t['personagemId']), '?')
        print(f"  - [{t['id']}] {t['nome']}  (de {char_name})")

def cmd_suggest():
    miss = collect_missing()
    manifest = {
        "chars": {c["name"]: "" for c in miss["chars"]},
        "trans": {str(t["id"]): f"# {t['nome']}" for t in miss["trans"]},
    }
    # No JSON real, comentários não rolam — mas deixo string "" no campo trans
    manifest["trans"] = {str(t["id"]): "" for t in miss["trans"]}
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("// Cole as URLs nas strings vazias. Salve como manifest.json e rode:",
          file=sys.stderr)
    print("//   python image_tool.py fetch manifest.json", file=sys.stderr)

def cmd_fetch(path: str, force: bool = False):
    payload = json.load(sys.stdin) if path == "-" else json.load(open(path, "r", encoding="utf-8"))
    data = load_db()
    adapter_src, img_map, trans_map = load_adapter()
    by_name = {c["name"]: c for c in data["characters"]}
    by_id_trans = {t["id"]: t for t in data["transformacoes"]}

    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(TRANS_DIR, exist_ok=True)

    report = {"baixados": [], "puladas": [], "erros": []}

    for name, value in payload.get("chars", {}).items():
        if not value:
            report["puladas"].append({"char": name, "motivo": "URL vazia"})
            continue
        if isinstance(value, str):
            url, slug, _ = value, None, None
        else:
            url = value.get("url")
            slug = value.get("slug")
            if not url:
                report["erros"].append({"char": name, "erro": "sem 'url'"})
                continue
        if name not in by_name:
            report["erros"].append({"char": name, "erro": "personagem não existe em db.js"})
            continue
        if not force and name in img_map:
            report["puladas"].append({"char": name, "motivo": f"já tem {img_map[name]}"})
            continue
        try:
            data_bytes, fmt = download(url)
            data_bytes = try_convert_to_png(data_bytes, fmt)
            filename = slug or f"{slugify(name)}.png"
            if not filename.endswith(".png"): filename += ".png"
            open(os.path.join(IMG_DIR, filename), "wb").write(data_bytes)
            img_map[name] = filename
            report["baixados"].append({"char": name, "file": filename,
                                       "bytes": len(data_bytes), "src_fmt": fmt})
        except Exception as e:
            report["erros"].append({"char": name, "url": url, "erro": str(e)})

    for key, value in payload.get("trans", {}).items():
        if not value:
            report["puladas"].append({"trans": key, "motivo": "URL vazia"})
            continue
        if isinstance(value, str):
            url, slug = value, None
        else:
            url, slug = value.get("url"), value.get("slug")
            if not url:
                report["erros"].append({"trans": key, "erro": "sem 'url'"})
                continue
        # Identificar transformação: id numérico ou nome
        try:
            tid = int(key); trans = by_id_trans.get(tid)
        except ValueError:
            trans = next((t for t in data["transformacoes"]
                          if t["nome"].lower() == str(key).lower()), None)
        if trans is None:
            report["erros"].append({"trans": key, "erro": "não encontrada"})
            continue
        if not force and trans["id"] in trans_map:
            report["puladas"].append({"trans": key, "motivo": f"já tem {trans_map[trans['id']]}"})
            continue
        try:
            data_bytes, fmt = download(url)
            data_bytes = try_convert_to_png(data_bytes, fmt)
            if not slug:
                char = next(c for c in data["characters"] if c["id"] == trans["personagemId"])
                slug = f"{slugify(char['name'])}-{slugify(trans['nome'])}.png"
            if not slug.endswith(".png"): slug += ".png"
            open(os.path.join(TRANS_DIR, slug), "wb").write(data_bytes)
            trans_map[trans["id"]] = slug
            report["baixados"].append({"trans": trans["nome"], "id": trans["id"],
                                       "file": slug, "bytes": len(data_bytes),
                                       "src_fmt": fmt})
        except Exception as e:
            report["erros"].append({"trans": key, "url": url, "erro": str(e)})

    new_src = update_adapter_maps(adapter_src, img_map, trans_map)
    save_adapter(new_src)
    print(json.dumps(report, ensure_ascii=False, indent=2))

def cmd_remap():
    """Apenas atualiza IMG_MAP/TRANS_IMG_MAP com base em arquivos já em images/."""
    data = load_db()
    adapter_src, img_map, trans_map = load_adapter()
    files = set(os.listdir(IMG_DIR))
    added = []
    for c in data["characters"]:
        if c["name"] in img_map: continue
        for ext in (".png", ".jpg", ".webp"):
            cand = slugify(c["name"]) + ext
            if cand in files:
                img_map[c["name"]] = cand
                added.append({"char": c["name"], "file": cand})
                break
    if os.path.isdir(TRANS_DIR):
        tfiles = set(os.listdir(TRANS_DIR))
        for t in data["transformacoes"]:
            if t["id"] in trans_map or t["nome"].lower() == "base": continue
            char = next((c for c in data["characters"] if c["id"] == t["personagemId"]), None)
            if not char: continue
            for ext in (".png", ".jpg", ".webp"):
                cand = f"{slugify(char['name'])}-{slugify(t['nome'])}{ext}"
                if cand in tfiles:
                    trans_map[t["id"]] = cand
                    added.append({"trans": t["nome"], "id": t["id"], "file": cand})
                    break
    new_src = update_adapter_maps(adapter_src, img_map, trans_map)
    save_adapter(new_src)
    print(json.dumps({"remapeados": added, "total_img_map": len(img_map),
                      "total_trans_map": len(trans_map)},
                     ensure_ascii=False, indent=2))

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    cmd = sys.argv[1]
    args = sys.argv[2:]
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    if cmd == "audit":     cmd_audit()
    elif cmd == "suggest": cmd_suggest()
    elif cmd == "fetch":   cmd_fetch(args[0] if args else "-", force)
    elif cmd == "remap":   cmd_remap()
    elif cmd == "bulk":
        # Aceita --phase=chars|trans|all
        phase = "all"
        for a in args:
            if a.startswith("--phase="): phase = a.split("=",1)[1]
            elif a in ("chars","trans","all"): phase = a
        cmd_bulk(phase=phase, force=force)
    elif cmd in ("-h","--help","help"): print(__doc__)
    else: print(f"Comando desconhecido: {cmd}\n"); print(__doc__); sys.exit(2)

if __name__ == "__main__":
    main()
