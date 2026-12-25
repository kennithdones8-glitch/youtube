# The Unknown Files

A studio that runs on your own computer and makes animated educational Shorts: it finds a subject, reads published
research, writes a script, stages it in 3D with Milo, a small black cartoon cat, narrates it, edits it, checks it, and then waits for
your approval. No accounts, no subscriptions, no paid services.

## Start (Mac)

1. Install and open the free [Ollama](https://ollama.com/download) app.
2. Double-click **Start Studio.command**. The first run downloads about 1 GB of tools, plus about 14 GB for the two writing
   models. (If macOS blocks it: right-click, then Open.)
3. Your browser opens the dashboard. Choose **Make the next video**.

## Useful commands

Run these in Terminal from this folder, each starting with `uv run ufiles`:

| Command | What it does |
|---|---|
| `doctor` | Checks everything is installed |
| `bench` | Times both renderers on this computer and estimates hours per video |
| `discover` | Finds new topics |
| `make` | Makes one video now |
| `work --forever` | Stays open and keeps the stock of videos topped up |
| `youtube connect FILE`, `youtube sync` | View-only link to your channel's numbers ([steps](docs/CHANNEL.md)) |
| `status`, `pause`, `resume`, `retry JOB` | Control production |
| `say "Antikythera"` | Lets you hear a pronunciation (fix it in `assets/pronunciation.json`) |

## Settings

Create `config.json` with only what you want to change, for example:

```json
{"engine": "eevee", "render_width": 1080, "frame_step": 1, "voice": "am_michael", "host": true}
```

`render_width` 720 and `frame_step` 2 are the quick defaults: 15 real frames a second, smoothed to 30 and enlarged to
1080x1920. Use 1080 and 1 for best quality; it takes several times longer.

More: [channel, posting and analytics](docs/CHANNEL.md), [how it works](docs/ARCHITECTURE.md), [audit and roadmap](docs/AUDIT.md), [fixing problems](docs/TROUBLESHOOTING.md).
