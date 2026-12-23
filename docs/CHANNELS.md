# Canais de karaokê

A lista que o catálogo varre fica em [`catalog/data/channels.json`](../catalog/data/channels.json).
Os IDs (UC...) foram levantados em páginas públicas de estatísticas (vidIQ e espelhos do YouTube) e ainda
precisam ser confirmados na API oficial com `catalog channels check`, que gasta 1 unidade de cota.

| Canal | Idioma | Foco | Prioridade | Observação |
|---|---|---|---|---|
| Sing King | en | pop, hits atuais, divas | 1 | Maior canal de karaokê do YouTube; títulos "Artista - Música (Karaoke Version)" |
| KaraFun Karaoke | en | pop, rock, clássicos, Disney | 1 | |
| Stingray Karaoke | en | pop, rock, country | 1 | Biblioteca licenciada; candidata a parceria B2B |
| Clubinho do Karaokê | pt | sertanejo, pagode, MPB, rock nacional | 1 | Títulos com ordem mista |
| Sing2Piano | en | piano, musicais, Disney | 2 | Só piano |
| My All Time Karaoke | en | clássicos 70–90 | 2 | |
| Vocal Star Karaoke | en | pop, rock | 2 | |
| Muramatsu Karaoke | pt | MPB, internacional | 2 | ID visto só em espelho: confirmar |
| Karaokê Viny Teclas | pt | sertanejo, gospel, MPB | 2 | |
| CC Karaoke | en | pop | 3 | |
| Musisi Karaoke | en | pop, baladas | 3 | |
| Zoom Karaoke Official | en | rock, pop britânico | 3 | ID visto só em espelho: confirmar |

## Campos

| Campo | Obrigatório | Significado |
|---|---|---|
| `id` ou `handle` | um dos dois | ID do canal (`UC` + 22 caracteres) ou `@handle`. Prefira o ID: não muda. |
| `name` | não | Nome exibido no jogo. |
| `title_format` | não (padrão `auto`) | `artist_first`, `song_first` ou `auto`. No `auto`, o catálogo descobre a ordem sozinho: artistas se repetem entre os vídeos de um canal, nomes de música não. Funciona até em canais com ordem misturada. |
| `priority` | não (padrão 3) | 1 a 5. Quando a mesma música existe em mais de um canal, o jogo usa primeiro o vídeo calibrado e, entre os não calibrados, o canal de menor número. |
| `language`, `focus`, `notes`, `source` | não | Documentação: idioma, gêneros fortes, observações e de onde veio o ID. |

## Como adicionar um canal

1. Pegue o ID na página do canal (Compartilhar → Copiar ID do canal) ou o `@handle` do endereço.
2. Acrescente a entrada em `channels.json` e rode `catalog channels check`.
3. Rode `catalog crawl --channel <id ou @handle>` e confira o resumo: "N vídeos, M identificados".
   Se poucos títulos forem identificados, o canal usa um formato diferente: abra uma issue.

## Custo de cota (YouTube Data API, 10.000 unidades/dia por padrão)

| Operação | Custo |
|---|---|
| Conferir até 50 canais | 1 |
| Listar 50 vídeos de um canal | 1 (lista) + 1 (detalhes) |
| Canal com 5.000 vídeos | cerca de 200 |
| Busca ao vivo no jogo (opcional) | 100 por busca |

Varrer todos os canais da lista cabe com folga em um dia de cota.
