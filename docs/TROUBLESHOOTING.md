# Fixing problems

Start with `uv run ufiles doctor`. It names what is missing.

| Problem | Fix |
|---|---|
| "Ollama is not running" | Open the Ollama app, then choose Retry on the job |
| "Only N facts could be verified" | The subject has too little open research. Pick another topic. |
| "No draft passed the script rules" | Choose Retry. If it repeats, pick another topic. |
| A name is said wrong | Add it to `assets/pronunciation.json`, check with `ufiles say`, then request a revision from Narration |
| Rendering is slow | Run `uv run ufiles bench` and use the faster renderer in `config.json` |
| The computer slept or crashed | Open the studio and choose Resume, or run `uv run ufiles work`. It carries on from the last finished frame. |
| Disk is filling up | Rendered frames live in `data/jobs/JOB/frames` and can be deleted once a video is approved |

Everything the studio makes is in `data/`. Copy that folder to back it up.
