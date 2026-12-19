# catalog

Pipeline de catalogação. Veja o [README principal](../README.md) para os comandos e
[docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) para o desenho.

## Comandos

| Comando | O que faz |
|---|---|
| `catalog init-db` | Cria o banco SQLite |
| `catalog crawl [--channels arquivo]` | Lista os uploads de cada canal e grava título, duração e se permite incorporação |
| `catalog enrich [--limit N]` | Busca ano, gêneros e tipo/gênero do artista no MusicBrainz (1 req/s) |
| `catalog lyrics [--limit N]` | Busca letra sincronizada no LRCLIB |
| `catalog categorize [--rules arquivo]` | Aplica as regras de `data/categories.json` |
| `catalog calibrate VIDEO_ID OFFSET_MS` | Grava o deslocamento entre a letra original e o vídeo |
| `catalog stats` | Resumo do catálogo por categoria |
| `catalog export-round --category ID` | Sorteia uma música e gera o JSON de rodada para o jogo |

## Canais

`data/channels.json` (não versionado; copie de `channels.example.json`):

```json
[{"handle": "@exemplo", "title_format": "artist_first"}]
```

`title_format` diz a ordem no título: `artist_first` ("Artista - Música (Karaoke)") ou
`song_first` ("Música - Artista | Karaoke").
