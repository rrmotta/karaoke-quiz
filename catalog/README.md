# catalog

Pipeline de catalogação. Veja o [README principal](../README.md) para os comandos e
[docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) para o desenho.

## Comandos

| Comando | O que faz |
|---|---|
| `catalog init-db` | Cria o banco SQLite |
| `catalog channels check` | Confere na API se cada canal de `data/channels.json` existe (nome, inscritos, vídeos) |
| `catalog crawl [--channel ID] [--max-videos N]` | Lista os uploads de cada canal e grava título, duração e se permite incorporação |
| `catalog enrich [--limit N]` | Busca ano, gêneros e tipo/gênero do artista no MusicBrainz (1 req/s) |
| `catalog lyrics [--limit N]` | Busca letra sincronizada no LRCLIB |
| `catalog categorize [--rules arquivo]` | Aplica as regras de `data/categories.json` |
| `catalog calibrate VIDEO_ID OFFSET_MS` | Grava o deslocamento entre a letra original e o vídeo |
| `catalog stats` | Resumo do catálogo por categoria |
| `catalog export-round --category ID` | Sorteia uma música e imprime uma rodada em JSON (depuração) |
| `catalog export-index [--out ../game/data]` | Gera o índice de busca do jogo e as letras por música |
| `catalog import-calibrations ARQUIVO` | Importa o `calibrations.json` baixado de `game/calibrate.html` |

## Canais

Veja [docs/CHANNELS.md](../docs/CHANNELS.md). A lista fica versionada em `data/channels.json`.

## Chave da API

`YOUTUBE_API_KEY` no `.env`. O cliente envia a chave no cabeçalho `X-Goog-Api-Key`, nunca na URL.
