# Roadmap

## Fase 0: Fundação (este commit)
- [x] Repositório, CI, templates
- [x] Catalogador: varredura de canais, parse de títulos, SQLite
- [x] Enriquecimento: MusicBrainz + LRCLIB
- [x] Categorias por regras
- [x] Exportação de rodada + protótipo web com pausa no verso

## Fase 1: Catálogo
- [x] Lista curada de canais de karaokê (`catalog/data/channels.json`, 12 canais)
- [x] Detecção automática da ordem artista/música nos títulos (inclusive canais mistos)
- [x] Índice de busca do jogo (`catalog export-index` → `game/data/`) e busca por artista/música/categoria
- [x] Ferramenta de calibração de offset (`game/calibrate.html` + `catalog import-calibrations`)
- [ ] Chave da YouTube Data API configurada e `catalog channels check` sem falhas
- [ ] Primeira varredura completa e índice publicado em `game/data/`
- [ ] Revisão manual de amostras por categoria
- [ ] Agendar a atualização de 30 dias (`refresh.yml`)

## Fase 2: Jogo
- [ ] Modo multijogador local (pontuação, rodadas)
- [ ] Reconhecimento de voz para validar a continuação (opcional)
- [ ] Banco migrado para Postgres + API

## Fase 3: Lançamento
- [ ] Decisão de licenciamento (catálogo B2B × regravação), ver [LEGAL.md](LEGAL.md)
- [ ] Nome e identidade definitivos
