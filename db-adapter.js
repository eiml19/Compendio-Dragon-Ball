// Adaptador único de dados — bootstrap que constrói window.DB e window.TRANSFORMACOES_DB
// a partir do COMPENDIO_DB (db.js) e dos dados ricos em mundos.js / transformacoes.js / tecnicas.js / personagens.js.
// Deve ser carregado APÓS db.js (e idealmente após os outros *.js de dados).

(function () {
  if (typeof window === 'undefined') return;
  if (typeof COMPENDIO_DB === 'undefined') {
    console.error('[db-adapter] COMPENDIO_DB não carregado — inclua db.js antes de db-adapter.js');
    return;
  }

  // Fallbacks dos arquivos *.js só são usados se COMPENDIO_DB estiver vazio na seção
  if (!Array.isArray(COMPENDIO_DB.mundos) || !COMPENDIO_DB.mundos.length) {
    if (typeof MUNDOS !== 'undefined' && Array.isArray(MUNDOS)) COMPENDIO_DB.mundos = MUNDOS;
  }
  if (!Array.isArray(COMPENDIO_DB.tecnicas) || !COMPENDIO_DB.tecnicas.length) {
    if (typeof TECNICAS !== 'undefined' && Array.isArray(TECNICAS)) COMPENDIO_DB.tecnicas = TECNICAS;
  }
  if (!Array.isArray(COMPENDIO_DB.transformacoes) || !COMPENDIO_DB.transformacoes.length) {
    if (typeof TRANSFORMACOES !== 'undefined' && Array.isArray(TRANSFORMACOES)) COMPENDIO_DB.transformacoes = TRANSFORMACOES;
  }

  const num = v => {
    if (v == null) return 0;
    if (typeof v === 'number') return v;
    return parseInt(String(v).replace(/\./g, '')) || 0;
  };

  // Mapeamento nome → arquivo em images/ (PNGs disponíveis na pasta)
  const IMG_MAP = {
    "Abo": "abo.png",
    "Aka": "aka.png",
    "Anat": "anat.png",
    "Androide 13": "android-13.png",
    "Androide 14": "android-14.png",
    "Androide 15": "android-15.png",
    "Androide 16": "android-16.png",
    "Androide 17": "android-17.png",
    "Androide 18": "android-18.png",
    "Androide 19": "android-19.png",
    "Androide 73": "seven-three.png",
    "Androide 8": "android-8.png",
    "Anilaza": "anilaza.png",
    "Appule": "appule.png",
    "Arale Norimaki": "Arale.webp",
    "Arak": "arak.png",
    "Auta Magetta": "auta-magetta.png",
    "Awamo": "awamo.png",
    "Babidi": "babidi.png",
    "Baby": "baby.png",
    "Bardock": "bardock.png",
    "Basil": "basil.png",
    "Bergamo": "bergamo.png",
    "Bibidi": "bibidi.png",
    "Bido": "bido.png",
    "Bills": "beerus.png",
    "Bojack": "bojack.png",
    "Bora": "bora.png",
    "Borgos": "borgos.png",
    "Botamo": "botamo.png",
    "Brianne de Chateau": "brianne-de-chateau.png",
    "Broly": "broly.png",
    "Bujin": "bujin.png",
    "Bulma": "bulma.png",
    "Burter": "burter.png",
    "Cabba / Kyabe": "cabba.png",
    "Campari": "campari.png",
    "Capitão Ginyu": "capitao-ginyu.png",
    "Carmine": "carmine.png",
    "Catopesra": "catopesra.png",
    "Caulifla": "caulifla.png",
    "Cell": "cell.png",
    "Cell Max": "cell-max.png",
    "Champa": "champa.png",
    "Chaos": "chaos.png",
    "Cheelai": "cheelai.png",
    "Chi-Chi": "chichi.png",
    "Chilled": "chilled.png",
    "Cognac": "cognac.png",
    "Comandante Red": "commander-red.png",
    "Conselheiro Black": "conselheiro-black.png",
    "Cooler": "cooler.png",
    "Cucatail": "cucatail.png",
    "Cui": "cui.png",
    "Cus": "cus.png",
    "Cymbal": "cymbal.png",
    "Dabura": "dabura.png",
    "Degesu": "degesu.png",
    "Dende": "dende.png",
    "Dodoria": "dodoria.png",
    "Dore": "dore.png",
    "Dr. Gero": "dr-gero.png",
    "Dr. Hedo": "dr-hedo.png",
    "Dr. Myuu": "dr-myuu.png",
    "Dr. Wheelo": "dr-wheelo.png",
    "Drum": "drum.png",
    "Dyspo": "dyspo.png",
    "Ea": "ea.png",
    "Eis Shenron (Shenron do Gelo)": "eis-shenron.png",
    "Elec": "elec.png",
    "Evil Boo": "evil-boo.png",
    "Fasha": "fasha.png",
    "Fazendeiro": "fazendeiro.png",
    "Freeza": "freezer.png",
    "Frost": "frost.png",
    "Gamma 1": "gamma-1.png",
    "Gamma 2": "gamma-2.png",
    "Ganos": "ganos.png",
    "Garlic Jr.": "garlic-jr.png",
    "Gas": "gas.png",
    "General Blue": "general-blue.png",
    "General Rilldo": "general-rilldo.png",
    "Giin": "giin.png",
    "Gine": "gine.png",
    "Giru": "giru.png",
    "Glorio": "glorio.png",
    "Gogeta": "gogeta.png",
    "Gohan": "gohan.png",
    "Gohan do Futuro": "future-gohan.png",
    "Goku Black": "goku-black.png",
    "Goku Jr.": "goku-jr.png",
    "Goten": "goten.png",
    "Gotenks": "gotenks.png",
    "Gowasu": "gowasu.png",
    "Grande Kaioshin": "grande-kaioshin.png",
    "Grande Sacerdote / Daishinkan": "daishinkan.png",
    "Grande Senhor Kaio": "grande-senhor-kaio.png",
    "Granolah": "granolah.png",
    "Guldo": "guldo.png",
    "Guru (Grande Ancião)": "guru.png",
    "Hatchiyack": "hatchiyack.png",
    "Haze Shenron": "HazeShenron.png",
    "Helles": "helles.png",
    "Hirudegarn (1ª Forma)": "hirudegarn.png",
    "Hit": "hit.png",
    "Hoi": "hoi.png",
    "Iru": "iru.png",
    "Iwan": "iwan.png",
    "Jaco": "jaco.png",
    "Janemba": "janemba.png",
    "Jeice": "jeice.png",
    "Jiren": "jiren.png",
    "Kado": "kado.png",
    "Kaioshin de Kibito (Kibito Kai)": "kibito-kai.png",
    "Kaioshin do Leste / Shin": "shin.png",
    "Kaioshin do Sul": "kaioshin-sul.png",
    "Kale": "kale.png",
    "Kami-Sama": "kami-sama.png",
    "Kefla": "kefla.png",
    "Kibito": "kibito.png",
    "Kogu": "kogu.png",
    "Korn": "korn.png",
    "Kuririn": "krillin.png",
    "Kuru": "kuru.png",
    "Lavender": "lavender.png",
    "Ledgic": "ledgic.png",
    "Lemo": "lemo.png",
    "Liquiir": "liquiir.png",
    "Lorde Slug": "lord-slug.png",
    "Lunch": "lunch.png",
    "Macki": "macki.png",
    "Magenta": "magenta.png",
    "Mai (Futuro)": "mai-futuro.png",
    "Mai (Presente)": "mai-presente.png",
    "Maji Kayo": "maji-kayo.png",
    "Majin Boo Gordo (Boo Gordo)": "fat-boo.png",
    "Majin Kyu": "majin-kyu.png",
    "Marcarita": "marcarita.png",
    "Martinu": "martinu.png",
    "Merus": "merus.png",
    "Mestre Kame": "mestre-kame.png",
    "Mestre Karin": "mestre-karin.png",
    "Mestre Tsuru": "mestre-tsuru.png",
    "Metal Cooler": "metal-cooler.png",
    "Minotia": "Minosha.png",
    "Mira": "mira.png",
    "Mojito": "mojito.png",
    "Monaka": "monaka.png",
    "Moro": "moro.png",
    "Mutaito": "mutaito.png",
    "Nail": "nail.png",
    "Nam": "nam.png",
    "Nappa": "nappa.png",
    "Naturon Shenron": "naturon-shenron.png",
    "Neiz": "neiz.png",
    "Neva": "neva.png",
    "Nuova Shenron (Shenron do Fogo)": "nuova-shenron.png",
    "Obni": "obni.png",
    "Oceanus Shenron": "oceanus-shenron.png",
    "Oil": "oil.png",
    "Olibu": "olibu.png",
    "Omega Shenron": "omega-shenron.png",
    "Oolong": "oolong.png",
    "Paikuhan (Pikkon)": "pikkon.png",
    "Pan": "pan.png",
    "Paparoni": "paparoni.png",
    "Paragus": "paragus.png",
    "Patriarca Moori": "patriarca-moori.png",
    "Pell": "pell.png",
    "Piano": "piano.png",
    "Piccolo": "piccolo.png",
    "Piccolo Daimaoh": "king-piccolo.png",
    "Pilaf": "pilaf.png",
    "Pirina": "pirina.png",
    "Pirozhki": "Piroshkiun.png",
    "Porunga": "porunga.png",
    "Porunga Demoníaco (Daima)": "porunga-daima.png",
    "Puar": "puar.png",
    "Pui Pui": "pui-pui.png",
    "Quitela": "quitela.png",
    "Raditz": "raditz.png",
    "Rage Shenron": "rage-shenron.png",
    "Rei Cold": "rei-cold.png",
    "Rei Cutelo (Gyumao)": "ox-king.png",
    "Rei Kadan": "rei-kadan.png",
    "Rei Vegeta": "rei-vegeta.png",
    "Rei Yemma (Enma Daioh)": "rei-yemma.png",
    "Rikum": "recoome.png",
    "Roh": "Roh.png",
    "Saganbo": "saganbo.png",
    "Saibaiman": "Saibamen.png",
    "Salza": "salza.png",
    "Sanka Kuu": "sanka-kuu.png",
    "Saonel": "Saonel.png",
    "Senhor Kaioh do Norte": "kaioh-norte.png",
    "Shenlong": "shenlong.png",
    "Shenlong Negro (Black Smoke Shenron)": "shenlong-negro.png",
    "Shenlong Vermelho (Ultimate Shenron)": "shenlong-vermelho-ultimate-shenron.png",
    "Shisami": "shisami.png",
    "Shu": "shu.png",
    "Shugesh": "shugesh.png",
    "Sidra": "sidra.png",
    "Son Goku": "goku.png",
    "Sorbet": "sorbet.png",
    "Sour": "sour.png",
    "Spopovich": "spopovich.png",
    "Sr. Popo": "sr-popo.png",
    "Sr. Satan / Mr. Satan": "mr-satan.png",
    "Super Androide 17": "super-android-17.png",
    "Super Shenlong": "super-shenlong.png",
    "Suu Rose": "Suu-rose.png",
    "Tagoma": "tagoma.png",
    "Tamboline": "tamboline.png",
    "Tao Pai Pai": "tao-pai-pai.png",
    "Tapion": "tapion.png",
    "Tarble": "tarble.png",
    "Tartaruga": "tartaruga.png",
    "Tenshinhan": "tenshinhan.png",
    "Toppo": "toppo.png",
    "Tora": "tora.png",
    "Toronbo": "toronbo.png",
    "Towa": "towa.png",
    "Trunks (Presente)": "trunks-kid.png",
    "Trunks do Futuro": "trunks.png",
    "Turles (Tullece)": "turles-tullece.png",
    "Ugg": "ugg.png",
    "Upa": "upa.png",
    "Uub": "uub.png",
    "Vados": "vados.png",
    "Vegeta": "vegeta.png",
    "Vegeta Jr.": "vegeta-jr.png",
    "Vegito": "vegito.png",
    "Velho Kaioshin (Elder Kai)": "velho-kaioshin.png",
    "Vermoud (Belmod)": "belmod.png",
    "Videl": "videl.png",
    "Vovó Uranai": "vovo-uranai.png",
    "Vovô Gohan": "vovo-gohan.png",
    "Whis": "whis.png",
    "Yajirobe": "yajirobe.png",
    "Yakon": "yakon.png",
    "Yamcha": "yamcha.png",
    "Yamu": "yamu.png",
    "Zamasu": "zamasu.png",
    "Zamasu Fundido": "fused-zamasu.png",
    "Zangya": "zangya.png",
    "Zarbon": "zarbon.png",
    "Zeno-Sama": "zeno.png",
    "Zuno": "zuno.png",
    "Rei Gomah": "rei-gomah.png",
    "Dra. Arinsu": "arinsu.png",
    "Panzy": "Panzy.png",
    "Tamagami Nº 1": "Tamagami1.png",
    "Tamagami Nº 2": "Tamagami2.png",
    "Tamagami Nº 3": "Tamagami3.png",
    "Senhor Warp": "warp.png",
    "Marba": "marba.png",
    "Majin Duu": "majin-duu.png",
    "Hybis": "hybis.png"
  };

  // Mapeamento transformação id → arquivo em images/transformations/
  const TRANS_IMG_MAP = {
    2: 'goku-oozaru.png', 3: 'goku-ssj.png', 4: 'goku-ssj-grau2.png', 5: 'goku-ssj-grau3.png',
    6: 'goku-mssj.png', 7: 'goku-ssj2.png', 8: 'goku-ssj3.png', 9: 'goku-golden-oozaru.png',
    10: 'goku-ssj4.png', 11: 'goku-ssj4-full.png', 12: 'goku-ssj4-daima.png', 13: 'goku-ssg.png',
    14: 'goku-ssb.png', 15: 'goku-ssb-kk10.png', 16: 'goku-ssb-kk20.png', 17: 'goku-ui-black.png',
    18: 'goku-mui.png', 19: 'goku-ui-omen.png', 21: 'vegeta-oozaru.png', 22: 'vegeta-ssj.png',
    23: 'super-vegeta.png', 24: 'vegeta-ssj2.png', 25: 'vegeta-ssj3.png', 26: 'vegeta-ssg.png',
    27: 'vegeta-ssb.png', 28: 'vegeta-ssbe.png', 30: 'vegeta-ssj4.png', 31: 'vegeta-ultra-ego.png',
    33: 'gohan-oozaru.png', 34: 'gohan-ssj.png', 35: 'gohan-mssj.png', 36: 'gohan-ssj2.png',
    37: 'gohan-mystic.png', 38: 'gohan-beast.png', 40: 'piccolo-giant.png', 41: 'piccolo-potential.png',
    42: 'piccolo-orange.png', 43: 'freeza-forma1.png', 44: 'freeza-forma2.png', 45: 'freeza-forma3.png',
    46: 'freeza-final.png', 47: 'freeza-final-power.png', 48: 'freeza-golden.png', 49: 'freeza-golden-true.png',
    50: 'freeza-black.png', 51: 'cell-forma1.png', 52: 'cell-forma2.png', 53: 'cell-perfect.png',
    54: 'cell-full-power.png', 55: 'cell-super-perfect.png', 56: 'boo-gordo.png', 57: 'boo-evil.png',
    58: 'boo-super.png', 59: 'boo-super-gotenks.png', 60: 'boo-super-gohan.png', 61: 'boo-kid.png',
    62: 'goku-black-base-corpo-de-goku-com-alma-de-zamasu.png', 63: 'goku-black-ssj.png', 64: 'goku-black-rose.png', 65: 'goku-black-rose-enh.png',
    68: 'broly-lssj.png', 69: 'broly-wrathful.png', 242: 'broly-lssj-full.png', 70: 'vegito-base-vegito.png',
    71: 'vegito-ssj.png', 72: 'vegito-ssb.png', 73: 'gogeta-base-gogeta.png', 74: 'gogeta-ssj.png',
    75: 'gogeta-ssb.png', 76: 'gogeta-ssj4.png', 77: 'gotenks-base-gotenks.png', 78: 'gotenks-ssj.png',
    80: 'gotenks-ssj3.png', 82: 'trunks-ssj.png', 83: 'trunks-ssj2.png', 84: 'trunks-rage.png',
    85: 'trunks-hope-sword.png', 87: 'kale-lssj.png', 88: 'kale-lssj-controlled.png', 90: 'toppo-hakai.png',
    91: 'fused-zamasu.png', 92: 'fused-zamasu-infinite.png', 93: 'baby-vegeta.png', 94: 'baby-super1.png',
    95: 'baby-super2.png', 96: 'baby-golden-oozaru.png', 97: 'syn-shenron.png', 98: 'omega-shenron-omega.png',
    100: 'jiren-full-power.png', 102: 'kefla-ssj.png', 103: 'kefla-ssj2.png', 105: 'cabba-ssj.png',
    106: 'cabba-ssj2.png', 108: 'caulifla-ssj.png', 109: 'caulifla-ssj2.png', 111: 'dyspo-max-speed.png',
    113: 'future-gohan-ssj.png', 115: 'tao-pai-pai-ciborgue.png', 117: 'tarble-oozaru-grande-macaco.png', 119: 'gine-oozaru-grande-macaco.png',
    121: 'tora-oozaru-grande-macaco.png', 123: 'fasha-oozaru-grande-macaco.png', 125: 'shugesh-oozaru-grande-macaco.png', 127: 'borgos-oozaru-grande-macaco.png',
    129: 'Super-Garlik-Jr.png', 131: 'bido-forma-full-power.png', 133: 'bujin-forma-full-power.png', 135: 'kogu-forma-full-power.png',
    137: 'bergamo-forma-gigante-absorvida.png', 139: 'basil-drogado.png', 141: 'Ribrianne.png', 142: 'Super-ribrianne.png',
    143: 'Gigante-Ribrianne.png', 145: 'sanka-kuu-kakunsa.png', 147: 'suu-rose-roasie.png', 149: 'catopesra-modo-velocidade-s.png',
    150: 'catospera-modo-bruto-b.png', 151: 'catospera-modo-supremo-s.png', 153: 'passaro_ganos.png', 155: 'seven-three-copia-ativa.png',
    157: 'saganbo-hipertrofia-magica.png', 159: 'oceanus-shenron-gargula-real.png', 161: 'rage-shenron-gigantificacao.png', 163: 'naturon-shenron-assimilacao-de-hospedeiro.png',
    165: 'goku-jr-super-saiyajin.png', 167: 'vegetajr-ssj.png', 169: 'Mira_Forma_Final.png', 170: 'uub-majuub.png',
    171: 'Gamma_2_sacrificio.png', 173: 'shenlong-negro-black-smoke-shenron-divisao-celular-7-dragoes-malignos.png', 175: 'bardock-oozaru-grande-macaco.png', 176: 'Bardock-ssj.png',
    178: 'tenshinhan-shiyo-ken-quatro-bracos.png', 180: 'raditz-oozaru-grande-macaco.png', 182: 'trunks-criança-ssj.png', 184: 'goten-super-saiyajin.png',
    186: 'ginyu-goku.png', 187: 'ginyu-tagoma.png', 189: 'Zarbon-monstro.png', 191: 'moro-idoso.png',
    192: 'moro-jovem.png', 193: 'moro-seven-three.png', 194: 'moro-instinto-superior.png', 195: 'moro-terra-fundido.png',
    196: 'son-goku-instinto-superior-dominado-avatar-de-energia.png', 198: 'Cell_Max-ferido.png', 200: 'janemba-fat.png', 202: 'cooler-forma-final.png',
    204: 'frost-primeira-forma.png', 205: 'frost-forma-ataque.png', 206: 'frost-full-power.png', 208: 'turles-tullece-fruta-da-arvore-do-poder.png',
    210: 'Dr._Hedo-superheroi.png', 212: 'Magenta-modificado.png', 214: 'Merus-mortal.png', 216: 'gas-omaispoderoso.png',
    218: 'Granolah-omaispoderoso.png', 220: 'bojack-full-power.png', 222: 'android-13-super-android-13.png', 224: 'mestre-kame-full-power-max-power.png',
    226: 'gomah-3olho.png', 228: 'Tamagami2-poder liberado.png',
    230: 'SSJ-Goku-Mini.png', 231: 'SSJ2-Goku-Mini.png', 232: 'SSJ3-Goku-Mini.png', 233: 'SSJ4-Goku-Mini.png',
    235: 'vegeta-ssj-mini.png', 236: 'vegeta-ssj2-mini.png', 237: 'vegeta-ssj3-mini.png',
    239: 'SSJ3_Majin_Duu.png', 240: 'freeza-ciborgue.png',
    254: 'majinvegeta.webp',
    229: 'son-goku-mini.png', 234: 'vegeta-mini.png', 255: 'piccolo-mini.png', 257: 'shin-mini.png',
    258: 'kaioken.webp', 259: 'kaioken.webp', 260: 'kaioken.webp', 261: 'kaioken.webp', 262: 'kaioken.webp',
    263: 'SuperKaioken.webp', 264: 'gohan-ssj2.png'
  };

  // Mapeamento mundo id → arquivo em images/worlds/
  const MUNDO_IMG_MAP = {
    1: 'terra.png',
    2: 'namek.png',
    3: 'planeta-vegeta.png',
    4: 'universo-6.png',
    5: 'universo-7.png',
    6: 'universo-11.png',
    7: 'camara-espirito-tempo.png',
    8: 'outro-mundo.png',
    9: 'planeta-kaioshin.png',
    10: 'planeta-bills.png',
    11: 'vampa.png',
    12: 'sadala.png',
    13: 'cereal.png',
    14: 'palacio-zeno.png',
    15: 'planeta-yardrat.png',
    16: 'planeta-kaioh.png',
    17: 'nova-namek.png',
    18: 'planeta-planta.png',
    19: 'planeta-zun.png',
    20: 'estrela-gete.png',
    21: 'planeta-freeza-79.png',
    22: 'planeta-m2.png',
    23: 'mundo-demonios.png',
    24: 'mundo-vazio.png',
    25: 'dimensao-tempo.png',
    26: 'zona-morta.png',
    27: 'universos-13-18.png',
    28: 'universo-2.png',
    29: 'universo-3.png',
    30: 'universo-4.png',
    31: 'universo-9.png',
    32: 'universo-10.png',
    33: 'universo-1.png',
    34: 'universo-5.png',
    35: 'universo-8.png',
    36: 'universo-12.png'
  };
  (COMPENDIO_DB.mundos || []).forEach(m => {
    if (!m.img && MUNDO_IMG_MAP[m.id]) m.img = `images/worlds/${MUNDO_IMG_MAP[m.id]}`;
  });

  // Ajuste fino do enquadramento por personagem.
  // Use valores CSS `object-position`: "center 10%", "center top", "30% 20%", etc.
  // Quem não está aqui usa o padrão "center 10%".
  const IMG_POS_MAP = {
    "Gotenks": "center top",
    "Tenshinhan": "center top",
    "Trunks do Futuro": "center top",
    "Trunks (Presente)": "center top",
    "Goten": "center top",
    "Hit": "center top",
    "Champa": "center top",
    "Kale": "center 25%",
    "Frost": "center top",
    "Androide 13": "center top",
    "Sidra": "center top",
    "Zamasu Fundido": "center top",
    "Magenta": "center top",
    "Carmine": "center top",
    "Androide 14": "center center",
    "Androide 16": "center top",
    "Aka": "center top",
    "Androide 17": "center top",
    "Androide 18": "center top",
    "Androide 73": "center top",
    "Anilaza": "right center",
    "Appule": "center center",
    "Babidi": "left center",
    "Baby": "center top",
    "Bardock": "center top",
    "Bora": "left center",
    "Botamo": "center top",
    "Cabba / Kyabe": "center top",
    "Campari": "center top",
    "Cell": "center top",
    "Cell Max": "center center",
    "Cheelai": "center top",
    "Cognac": "center top",
    "Cucatail": "center top",
    "Cui": "center top",
    "Degesu": "center center",
    "Drum": "center top",
    "Dyspo": "center top",
    "Elec": "center top",
    "Gas": "center top"
  };
  const DEFAULT_IMG_POS = 'center 10%';

  // Ajuste fino do enquadramento por transformação (id → object-position).
  const TRANS_POS_MAP = {
    // center top
    37: 'center top',  // Gohan Místico
    36: 'center top',  // Gohan SSJ 2
    42: 'center top',  // Orange Piccolo
    50: 'center top',  // Forma Final Negra (Black Frieza)
    53: 'center top',  // Cell Forma Perfeita
    56: 'center top',  // Majin Boo Gordo
    57: 'center top',  // Majin Boo Mau
    58: 'center top',  // Super Boo
    59: 'center top',  // Super Boo + Gotenks SSJ3
    60: 'center top',  // Super Boo + Gohan Místico
    78: 'center top',  // SSJ Gotenks
    80: 'center top',  // SSJ3 Gotenks
    91: 'center top',  // Fusão Potara (Goku Black + Zamasu)
    94: 'center top',  // Super Baby Vegeta 1
    100: 'center top', // Jiren Pleno Poder (Full Power)
    // entre o topo e o meio
    14: 'center 25%',  // Goku SSGSS
    18: 'center 25%',  // Goku MUI
    35: 'center 25%',  // Gohan MSSJ
    108: 'center 25%', // Caulifla SSJ
    109: 'center 25%'  // Caulifla SSJ 2
  };

  // Injetar img + imgPos nos personagens da fonte (para páginas que leem COMPENDIO_DB direto)
  (COMPENDIO_DB.characters || []).forEach(c => {
    if (!c.img && IMG_MAP[c.name]) c.img = `images/${IMG_MAP[c.name]}`;
    if (!c.imgPos) c.imgPos = IMG_POS_MAP[c.name] || DEFAULT_IMG_POS;
  });

  // Injetar img nas transformações da fonte
  // - Forma "Base": SEMPRE usa a imagem (e enquadramento) padrão do personagem — tem prioridade
  // - Demais: mapeamento explícito em TRANS_IMG_MAP → images/transformations/<arquivo>
  const charNameById = new Map((COMPENDIO_DB.characters || []).map(c => [c.id, c.name]));
  const charObjById = new Map((COMPENDIO_DB.characters || []).map(c => [c.id, c]));
  (COMPENDIO_DB.transformacoes || []).forEach(t => {
    if (!t.imgPos) t.imgPos = TRANS_POS_MAP[t.id] || null;
    // Forma "Base" (ou marcada com imgBase) espelha a imagem padrão do personagem
    if (t.imgBase || /^base\b/i.test(t.nome || '')) {
      const cobj = charObjById.get(t.personagemId);
      if (cobj && cobj.img) {
        t.img = cobj.img;
        t.imgPos = cobj.imgPos;
        return;
      }
      const cname = charNameById.get(t.personagemId);
      if (cname && IMG_MAP[cname]) {
        t.img = `images/${IMG_MAP[cname]}`;
        if (cobj) t.imgPos = cobj.imgPos;
        return;
      }
    }
    if (t.img) return;
    if (TRANS_IMG_MAP[t.id]) {
      t.img = `images/transformations/${TRANS_IMG_MAP[t.id]}`;
      return;
    }
  });

  // 4) Mapear characters para o formato legado (race/planet/affiliation/stats)
  const adapted = COMPENDIO_DB.characters.map(c => ({
    id: c.id,
    name: c.name,
    fullName: c.fullName || c.name,
    bio: c.bio || '',
    race: c.raca || c.race || 'Desconhecido',
    planet: c.planeta || c.planet || '',
    saga: c.saga || '',
    kiBase: num(c.kiBase),
    kiMax: num(c.kiMax),
    affiliation: c.afiliacao || c.affiliation || '',
    status: c.status || 'Vivo',
    historico: c.historico || null,
    canon: c.canon !== false,
    tags: c.tags || [],
    color: c.color || '#F85B1A',
    img: c.img || (IMG_MAP[c.name] ? `images/${IMG_MAP[c.name]}` : null),
    imgPos: c.imgPos || IMG_POS_MAP[c.name] || DEFAULT_IMG_POS,
    stats: {
      poder: num(c.poder),
      velocidade: num(c.velocidade),
      resistencia: num(c.resistencia),
      tecnica: num(c.tecnica),
      inteligencia: num(c.inteligencia) || 50000
    },
    techniques: (c.tecnicas || c.techniques || []).map(t => ({
      name: t.nome || t.name,
      desc: t.japones || t.desc || '',
      type: t.categoria || t.tipo || t.type || 'Geral'
    })),
    transformations: []
  }));

  const transfs = COMPENDIO_DB.transformacoes || [];
  adapted.forEach(c => {
    c.transformations = transfs
      .filter(t => t.personagemId === c.id)
      .map(t => ({
        id: t.id,
        name: t.nome || t.name,
        multiplier: t.multiplicador || t.multiplier || 1,
        desc: t.descricao || t.desc || ''
      }));
  });

  const tecnicas = (COMPENDIO_DB.tecnicas || []).map((t, i) => ({
    id: t.id != null ? t.id : i + 1,
    nome: t.nome,
    japones: t.japones || '',
    categoria: t.tipo || t.categoria || 'Geral',
    descricao: t.descricao || '',
    usuarios: t.usuarios || []
  }));

  window.DB = {
    characters: adapted,
    personagens: adapted,
    transformacoes: transfs,
    tecnicas: tecnicas,
    mundos: COMPENDIO_DB.mundos || [],

    getById(id) { return this.characters.find(c => c.id == id); },
    getRaces() { return [...new Set(this.characters.map(c => c.race))].filter(Boolean).sort(); },
    getRacas() { return this.getRaces(); },
    getSagas() { return [...new Set(this.characters.map(c => c.saga))].filter(Boolean).sort(); },
    getTecnicas() { return this.tecnicas; },
    getTechTypes() { return [...new Set(this.tecnicas.map(t => t.categoria))].filter(Boolean).sort(); },
    getTechById(id) { return this.tecnicas.find(t => t.id == id); },
    getPlanetById(id) { return this.mundos.find(m => m.id == id); },
    getTransfByCharId(id) { return this.transformacoes.filter(t => t.personagemId == id); },
    getTransfById(id) { return this.transformacoes.find(t => t.id == id); },

    filter({ query = '', race = '', saga = '', canon = null, minKi = 0, minPower = 0, sort = 'name' } = {}) {
      const q = (query || '').trim().toLowerCase();
      return this.characters
        .filter(c => {
          if (q) {
            const hay = (c.name + ' ' + (c.race || '')).toLowerCase();
            if (!hay.includes(q)) return false;
          }
          if (race && c.race !== race) return false;
          if (saga && c.saga !== saga) return false;
          if (canon !== null && c.canon !== canon) return false;
          if (minKi && (c.kiMax || 0) < minKi) return false;
          if (minPower && (c.stats && c.stats.poder || 0) < minPower) return false;
          return true;
        })
        .sort((a, b) => {
          if (sort === 'ki') return (b.kiMax || 0) - (a.kiMax || 0);
          if (sort === 'poder') return ((b.stats && b.stats.poder) || 0) - ((a.stats && a.stats.poder) || 0);
          return a.name.localeCompare(b.name);
        });
    }
  };

  // 5) TRANSFORMACOES_DB com a API esperada por Transformacoes.html
  const charById = new Map(COMPENDIO_DB.characters.map(c => [c.id, c]));
  window.TRANSFORMACOES_DB = {
    getAllPersonagensComTransformacoes() {
      const ids = [...new Set(transfs.map(t => t.personagemId))];
      return ids
        .map(id => charById.get(id))
        .filter(Boolean)
        .map(c => c.name);
    },
    getTransformacoes(personagemNome) {
      const c = COMPENDIO_DB.characters.find(x => x.name === personagemNome);
      if (!c) return [];
      return transfs
        .filter(t => t.personagemId === c.id)
        .map(t => ({
          id: t.id,
          nome: t.nome,
          multiplicador: t.multiplicador,
          descricao: t.descricao,
          img: t.img || null,
          imgPos: t.imgPos || null,
          status: t.status || null
        }));
    }
  };
})();
