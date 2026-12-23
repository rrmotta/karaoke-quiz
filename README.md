# karaoke-quiz

Jogo musical no estilo "continue a música": um instrumental de karaokê toca, para num ponto
da letra e o jogador precisa continuar cantando a partir dali.

> Nome provisório. Não use "Qual é a Música?" — é marca/formato do SBT.

## Estrutura

| Pasta | O que é |
|---|---|
| [`catalog/`](catalog/) | Pipeline em Python que cataloga vídeos de karaokê do YouTube (só metadados), identifica artista/música, enriquece com MusicBrainz, busca letras sincronizadas no LRCLIB, classifica em categorias e exporta o índice de busca do jogo. |
| [`catalog/data/channels.json`](catalog/data/channels.json) | Lista curada de canais de karaokê (ver [docs/CHANNELS.md](docs/CHANNELS.md)). |
| [`game/`](game/) | Protótipo web: busca músicas no índice, toca o vídeo no player oficial do YouTube, pausa num verso e revela a continuação. Inclui a página de calibração (`calibrate.html`). |
| [`docs/`](docs/) | Arquitetura, notas jurídicas e roadmap. |
| [`.github/`](.github/) | CI, templates de issue/PR e Dependabot. |

## Começando

```bash
cd catalog
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # coloque sua YOUTUBE_API_KEY

catalog init-db
catalog channels check          # confirma os canais de data/channels.json
catalog crawl                   # lista os vídeos dos canais
catalog enrich                  # MusicBrainz (ano, gênero, tipo de artista)
catalog lyrics                  # LRCLIB (letras com tempo por verso)
catalog categorize              # aplica data/categories.json
catalog export-index            # gera game/data/ (índice de busca + letras)
```

Para abrir o protótipo do jogo:

```bash
cd game && python -m http.server 8000   # abra http://localhost:8000
```

- `index.html`: busca por artista/música, filtro por categoria, música aleatória e rodada "continue a música".
- `calibrate.html`: toque o vídeo, aperte Espaço no início de cada verso e baixe `calibrations.json`;
  depois rode `catalog import-calibrations calibrations.json` e `catalog export-index`.

## Leia antes de usar em produção

- [docs/LEGAL.md](docs/LEGAL.md): o que pode e o que não pode ser feito com essas músicas.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): fluxo de dados e modelo do banco.
- [docs/CHANNELS.md](docs/CHANNELS.md): canais, campos e custo de cota.
- [docs/ROADMAP.md](docs/ROADMAP.md): próximas etapas.

## Fluxo de trabalho

- `main` é protegida: toda mudança entra por pull request com CI verde.
- Branches: `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- Commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
