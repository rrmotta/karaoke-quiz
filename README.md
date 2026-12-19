# karaoke-quiz

Jogo musical no estilo "continue a música": um instrumental de karaokê toca, para num ponto
da letra e o jogador precisa continuar cantando a partir dali.

> Nome provisório. Não use "Qual é a Música?" — é marca/formato do SBT.

## Estrutura

| Pasta | O que é |
|---|---|
| [`catalog/`](catalog/) | Pipeline em Python que cataloga vídeos de karaokê do YouTube (só metadados), identifica artista/música, enriquece com MusicBrainz, busca letras sincronizadas no LRCLIB, classifica em categorias e exporta rodadas para o jogo. |
| [`game/`](game/) | Protótipo web que toca o vídeo incorporado (YouTube IFrame API), pausa no ponto da rodada e revela a continuação. |
| [`docs/`](docs/) | Arquitetura, notas jurídicas e roadmap. |
| [`.github/`](.github/) | CI, templates de issue/PR e Dependabot. |

## Começando

```bash
cd catalog
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # coloque sua YOUTUBE_API_KEY
cp data/channels.example.json data/channels.json

catalog init-db
catalog crawl                   # lista os vídeos dos canais
catalog enrich                  # MusicBrainz (ano, gênero, tipo de artista)
catalog lyrics                  # LRCLIB (letras com tempo por verso)
catalog categorize              # aplica data/categories.json
catalog export-round --category grunge --out ../game/rounds/round.json
```

Para abrir o protótipo do jogo:

```bash
cd game && python -m http.server 8000   # abra http://localhost:8000
```

## Leia antes de usar em produção

- [docs/LEGAL.md](docs/LEGAL.md): o que pode e o que não pode ser feito com essas músicas.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): fluxo de dados e modelo do banco.
- [docs/ROADMAP.md](docs/ROADMAP.md): próximas etapas.

## Fluxo de trabalho

- `main` é protegida: toda mudança entra por pull request com CI verde.
- Branches: `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- Commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
