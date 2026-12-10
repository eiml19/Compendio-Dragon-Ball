// extras.js — dados curados das páginas Linha do Tempo, Batalhas e da aba Fusões.
// Personagens são referenciados pelo NOME EXATO do db.js ("char"); o campo "display"
// preserva o apelido da forma usada na luta (ex.: "Majin Vegeta" → char "Vegeta").
// sagaFiltros usa labels EXATOS de SAGA_FILTERS (filters.js) para deep-link
// Personagens.html?saga=<label>. Carregar após db-adapter.js (e filters.js quando usado).

/* ─── LINHA DO TEMPO ─────────────────────────────────────────── */
const TIMELINE = {
  // Tronco principal (linear): Clássico → Z, com os filmes do Z intercalados por ano (roxo, não canônicos)
  tronco: [
    {
      era: "Dragon Ball (Clássico)",
      cor: "#f3a33c",
      descricaoEra: "O começo da jornada de Goku criança até o seu amadurecimento e casamento.",
      entradas: [
        { ano: "749", titulo: "Início da série", resumo: "Goku conhece Bulma e eles partem em busca das Esferas do Dragão.", sagaFiltros: ["Dragon Ball (Clássico)"] },
        { ano: "750", titulo: "21º Torneio e Red Ribbon", resumo: "21º Torneio de Artes Marciais e a Saga da Força Red Ribbon." },
        { ano: "753", titulo: "22º Torneio e o Rei Piccolo", resumo: "22º Torneio de Artes Marciais e a Saga do Rei Piccolo (Piccolo Daimaoh)." },
        { ano: "756", titulo: "23º Torneio de Artes Marciais", resumo: "Goku derrota Piccolo Jr. e se casa com Chi-Chi." }
      ]
    },
    {
      era: "Dragon Ball Z",
      cor: "#F85B1A",
      descricaoEra: "A fase adulta de Goku, focada em suas origens alienígenas e batalhas pela sobrevivência do universo. Os filmes (em roxo) são linhas do tempo alternativas, não canônicas.",
      entradas: [
        { ano: "761", titulo: "Chegada de Raditz", resumo: "Chegada de Raditz à Terra e a morte de Goku.", sagaFiltros: ["Saga Saiyajin (Z)"] },
        { ano: "761", titulo: "O Resgate de Gohan (Garlic Jr.)", resumo: "Passa-se pouco antes de Raditz chegar.", filme: true },
        { ano: "762", titulo: "Vegeta, Nappa e Namekusei", resumo: "Chegada de Vegeta e Nappa, seguida pela Saga de Namekusei (Freeza).", sagaFiltros: ["Saga Freeza (Z)"] },
        { ano: "762", titulo: "O Homem Mais Forte do Mundo (Dr. Wheelo)", resumo: "Encaixa-se teoricamente após Vegeta, mas antes de Namekusei.", filme: true },
        { ano: "762", titulo: "A Árvore do Poder (Turles)", resumo: "Goku enfrenta Turles e a Árvore do Poder.", filme: true },
        { ano: "762", titulo: "Goku, o Super Saiyajin (Lorde Slug)", resumo: "O ataque de Lorde Slug à Terra.", filme: true },
        { ano: "764", titulo: "Trunks do Futuro", resumo: "Retorno de Goku à Terra e chegada de Trunks do Futuro.", sagaFiltros: ["Saga Androide (Z)"] },
        { ano: "764", titulo: "Uma Vingança Para Freeza (Cooler)", resumo: "Passa-se durante os 3 anos de treinamento para a chegada dos Androides.", filme: true },
        { ano: "767", titulo: "Androides e o Torneio de Cell", resumo: "Saga dos Androides e o Torneio de Cell.", sagaFiltros: ["Saga Cell (Z)"] },
        { ano: "767", titulo: "O Retorno de Cooler (Metal Cooler)", resumo: "Cooler retorna reconstruído pela Estrela Gete.", filme: true },
        { ano: "767", titulo: "O Retorno dos Androides", resumo: "Androides 13, 14 e 15 atacam.", filme: true },
        { ano: "767", titulo: "O Poder Invencível (Broly)", resumo: "Ocorre nos 10 dias de paz antes dos Jogos de Cell.", filme: true },
        { ano: "767", titulo: "A Batalha nos Dois Mundos (Bojack)", resumo: "Ocorre alguns meses após a morte de Cell.", filme: true },
        { ano: "774", titulo: "Saga de Majin Boo", resumo: "Saga de Majin Boo.", sagaFiltros: ["Saga Majin Boo (Z)"] },
        { ano: "774", titulo: "O Retorno do Guerreiro Lendário (Broly)", resumo: "Encaixa-se no início da Saga Boo.", filme: true },
        { ano: "774", titulo: "O Combate Final: Bio-Broly", resumo: "O clone biológico de Broly.", filme: true },
        { ano: "774", titulo: "Uma Nova Fusão (Janemba)", resumo: "Ocorre em uma realidade onde Goku e Vegeta continuaram mortos durante a saga Boo.", filme: true },
        { ano: "774", titulo: "O Golpe do Dragão (Tapion e Hirudegarn)", resumo: "Passa-se poucos meses após a derrota de Kid Boo.", filme: true },
        { ano: "784", titulo: "Epílogo de DBZ", resumo: "28º Torneio de Artes Marciais, onde Goku conhece Oob e parte para treiná-lo." }
      ]
    }
  ],
  // Após o Z, a linha se ramifica: Ramificação 1 (Daima → Super, oficial) e Ramificação 2 (GT, alternativa)
  ramificacoes: [
    {
      nome: "Ramificação 1 — Continuidade Oficial",
      cor: "#4ea8ff",
      eras: [
        {
          era: "Dragon Ball Daima",
          cor: "#34d399",
          descricaoEra: "Logo após a vitória definitiva sobre Majin Boo, durante a comemoração de aniversário do Trunks criança.",
          entradas: [
            { ano: "775", titulo: "O Reino Demoníaco", resumo: "Rei Gomah utiliza as Esferas do Dragão do Reino Demoníaco para encolher Goku e seus amigos, antes dos eventos cósmicos de Dragon Ball Super.", sagaFiltros: ["Dragon Ball Daima"] }
          ]
        },
        {
          era: "Dragon Ball Super",
          cor: "#4ea8ff",
          descricaoEra: "A sequência canônica oficial que preenche o vazio de 10 anos entre a morte de Kid Boo (Ano 774) e o epílogo de DBZ (Ano 784). Os filmes do Super são canônicos e estão integrados na ordem cronológica.",
          entradas: [
            { ano: "778", titulo: "Batalha dos Deuses", resumo: "A chegada de Bills, o Deus da Destruição. Lançado como filme e depois adaptado no primeiro arco do anime.", sagaFiltros: ["Saga Bills (Super)"] },
            { ano: "779", titulo: "O Renascimento de Freeza ('F')", resumo: "Freeza retorna na forma Golden. Lançado como filme e depois adaptado no segundo arco do anime.", sagaFiltros: ["Saga Freeza Dourado (Super)"] },
            { ano: "779", titulo: "Torneio do Universo 6 vs 7", resumo: "Bills e Champa organizam o torneio entre os dois universos.", sagaFiltros: ["Saga Torneio U7 vs U6 (Super)"] },
            { ano: "779–780", titulo: "Goku Black e Trunks do Futuro", resumo: "Saga de Goku Black e Trunks do Futuro.", sagaFiltros: ["Saga Trunks do Futuro (Super)"] },
            { ano: "780", titulo: "O Torneio do Poder", resumo: "O Torneio do Poder reúne os universos na arena da sobrevivência.", sagaFiltros: ["Saga Torneio do Poder (Super)"] },
            { ano: "780", titulo: "Dragon Ball Super: Broly (filme)", resumo: "Logo após o fim do Torneio do Poder, Broly reaparece na nova continuidade canônica.", sagaFiltros: ["Saga Broly (Super)"] },
            { ano: "781", titulo: "Moro, o Devorador de Planetas", resumo: "Saga de Moro, o Devorador de Planetas (exclusivo do mangá no momento).", sagaFiltros: ["Saga Moro (Super)"] },
            { ano: "781 (Final)", titulo: "Granolah, o Sobrevivente", resumo: "Saga de Granolah, o Sobrevivente (exclusivo do mangá no momento).", sagaFiltros: ["Saga Granolah (Super)"] },
            { ano: "783", titulo: "Dragon Ball Super: Super Hero (filme)", resumo: "Ocorre pouco antes do epílogo final de DBZ (Pan já está com 3 anos).", sagaFiltros: ["Super Hero"] }
          ]
        },
        {
          era: "Jogos",
          cor: "#9d8cff",
          descricaoEra: "Cronologias expandidas dos videogames.",
          entradas: [
            { ano: "1000", titulo: "Dragon Ball Xenoverse 3", resumo: "Jogo que será lançado em 2027 com história inédita, explorando uma nova geração de heróis sob a orientação do Great Saiyan Squad." }
          ]
        }
      ]
    },
    {
      nome: "Ramificação 2 — Continuidade Alternativa (Toei)",
      cor: "#e0529c",
      eras: [
        {
          era: "Dragon Ball GT",
          cor: "#e0529c",
          descricaoEra: "No universo original da Toei Animation, GT ocorre cinco anos após Goku partir com Oob no epílogo do Z.",
          entradas: [
            { ano: "789", titulo: "Esferas Negras e Baby", resumo: "Goku é transformado em criança por Pilaf com as Esferas Negras e parte pelo espaço com Trunks e Pan. Ocorre também a saga de Baby.", sagaFiltros: ["Saga Viagem pelo Universo (GT)", "Saga Baby (GT)"] },
            { ano: "790", titulo: "Super Androide 17 e Dragões Malignos", resumo: "Sagas do Super Androide 17 e a batalha final contra os Dragões Malignos.", sagaFiltros: ["Saga Super 17 (GT)"] },
            { ano: "889", titulo: "O Legado de um Herói", resumo: "Especial com Goku Jr. e Vegeta Jr. se enfrentando no Torneio de Artes Marciais, 100 anos no futuro." }
          ]
        }
      ]
    }
  ]
};

/* ─── BATALHAS ÉPICAS (não são apenas canônicas) ─────────────── */
const BATALHAS = [
  // Dragon Ball (Clássico) — artes marciais, técnica e superação física
  { id: 1, epoca: "Dragon Ball (Clássico)", era: "Dragon Ball (Clássico)", titulo: "Goku vs. Piccolo Daimaoh",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Piccolo Daimaoh", char: "Piccolo Daimaoh" }],
    descricao: "A primeira vez que Goku luta com verdadeiro instinto assassino para vingar Kuririn. O soco final, concentrando todo o Ki restante em um único braço para atravessar o peito do Rei Demônio, é um marco histórico." },
  { id: 2, epoca: "Dragon Ball (Clássico)", era: "Dragon Ball (Clássico)", titulo: "Goku vs. Piccolo Jr. (23º Torneio)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Piccolo Jr.", char: "Piccolo" }],
    descricao: "Uma batalha brutal e tática. O ápice do combate raiz antes dos níveis de poder explodirem, culminando com Goku vencendo usando a regra de queda fora do ringue e aprendendo a voar no último segundo." },
  { id: 3, epoca: "Dragon Ball (Clássico)", era: "Dragon Ball (Clássico)", titulo: "Goku vs. Tenshinhan (22º Torneio)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Tenshinhan", char: "Tenshinhan" }],
    descricao: "Um confronto de estilos e ideologias. Tenshinhan demonstrando o Kikoho pela primeira vez e Goku usando o Kamehameha para se impulsionar no ar." },
  { id: 4, epoca: "Dragon Ball (Clássico)", era: "Dragon Ball (Clássico)", titulo: "Mestre Kame (Jackie Chun) vs. Goku",
    ladoA: [{ display: "Jackie Chun", char: "Mestre Kame" }], ladoB: [{ display: "Goku", char: "Son Goku" }],
    descricao: "O mestre garantindo que o aluno não vença seu primeiro torneio para não perder a humildade. A luta termina com a destruição da Lua e um golpe duplo de exaustão." },
  { id: 5, epoca: "Dragon Ball (Clássico)", era: "Dragon Ball (Clássico)", titulo: "Goku vs. Tao Pai Pai",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Tao Pai Pai", char: "Tao Pai Pai" }],
    descricao: "A primeira derrota esmagadora de Goku. O retorno após o treinamento na Torre Karin mostra uma diferença brutal de velocidade e leitura de movimentos." },

  // Dragon Ball Z — escalas planetárias e a lenda do Super Saiyajin
  { id: 6, epoca: "Saga Majin Boo (Z)", era: "Dragon Ball Z", titulo: "Goku vs. Majin Vegeta",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Majin Vegeta", char: "Vegeta" }],
    descricao: "A catarse de uma rivalidade engarrafada por anos, resultando em um combate cru, violento e em perfeita igualdade técnica no nível Super Saiyajin 2." },
  { id: 7, epoca: "Saga Freeza (Z)", era: "Dragon Ball Z", titulo: "Goku vs. Freeza (Namekusei)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Freeza", char: "Freeza" }],
    descricao: "A luta mais longa dos animes. A transição do desespero absoluto para o lendário despertar do Super Saiyajin, mudando a história da cultura pop para sempre." },
  { id: 8, epoca: "Saga Cell (Z)", era: "Dragon Ball Z", titulo: "Gohan vs. Cell",
    ladoA: [{ display: "Gohan", char: "Gohan" }], ladoB: [{ display: "Cell", char: "Cell" }],
    descricao: "O estopim do Super Saiyajin 2. A fúria fria e controlada de Gohan dominando a perfeição biológica de Cell com impactos físicos que faziam o vilão regurgitar os androides." },
  { id: 9, epoca: "Saga Cell (Z)", era: "Dragon Ball Z", titulo: "Piccolo vs. Androide 17",
    ladoA: [{ display: "Piccolo", char: "Piccolo" }], ladoB: [{ display: "Androide 17", char: "Androide 17" }],
    descricao: "A melhor luta sem a presença de um Saiyajin em DBZ. Estratégia pesada, resistência infinita do ciborgue contra o poder renovado da fusão de Piccolo com Kami-Sama." },
  { id: 10, epoca: "Saga Androide (Z)", era: "Dragon Ball Z", titulo: "Vegeta vs. Androide 18",
    ladoA: [{ display: "Vegeta", char: "Vegeta" }], ladoB: [{ display: "Androide 18", char: "Androide 18" }],
    descricao: "A quebra do orgulho recém-descoberto do Super Saiyajin de Vegeta, mostrando que energia ilimitada eventualmente vence picos de poder que desgastam a estamina." },
  { id: 11, epoca: "Saga Cell (Z)", era: "Dragon Ball Z", titulo: "Goku vs. Cell",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Cell", char: "Cell" }],
    descricao: "O combate de abertura dos Jogos de Cell. Extremamente técnico, veloz e cheio de variações de Ki, incluindo o icônico Kamehameha com Teletransporte." },
  { id: 12, epoca: "Saga Majin Boo (Z)", era: "Dragon Ball Z", titulo: "Goku vs. Majin Boo (Gordo)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Majin Boo", char: "Majin Boo Gordo (Boo Gordo)" }],
    descricao: "A chocante revelação do Super Saiyajin 3, abalando a própria Terra apenas com a pressão e densidade da aura." },
  { id: 13, epoca: "Saga Majin Boo (Z)", era: "Dragon Ball Z", titulo: "Vegito vs. Super Boo",
    ladoA: [{ display: "Vegito", char: "Vegito" }], ladoB: [{ display: "Super Boo", char: "Majin Boo Gordo (Boo Gordo)" }],
    descricao: "A humilhação tática. A fusão Potara brincando com o vilão mais forte do universo para forçar uma absorção e resgatar a família." },
  { id: 14, epoca: "Saga Majin Boo (Z)", era: "Dragon Ball Z", titulo: "Goku e Vegeta vs. Kid Boo",
    ladoA: [{ display: "Goku", char: "Son Goku" }, { display: "Vegeta", char: "Vegeta" }], ladoB: [{ display: "Kid Boo", char: "Majin Boo Gordo (Boo Gordo)" }],
    descricao: "O esforço coletivo final no Planeta Supremo, combinando táticas de sobrevivência, distrações e o acúmulo de energia da Genki Dama." },

  // Dragon Ball Super — Ki Divino e o multiverso
  { id: 15, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku vs. Freeza Dourado",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Freeza Dourado", char: "Freeza" }],
    descricao: "O aguardado reencontro. A batalha é um estudo puro de gestão de Ki: a serenidade e o controle perfeito de estamina do Super Saiyajin Blue contra o poder bruto, porém de rápido e fatal desgaste, da forma Golden de Freeza." },
  { id: 16, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku vs. Hit (Torneio do Universo 6)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Hit", char: "Hit" }],
    descricao: "A quebra das leis temporais. O alinhamento da estabilidade de Ki do Super Saiyajin Blue permitiu a sobreposição técnica do Kaioken, multiplicando os atributos físicos a um nível capaz de romper a técnica de Salto no Tempo." },
  { id: 17, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Vegito Blue vs. Zamasu Fundido",
    ladoA: [{ display: "Vegito Blue", char: "Vegito" }], ladoB: [{ display: "Zamasu Fundido", char: "Zamasu Fundido" }],
    descricao: "Divindades em colisão. O uso de técnicas precisas como a Espada Espiritual de Ki e o Final Kamehameha contra um ser em desestabilização genética." },
  { id: 18, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku vs. Jiren (Torneio do Poder)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Jiren", char: "Jiren" }],
    descricao: "A quebra da casca do Instinto Superior. A fluidez defensiva involuntária contra a força esmagadora e irredutível do campeão do Universo 11." },
  { id: 19, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku, Freeza e Androide 17 vs. Jiren",
    ladoA: [{ display: "Goku", char: "Son Goku" }, { display: "Freeza", char: "Freeza" }, { display: "Androide 17", char: "Androide 17" }], ladoB: [{ display: "Jiren", char: "Jiren" }],
    descricao: "O sacrifício tático. A aliança mais improvável da franquia trabalhando em uma coreografia desesperada para derrubar a muralha final." },
  { id: 20, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku vs. Bills (Batalha dos Deuses)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Bills", char: "Bills" }],
    descricao: "A introdução ao abismo de poder que separa os mortais das Divindades da Destruição." },
  { id: 21, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Vegeta vs. Toppo",
    ladoA: [{ display: "Vegeta", char: "Vegeta" }], ladoB: [{ display: "Toppo", char: "Toppo" }],
    descricao: "A recusa de Vegeta em abandonar seus ideais. O uso da Explosão Final, desta vez sobrevivendo, para obliterar a energia de destruição (Hakai) de Toppo." },
  { id: 22, epoca: "Dragon Ball Super", era: "Dragon Ball Super", titulo: "Goku vs. Goku Black e Zamasu",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Goku Black", char: "Goku Black" }, { display: "Zamasu", char: "Zamasu" }],
    descricao: "O momento em que Goku descobre o destino de sua família no futuro e entra em um estado de fúria cega, sobrepujando dois deuses ao mesmo tempo." },

  // Filmes e Dragon Ball GT — animações de altíssima qualidade e conceitos imponentes
  { id: 23, epoca: "Dragon Ball Super", era: "Filmes e GT", titulo: "Gogeta vs. Broly (DBS: Broly)",
    ladoA: [{ display: "Gogeta", char: "Gogeta" }], ladoB: [{ display: "Broly", char: "Broly" }],
    descricao: "Um espetáculo visual sem precedentes. A fusão Metamoru brincando com dimensões ao enfrentar o poder bruto e crescente do Lendário Super Saiyajin." },
  { id: 24, epoca: "Saga Cell (Z)", era: "Filmes e GT", titulo: "Gohan vs. Bojack (A Batalha nos Dois Mundos)",
    ladoA: [{ display: "Gohan", char: "Gohan" }], ladoB: [{ display: "Bojack", char: "Bojack" }],
    descricao: "Gohan canalizando a frieza implacável do Super Saiyajin 2 para atravessar fisicamente os piratas espaciais." },
  { id: 25, epoca: "Filme Z", era: "Filmes e GT", titulo: "Gogeta vs. Janemba (Uma Nova Fusão)",
    ladoA: [{ display: "Gogeta", char: "Gogeta" }], ladoB: [{ display: "Janemba", char: "Janemba" }],
    descricao: "O uso do Quebrador de Poeira Estelar (Punidor de Almas) para desintegrar o mal puro de Janemba em questão de segundos." },
  { id: 26, epoca: "Saga Freeza (Z)", era: "Filmes e GT", titulo: "Goku vs. Cooler (Uma Vingança para Freeza)",
    ladoA: [{ display: "Goku", char: "Son Goku" }], ladoB: [{ display: "Cooler", char: "Cooler" }],
    descricao: "A resiliência de Goku contra a 5ª forma esmagadora do irmão de Freeza, revivendo o pássaro morto com seu Ki e empurrando a Supernova para o sol." },
  { id: 27, epoca: "Dragon Ball GT", era: "Filmes e GT", titulo: "Goku SSJ4 vs. Baby Vegeta (GT)",
    ladoA: [{ display: "Goku SSJ4", char: "Son Goku" }], ladoB: [{ display: "Baby Vegeta", char: "Baby" }],
    descricao: "A vingança dos Tsufurujins revertida pelo retorno às raízes primordiais dos Saiyajins (Oozaru) refinado na forma do Super Saiyajin 4." },
  { id: 28, epoca: "Dragon Ball GT", era: "Filmes e GT", titulo: "Gogeta SSJ4 vs. Omega Shenron (GT)",
    ladoA: [{ display: "Gogeta SSJ4", char: "Gogeta" }], ladoB: [{ display: "Omega Shenron", char: "Omega Shenron" }],
    descricao: "O ser supremo da era GT. Gogeta zombando do Dragão de 1 Estrela e anulando a energia negativa que ameaçava o universo com purificação pura de Ki." }
];

/* ─── FUSÕES ─────────────────────────────────────────────────── */
const FUSOES_METODOS = [
  {
    metodo: "Dança da Fusão",
    icone: "🕺",
    descricao: "Técnica Metamoru ensinada a Goku no Outro Mundo. Os dois guerreiros executam uma coreografia simétrica perfeita e precisam ter poderes e estaturas equivalentes. Dura 30 minutos (menos em formas de alto consumo de Ki). Qualquer erro na pose gera uma fusão falha — obesa ou esquelética — com fração mínima do poder."
  },
  {
    metodo: "Potara",
    icone: "🟢",
    descricao: "Fusão pelos brincos sagrados dos Kaioshins: cada guerreiro usa um brinco em orelhas opostas. Originalmente permanente para Kaioshins; para mortais dura cerca de 1 hora (menos em formas de alto consumo). Considerada superior à Dança da Fusão, sem exigência de poderes equivalentes."
  }
];

const FUSOES = [
  { metodo: "Dança da Fusão", componentes: ["Son Goku", "Vegeta"], resultado: "Gogeta",
    duracao: "30 minutos", obs: "Quando a pose falha, nasce Veku — fusão fraca e desajeitada (visto contra Janemba)." },
  { metodo: "Dança da Fusão", componentes: ["Goten", "Trunks (Presente)"], resultado: "Gotenks",
    duracao: "30 minutos (5 minutos em SSJ3)", obs: "Os erros de coreografia geraram o Gotenks gordo e o Gotenks magro." },
  { metodo: "Dança da Fusão", componentes: ["Abo", "Kado"], resultado: "Aka",
    duracao: "30 minutos", obs: "Soldados remanescentes do exército de Freeza (especial 'O Retorno de Son Goku e seus amigos!')." },
  { metodo: "Potara", componentes: ["Son Goku", "Vegeta"], resultado: "Vegito",
    duracao: "~1 hora (mortais)", obs: "Desfez-se dentro de Super Boo; em Super, o limite de 1 hora foi quebrado pelo consumo do Blue." },
  { metodo: "Potara", componentes: ["Caulifla", "Kale"], resultado: "Kefla",
    duracao: "~1 hora (mortais)", obs: "Primeira fusão Potara feminina, no Torneio do Poder." },
  { metodo: "Potara", componentes: ["Kaioshin do Leste / Shin", "Kibito"], resultado: "Kaioshin de Kibito (Kibito Kai)",
    duracao: "Permanente (Kaioshins)", obs: "Desfeita posteriormente com as Esferas do Dragão de Namekusei." },
  { metodo: "Potara", componentes: ["Goku Black", "Zamasu"], resultado: "Zamasu Fundido",
    duracao: "Permanente (ambos divinos)", obs: "A imortalidade de Zamasu corrompeu a fusão, causando a desestabilização do corpo." }
];
