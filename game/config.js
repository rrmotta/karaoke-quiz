// Configuração do protótipo.
// youtubeApiKey: opcional. Ativa a busca ao vivo nos canais curados quando a música ainda não está
// no índice local. Use uma chave de navegador RESTRITA por referenciador HTTP (Google Cloud Console),
// pois ela fica visível no código da página. Cada busca custa 100 unidades da cota diária.
export const config = {
  indexUrl: "data/index.json",
  lyricsUrl: (songId) => `data/lyrics/${songId}.json`,
  youtubeApiKey: "",
  leadInLines: 4,
  answerLines: 2,
};
