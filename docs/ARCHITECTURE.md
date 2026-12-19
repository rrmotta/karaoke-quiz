# Arquitetura

## Fluxo de dados

```
channels.json ──► crawl (YouTube Data API) ──► videos
                                                │ parse do título (artista / música)
                                                ▼
                                              songs ──► enrich (MusicBrainz) ──► ano, gênero, tipo/gênero do artista
                                                │
                                                ├──► lyrics (LRCLIB) ──► lyric_lines (tempo por verso)
                                                │
                                                └──► categorize (categories.json) ──► song_categories
                                                                                  │
video_timing (offset calibrado por vídeo) ─────────────────────────────────────────┤
                                                                                  ▼
                                                                    export-round ──► JSON da rodada ──► game/
```

## Princípios

1. **Só metadados.** Nenhum áudio ou vídeo é baixado. O jogo toca o vídeo incorporado oficial.
2. **Cota da API.** A listagem usa `playlistItems.list` (1 unidade por 50 vídeos), nunca `search.list` (100 unidades).
3. **Atualização.** Os Termos da API do YouTube pedem que dados guardados sejam atualizados ou apagados em até 30 dias:
   rode `catalog crawl` periodicamente (há um job agendado em `.github/workflows/refresh.yml`, desligado por padrão).
4. **Fontes abertas** para enriquecimento: MusicBrainz (CC0, 1 req/s com User-Agent identificado) e LRCLIB.

## Banco (SQLite)

| Tabela | Conteúdo |
|---|---|
| `channels` | Canal, handle, formato do título, playlist de uploads, última varredura |
| `videos` | ID do vídeo, título bruto, duração, se permite incorporação, `song_id` |
| `songs` | Artista + música normalizados, IDs do MusicBrainz, ano, gêneros, tipo/gênero do artista |
| `lyric_lines` | Versos com início em milissegundos (referência: gravação original) |
| `video_timing` | Diferença entre o tempo do LRC original e o vídeo de karaokê (calibrado manualmente) |
| `song_categories` | Música ↔ categoria |

O esquema está em [`catalog/src/catalog/schema.sql`](../catalog/src/catalog/schema.sql).
Ao crescer, o mesmo esquema migra para Postgres sem mudanças relevantes.

## Tempo da letra × vídeo de karaokê

O LRCLIB traz o tempo de cada verso na **gravação original**. O vídeo de karaokê costuma ter o mesmo andamento,
mas com introdução deslocada. Por isso cada vídeo tem um `offset_ms` em `video_timing`
(`tempo_no_vídeo = tempo_no_LRC + offset_ms`). Rodadas só são exportadas para vídeos calibrados,
a menos que se use `--allow-uncalibrated`.
