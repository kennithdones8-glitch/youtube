# The Unknown Files

A studio that runs on your own computer and makes animated educational Shorts: it finds a subject, reads published
research, writes a script, stages it in 3D with Milo, a small black cartoon cat, narrates it, edits it, checks it, and then waits for
your approval. No accounts, no subscriptions, no paid services.

## Start (Mac)

Double-click **Start Studio.command** once. (If macOS blocks it: right-click, then Open.) It installs everything, about 15 GB
with the writing models, moves the studio to `UnknownKittyFiles` in your home folder and puts **Unknown Kitty Files** in Applications.

After that, open that app to see the studio. You never need Terminal. The studio:

- starts when you log in, works in the background and keeps the Mac awake while it has work
- starts again by itself after a crash, and carries on from the last finished frame
- opens the writing program, downloads what is missing, and waits when the internet is away
- tries a failed video twice more before asking for your help, and shows a notification when something needs you
- updates itself between two videos, and goes back if a new version does not start (you can switch this off in Settings)

You approve every finished video. Scripts wait for your OK too, unless you switch that off in Settings.

## Commands, for those who like them

Nobody needs these. Run them in Terminal from this folder, each starting with `uv run ufiles`:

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
