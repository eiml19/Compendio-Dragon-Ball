const MUNDOS = [
  {id: 1, nome: "Terra", tipo: "Planeta", descricao: "O planeta natal de muitos heróis. Lar de humanos, Saiyajins e muitos outros seres.", populacao: "Bilhões", status: "Ativo", sagaEstreia: "Dragon Ball", habitantes: ["Son Goku", "Vegeta", "Gohan", "Bulma"]},
  {id: 2, nome: "Namek", tipo: "Planeta", descricao: "Planeta da raça Namekusei-jin. Conhecido pelos Dragon Balls de Namek.", populacao: "Milhões", status: "Destruído", sagaEstreia: "Dragon Ball Z", habitantes: ["Piccolo", "Kami", "Rei Kai"]},
  {id: 3, nome: "Planeta Vegeta", tipo: "Planeta", descricao: "Planeta natal dos Saiyajins. Destruído por Freeza.", populacao: "Extinto", status: "Destruído", sagaEstreia: "Dragon Ball Z", habitantes: []},
  {id: 4, nome: "Universo 6", tipo: "Universo", descricao: "Universo irmão do Universo 7. Contém Hit, Caulifla e Kale.", populacao: "Bilhões", status: "Ativo", sagaEstreia: "Dragon Ball Super", habitantes: ["Hit", "Caulifla", "Kale", "Kefla"]},
  {id: 5, nome: "Universo 11", tipo: "Universo", descricao: "Universo forte com o Deus da Destruição Vermoud e os Pride Troopers.", populacao: "Bilhões", status: "Ativo", sagaEstreia: "Dragon Ball Super", habitantes: ["Jiren", "Top", "Dyspo"]},
  {id: 6, nome: "Palácio de Zeno", tipo: "Dimensão", descricao: "Dimensão fora do tempo onde Zeno-Sama reside. Centro do multiverso.", populacao: "Desconhecida", status: "Ativo", sagaEstreia: "Dragon Ball Super", habitantes: ["Zeno", "Zeno do Futuro"]},
  {id: 7, nome: "Planeta do Senhor Kaioh", tipo: "Dimensão", descricao: "Dimensão onde o Senhor Kaioh treina guerreiros. Lar de Goku após sua morte.", populacao: "Milhares", status: "Ativo", sagaEstreia: "Dragon Ball Z", habitantes: ["Senhor Kaioh", "Bubbles", "Gregory"]},
  {id: 8, nome: "Vampa", tipo: "Planeta", descricao: "Planeta desolado onde Broly foi exilado. Lar de Cheelai e Lemo.", populacao: "Centenas", status: "Ativo", sagaEstreia: "Dragon Ball Super", habitantes: ["Broly", "Cheelai", "Lemo"]},
  {id: 9, nome: "Cereal", tipo: "Planeta", descricao: "Planeta donde veio Granolah. Destruído pela Frente Gelada.", populacao: "Extinto", status: "Destruído", sagaEstreia: "Dragon Ball Super", habitantes: ["Granolah"]}
];

if (typeof module !== 'undefined' && module.exports) {
  module.exports = MUNDOS;
}
