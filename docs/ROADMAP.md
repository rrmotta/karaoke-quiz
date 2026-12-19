# Roadmap

## Fase 0: Fundação (este commit)
- [x] Repositório, CI, templates
- [x] Catalogador: varredura de canais, parse de títulos, SQLite
- [x] Enriquecimento: MusicBrainz + LRCLIB
- [x] Categorias por regras
- [x] Exportação de rodada + protótipo web com pausa no verso

## Fase 1: Catálogo
- [ ] Lista curada de canais de karaokê (`catalog/data/channels.json`)
- [ ] Ferramenta de calibração de offset (tocar o vídeo e marcar o primeiro verso)
- [ ] Revisão manual de amostras por categoria
- [ ] Agendar a atualização de 30 dias (`refresh.yml`)

## Fase 2: Jogo
- [ ] Modo multijogador local (pontuação, rodadas)
- [ ] Reconhecimento de voz para validar a continuação (opcional)
- [ ] Banco migrado para Postgres + API

## Fase 3: Lançamento
- [ ] Decisão de licenciamento (catálogo B2B × regravação), ver [LEGAL.md](LEGAL.md)
- [ ] Nome e identidade definitivos
