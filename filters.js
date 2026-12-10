/* filters.js — taxonomia compartilhada de filtros de personagens.
   Fonte única de verdade para a NORMALIZAÇÃO DE RAÇA e as 23 CATEGORIAS DE SAGA
   usadas tanto em Personagens.html quanto em Busca.html.
   Carregar APÓS db-adapter.js e ANTES do <script> inline de cada página.

   Edite as listas de saga AQUI (e somente aqui) — as duas páginas leem deste arquivo. */

/* ── Ordem cronológica das épocas ──
   Usada para (1) ordenar o `historico` de cada personagem e (2) liberar transformações
   por época no Comparador (uma forma com `eraDesbloqueio` X só aparece em épocas ≥ X).
   Os rótulos batem com os labels de saga/série usados em SAGA_FILTERS e no historico. */
const ERA_ORDER = [
  "Dragon Ball (Clássico)",
  "Saga Saiyajin (Z)",
  "Saga Freeza (Z)",
  "Saga Androide (Z)",
  "Saga Cell (Z)",
  "Saga Majin Boo (Z)",
  "Filme Z",                       // continuidade dos filmes do Z (não-canônica) — Broly/Gogeta clássicos
  "Dragon Ball Z",
  "Dragon Ball Daima",             // entre a saga Boo e a Batalha dos Deuses (antes do Super)
  "Saga Bills (Super)",
  "Saga Freeza Dourado (Super)",
  "Saga Torneio U7 vs U6 (Super)",
  "Saga Trunks do Futuro (Super)",
  "Saga Torneio do Poder (Super)",
  "Saga Broly (Super)",
  "Saga Moro (Super)",
  "Saga Granolah (Super)",
  "Dragon Ball Super",
  "Super Hero",
  "Saga Viagem pelo Universo (GT)",
  "Saga Baby (GT)",
  "Saga Super 17 (GT)",
  "Dragon Ball GT",
];
function eraIndex(label) { const i = ERA_ORDER.indexOf(label); return i < 0 ? 999 : i; }

/* ── Ramos (continuidades) ──
   Até a saga Boo é tronco COMPARTILHADO; depois a história se divide em ramos exclusivos.
   Uma forma de um ramo (super/daima/gt) só aparece em épocas do MESMO ramo; formas do tronco
   (incl. "Filme Z") aparecem em qualquer época já alcançada. Assim GT/Daima não herdam Super
   e vice-versa. */
const ERA_BRANCH = {
  "Saga Bills (Super)": "super", "Saga Freeza Dourado (Super)": "super",
  "Saga Torneio U7 vs U6 (Super)": "super", "Saga Trunks do Futuro (Super)": "super",
  "Saga Torneio do Poder (Super)": "super", "Saga Broly (Super)": "super",
  "Saga Moro (Super)": "super", "Saga Granolah (Super)": "super",
  "Dragon Ball Super": "super", "Super Hero": "super",
  "Dragon Ball Daima": "daima",
  "Saga Viagem pelo Universo (GT)": "gt", "Saga Baby (GT)": "gt",
  "Saga Super 17 (GT)": "gt", "Dragon Ball GT": "gt",
  "Filme Z": "filmez",   // filmes clássicos do Z (não-canônicos) — formas distintas das do Super
};
function eraBranch(label) { return ERA_BRANCH[label] || 'trunk'; }

/* ── Saga filters (curados) ──
   Mistura de matchers por string-saga (broad) e listas por nome (arcs específicos). */
function _arc(names) { const set = new Set(names); return c => set.has(c.name); }

// Personagens que ESTREARAM em filmes (Bills/Batalha dos Deuses, Freeza Dourado/Ressurreição,
// Broly e Super Hero) — entram também na categoria "Saga dos Filmes/OVA/Especiais".
const FILME_DEBUTS = new Set([
  "Bills","Whis",                                              // Saga Bills (Batalha dos Deuses)
  "Sorbet","Tagoma","Shisami",                                 // Saga Freeza Dourado (Ressurreição F)
  "Broly","Cheelai","Lemo","Paragus","Gine",                   // Saga Broly
  "Gamma 1","Gamma 2","Magenta","Carmine","Dr. Hedo","Cell Max" // Saga Super Hero
]);

const SAGA_FILTERS = [
  ["Original de jogos", c => ["Towa","Mira","Hatchiyack"].includes(c.name) || /Lore Expandida/i.test(c.saga||"")],
  ["Dragon Ball (Clássico)", _arc(["Androide 8","Bora","Bulma","Chaos","Chi-Chi","Comandante Red","Conselheiro Black","Cymbal","Drum","General Blue","Kami-Sama","Kuririn","Lunch","Mai (Presente)","Mestre Kame","Mestre Karin","Mestre Tsuru","Mutaito","Nam","Oolong","Piano","Piccolo","Piccolo Daimaoh","Pilaf","Puar","Rei Cutelo (Gyumao)","Shenlong","Shu","Son Goku","Sr. Popo","Tamboline","Tao Pai Pai","Tartaruga","Tenshinhan","Upa","Vovó Uranai","Vovô Gohan","Yajirobe","Yamcha","Arale Norimaki"])],
  ["Dragon Ball Z", _arc(["Abo","Aka","Androide 8","Androide 13","Androide 14","Androide 15","Androide 16","Androide 17","Androide 18","Androide 19","Appule","Babidi","Bardock","Bibidi","Bido","Bojack","Bora","Borgos","Broly","Bujin","Bulma","Burter","Capitão Ginyu","Cell","Chaos","Chi-Chi","Chilled","Cooler","Cui","Dabura","Dende","Dodoria","Dore","Dr. Gero","Dr. Wheelo","Evil Boo","Fasha","Fazendeiro","Freeza","Garlic Jr.","Gogeta","Gohan","Gohan do Futuro","Goten","Gotenks","Grande Kaioshin","Grande Senhor Kaio","Guldo","Guru (Grande Ancião)","Hatchiyack","Hirudegarn (1ª Forma)","Hoi","Janemba","Jeice","Kado","Kaioshin de Kibito (Kibito Kai)","Kaioshin do Leste / Shin","Kaioshin do Sul","Kami-Sama","Kibito","Kogu","Kuririn","Lorde Slug","Lunch","Majin Boo Gordo (Boo Gordo)","Mestre Kame","Mestre Karin","Metal Cooler","Minotia","Nail","Nam","Nappa","Neiz","Olibu","Oolong","Paikuhan (Pikkon)","Pan","Paragus","Patriarca Moori","Piccolo","Pirozhki","Porunga","Puar","Pui Pui","Raditz","Rei Cold","Rei Cutelo (Gyumao)","Rei Vegeta","Rei Yemma (Enma Daioh)","Rikum","Saibaiman","Salza","Senhor Kaioh do Norte","Shenlong","Shugesh","Son Goku","Spopovich","Sr. Popo","Sr. Satan / Mr. Satan","Tao Pai Pai","Tapion","Tarble","Tartaruga","Tenshinhan","Tora","Trunks (Presente)","Trunks do Futuro","Turles (Tullece)","Upa","Uub","Vegeta","Vegito","Velho Kaioshin (Elder Kai)","Videl","Vovó Uranai","Vovô Gohan","Yajirobe","Yakon","Yamcha","Yamu","Zangya","Zarbon"])],
  ["Dragon Ball Super", _arc(["Anat","Androide 8","Androide 17","Androide 18","Anilaza","Arak","Auta Magetta","Awamo","Bardock","Basil","Bergamo","Bills","Botamo","Brianne de Chateau","Broly","Bulma","Cabba / Kyabe","Campari","Capitão Ginyu","Carmine","Catopesra","Caulifla","Cell Max","Champa","Chaos","Cheelai","Chi-Chi","Cognac","Cucatail","Cus","Dende","Dr. Hedo","Dyspo","Ea","Elec","Freeza","Frost","Gamma 1","Gamma 2","Ganos","Gas","Giin","Gine","Gogeta","Gohan","Goku Black","Goten","Gotenks","Gowasu","Grande Kaioshin","Grande Sacerdote / Daishinkan","Granolah","Helles","Hit","Iru","Iwan","Jaco","Jiren","Kaioshin de Kibito (Kibito Kai)","Kaioshin do Leste / Shin","Kale","Kefla","Kibito","Korn","Kuririn","Kuru","Lavender","Lemo","Liquiir","Macki","Magenta","Mai (Futuro)","Mai (Presente)","Maji Kayo","Majin Boo Gordo (Boo Gordo)","Marcarita","Martinu","Merus","Mestre Kame","Mestre Karin","Mojito","Monaka","Moro","Obni","Oil","Oolong","Pan","Paparoni","Paragus","Patriarca Moori","Pell","Piccolo","Pilaf","Pirina","Porunga","Puar","Quitela","Rei Cutelo (Gyumao)","Rei Vegeta","Rei Yemma (Enma Daioh)","Roh","Saganbo","Sanka Kuu","Saonel","Senhor Kaioh do Norte","Androide 73","Shenlong","Shisami","Shu","Sidra","Son Goku","Sorbet","Sour","Sr. Popo","Sr. Satan / Mr. Satan","Super Shenlong","Suu Rose","Tagoma","Tarble","Tartaruga","Tenshinhan","Toppo","Toronbo","Trunks (Presente)","Trunks do Futuro","Ugg","Uub","Vados","Vegeta","Vegito","Velho Kaioshin (Elder Kai)","Vermoud (Belmod)","Videl","Vovó Uranai","Whis","Yajirobe","Yamcha","Zamasu","Zamasu Fundido","Zeno-Sama","Zuno","Arale Norimaki"])],
  ["Dragon Ball GT", _arc(["Androide 8","Androide 17","Androide 18","Androide 19","Babidi","Baby","Bora","Bulma","Burter","Cell","Chaos","Chi-Chi","Cooler","Cui","Dabura","Dende","Dodoria","Dr. Gero","Dr. Myuu","Eis Shenron (Shenron do Gelo)","Freeza","General Blue","General Rilldo","Giru","Gogeta","Gohan","Goku Jr.","Goten","Guldo","Haze Shenron","Jeice","Kaioshin do Leste / Shin","Kibito","Kuririn","Ledgic","Mai (Presente)","Majin Boo Gordo (Boo Gordo)","Mestre Kame","Mestre Karin","Nam","Nappa","Naturon Shenron","Nuova Shenron (Shenron do Fogo)","Oceanus Shenron","Omega Shenron","Oolong","Paikuhan (Pikkon)","Pan","Piccolo","Pilaf","Puar","Pui Pui","Rage Shenron","Rei Cutelo (Gyumao)","Rei Yemma (Enma Daioh)","Rikum","Saibaiman","Senhor Kaioh do Norte","Shenlong","Shenlong Negro (Black Smoke Shenron)","Shenlong Vermelho (Ultimate Shenron)","Shu","Son Goku","Sr. Popo","Sr. Satan / Mr. Satan","Super Androide 17","Tartaruga","Tenshinhan","Trunks (Presente)","Upa","Uub","Vegeta","Vegeta Jr.","Velho Kaioshin (Elder Kai)","Videl","Yajirobe","Yakon","Yamcha","Zarbon"])],
  ["Dragon Ball Daima", _arc(["Androide 18","Bulma","Chi-Chi","Dende","Goten","Gotenks","Kaioshin do Leste / Shin","Kibito","Kuririn","Mestre Kame","Oolong","Piccolo","Porunga Demoníaco (Daima)","Puar","Son Goku","Trunks (Presente)","Vegeta","Glorio","Rei Gomah","Degesu","Dra. Arinsu","Panzy","Neva","Tamagami Nº 1","Tamagami Nº 2","Tamagami Nº 3","Rei Kadan","Senhor Warp","Hybis","Marba","Majin Kyu","Majin Duu"])],
  ["Saga dos Filmes/OVA/Especiais", c => /(filme|Especial DBZ|Super Hero|Broly \/ Minus|Filmes DBZ|OVA|filler)/i.test(c.saga||"") || FILME_DEBUTS.has(c.name)],
  ["Saga Saiyajin (Z)", _arc(["Son Goku","Vegeta","Raditz","Nappa","Piccolo","Gohan","Kuririn","Yamcha","Tenshinhan","Chaos","Mestre Kame","Bulma","Chi-Chi","Senhor Kaioh do Norte","Rei Yemma (Enma Daioh)","Sr. Popo","Kami-Sama","Saibaiman","Fazendeiro","Bardock","Vovô Gohan","Mestre Karin","Tartaruga","Oolong","Puar"])],
  ["Saga Freeza (Z)", _arc(["Son Goku","Vegeta","Gohan","Kuririn","Bulma","Piccolo","Freeza","Zarbon","Dodoria","Rikum","Burter","Jeice","Guldo","Capitão Ginyu","Cui","Appule","Nail","Dende","Guru (Grande Ancião)","Patriarca Moori","Rei Cold","Tenshinhan","Yamcha","Chaos","Senhor Kaioh do Norte","Trunks do Futuro","Kami-Sama","Sr. Popo","Chi-Chi"])],
  ["Saga Androide (Z)", _arc(["Son Goku","Vegeta","Gohan","Piccolo","Kuririn","Yamcha","Tenshinhan","Chaos","Bulma","Trunks do Futuro","Mestre Kame","Sr. Popo","Kami-Sama","Androide 17","Androide 18","Androide 19","Androide 16","Dr. Gero","Cell","Gohan do Futuro","Mai (Futuro)","Trunks (Presente)","Goten","Chi-Chi","Sr. Satan / Mr. Satan","Freeza"])],
  ["Saga Cell (Z)", _arc(["Son Goku","Vegeta","Gohan","Piccolo","Kuririn","Trunks do Futuro","Sr. Satan / Mr. Satan","Androide 16","Androide 17","Androide 18","Cell","Tenshinhan","Chaos","Yamcha","Mestre Kame","Bulma","Chi-Chi","Goten","Trunks (Presente)","Videl","Bora","Upa","Senhor Kaioh do Norte","Kami-Sama","Sr. Popo","Dende"])],
  ["Saga Majin Boo (Z)", _arc(["Son Goku","Vegeta","Gohan","Piccolo","Sr. Satan / Mr. Satan","Goten","Trunks (Presente)","Videl","Babidi","Bibidi","Dabura","Pui Pui","Yakon","Yamu","Spopovich","Majin Boo Gordo (Boo Gordo)","Evil Boo","Vegito","Gotenks","Uub","Kaioshin do Leste / Shin","Velho Kaioshin (Elder Kai)","Kibito","Kaioshin de Kibito (Kibito Kai)","Grande Kaioshin","Kaioshin do Sul","Kuririn","Androide 18","Tenshinhan","Chaos","Mestre Kame","Bulma","Chi-Chi","Dende","Sr. Popo","Senhor Kaioh do Norte","Grande Senhor Kaio","Paikuhan (Pikkon)","Olibu"])],
  ["Saga Viagem pelo Universo (GT)", _arc(["Son Goku","Pan","Trunks (Presente)","Giru","Ledgic","Dr. Myuu","General Rilldo","Bulma","Chi-Chi","Videl","Goten","Sr. Satan / Mr. Satan"])],
  ["Saga Baby (GT)", _arc(["Baby","Son Goku","Vegeta","Gohan","Goten","Trunks (Presente)","Pan","Bulma","Chi-Chi","Videl","Sr. Satan / Mr. Satan","Pilaf","Mai (Presente)","Shu","Sr. Popo","Dende","Uub","Kuririn","Androide 18","Senhor Kaioh do Norte","Velho Kaioshin (Elder Kai)","Mestre Kame","Piccolo"])],
  ["Saga Super 17 (GT)", _arc(["Son Goku","Vegeta","Androide 18","Androide 17","Super Androide 17","Dr. Gero","Dr. Myuu","General Rilldo","Pan","Trunks (Presente)","Goten","Sr. Satan / Mr. Satan","Cell","Freeza","Rikum","Uub","Kuririn","Piccolo"])],
  ["Saga Bills (Super)", _arc(["Son Goku","Vegeta","Bills","Whis","Bulma","Gohan","Piccolo","Kuririn","Sr. Satan / Mr. Satan","Trunks (Presente)","Goten","Videl","Mestre Kame","Tenshinhan","Chaos","Androide 18","Pan","Pilaf","Mai (Presente)","Shu","Rei Cutelo (Gyumao)","Oolong","Puar","Chi-Chi","Senhor Kaioh do Norte","Dende","Kaioshin de Kibito (Kibito Kai)"])],
  ["Saga Freeza Dourado (Super)", _arc(["Son Goku","Vegeta","Bills","Whis","Freeza","Sorbet","Tagoma","Shisami","Jaco","Gohan","Piccolo","Kuririn","Bulma","Tenshinhan","Sr. Satan / Mr. Satan","Mestre Kame","Capitão Ginyu"])],
  ["Saga Torneio U7 vs U6 (Super)", _arc(["Son Goku","Vegeta","Bills","Whis","Champa","Vados","Cabba / Kyabe","Botamo","Auta Magetta","Frost","Hit","Monaka","Piccolo","Sr. Satan / Mr. Satan","Majin Boo Gordo (Boo Gordo)","Zeno-Sama","Grande Sacerdote / Daishinkan","Bulma","Jaco","Chi-Chi"])],
  ["Saga Trunks do Futuro (Super)", _arc(["Son Goku","Vegeta","Trunks do Futuro","Mai (Futuro)","Bulma","Goku Black","Zamasu","Zamasu Fundido","Gowasu","Whis","Bills","Mai (Presente)","Trunks (Presente)","Goten","Gohan","Piccolo","Pilaf","Shu","Kaioshin de Kibito (Kibito Kai)","Zeno-Sama","Grande Sacerdote / Daishinkan","Gohan do Futuro"])],
  ["Saga Torneio do Poder (Super)", _arc(["Son Goku","Vegeta","Gohan","Piccolo","Tenshinhan","Kuririn","Androide 17","Androide 18","Freeza","Mestre Kame","Hit","Cabba / Kyabe","Caulifla","Kale","Kefla","Botamo","Auta Magetta","Frost","Jiren","Toppo","Dyspo","Brianne de Chateau","Sanka Kuu","Suu Rose","Ganos","Catopesra","Obni","Anilaza","Paparoni","Maji Kayo","Bills","Champa","Vermoud (Belmod)","Quitela","Sidra","Helles","Iwan","Arak","Liquiir","Giin","Whis","Vados","Marcarita","Cus","Mojito","Awamo","Cucatail","Korn","Martinu","Campari","Cognac","Sour","Kaioshin do Leste / Shin","Anat","Pell","Ea","Kuru","Iru","Roh","Ugg","Gowasu","Bergamo","Basil","Lavender","Zeno-Sama","Grande Sacerdote / Daishinkan","Velho Kaioshin (Elder Kai)","Bulma","Sr. Satan / Mr. Satan"])],
  ["Saga Broly (Super)", _arc(["Son Goku","Vegeta","Broly","Cheelai","Lemo","Paragus","Gogeta","Freeza","Bardock","Gine","Rei Cold","Rei Vegeta","Bulma","Whis","Bills"])],
  ["Saga Moro (Super)", _arc(["Son Goku","Vegeta","Moro","Merus","Jaco","Androide 73","Saganbo","Patriarca Moori","Piccolo","Gohan","Uub","Sr. Satan / Mr. Satan","Bulma","Whis","Bills","Androide 17","Androide 18","Kuririn","Tenshinhan","Yamcha","Chaos","Goten","Trunks (Presente)","Mestre Kame","Videl","Pan","Yajirobe","Majin Boo Gordo (Boo Gordo)","Dende"])],
  ["Saga Granolah (Super)", _arc(["Granolah","Gas","Elec","Macki","Oil","Son Goku","Vegeta","Bardock","Freeza","Whis","Bills","Toronbo"])],
  ["Super Hero", _arc(["Son Goku","Vegeta","Piccolo","Gohan","Pan","Bulma","Kuririn","Goten","Trunks (Presente)","Dende","Gamma 1","Gamma 2","Magenta","Carmine","Dr. Hedo","Cell Max","Videl","Broly","Cheelai","Lemo","Whis","Bills","Androide 18","Gotenks"])],
  ["Exclusivos do Mangá", _arc(["Moro","Merus","Androide 73","Saganbo","Granolah","Gas","Elec","Macki","Oil","Toronbo"])],
];
const SAGA_MATCHERS = new Map(SAGA_FILTERS.map(([k,fn]) => [k, fn]));

/* ── Race normalization ── */
const RACE_ALIASES = {
  'Humana': 'Humano',
  'Terráqueo': 'Humano',
  'Terráquea': 'Humano',
  'Namekusei-jin': 'Namekuseijin',
  'Shinjin': 'Shin-jin',
  'Dragão do Mal': 'Dragão Maligno',
  'Dragão Mágico Divino': 'Dragão Mágico',
  'Dragão Mágico / Divindade Demoníaca': 'Dragão Mágico',
  'Androide Sintético': 'Androide',
  'Androide Orgânico': 'Androide',
  'Demônio Antigo': 'Demônio',
  'Demônio Artificial': 'Demônio',
  'Demônio Namekusei-jin': 'Demônio',
  'Demônio do Gelo': 'Demônio',
  'Desconhecido': 'Desconhecida',
};
function normalizeRace(r) {
  if (!r) return r;
  let base = r.replace(/\s*\(.*\)\s*$/, '').trim();
  if (RACE_ALIASES[base]) base = RACE_ALIASES[base];
  if (RACE_ALIASES[r]) base = RACE_ALIASES[r];
  return base;
}
