# Project pages

Static pages used during the project; the article does not depend on them.

| Page | Content |
|---|---|
| `taches.html` | task board (drag and drop, dependencies, statuses shared through `data/board-state.json`) |
| `plan.html` | week-by-week plan |
| `articles.html` | verified bibliography |
| `vpcc-energymap.html` | interactive explorer of the V-PCC pipeline |

To use the board with saving enabled (a browser cannot write files on its own):

```bash
python scripts/board_server.py
# then open http://127.0.0.1:8750/web/taches.html
```
