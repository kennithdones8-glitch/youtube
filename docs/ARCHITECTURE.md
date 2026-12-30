# How it works

Each stage saves its result to `data/studio.db` before the next one starts. A crash or a failed stage never loses
finished work, and rendering resumes from the last finished frame.

| Stage | What happens | File |
|---|---|---|
| Research | Reads open papers (Europe PMC) and Wikipedia; extracts facts | `src/ufiles/research.py` |
| Script | Writes 6 to 9 lines, each tied to facts; rejected until every rule passes | `writer.py` |
| Storyboard | Picks sets, camera moves, and how the host plays each shot | `writer.py` |
| Narration | Speaks the script, then listens back to time every word | `voice.py` |
| Scene previews | One finished frame per shot, checked before the long render | `pipeline.py` |
| Animation | Renders every frame in Blender | `blender/` |
| Editing | Score, effects, captions, transitions, branding, export | `sound.py`, `edit.py` |
| Quality check | Decodes the finished file and measures it | `qc.py` |
| Approval | You decide, in the dashboard | `server.py` |

Your own ideas, scripts and posting days live in the `plans` table (`planner.py`).

Narration comes before animation because the length of each line sets the length of its shot and drives the host's mouth.

## How facts are kept honest

The model only points to a numbered sentence; code copies the quote. A fact is dropped if it contains a number the
quote lacks, or if a second pass finds that the quote does not support it. It counts as corroborated only when a paper
by different authors also says it. A script line may only use verified facts and the numbers in them.
This lowers the risk of errors but does not remove it: the checker is a small local model, so read the evidence list
before approving.

## Adding a scene

1. Write `my_scene(ctx)` in `blender/scenes.py` and add it to `SCENES`.
2. Describe it in `src/ufiles/catalog.json` so the director can choose it.
3. Give the host a place in `blender/staging.py`.
4. Make its picture for the dashboard: `uv run python scripts/world_art.py my_scene`.

A test fails if any of the three is missing.

## Longer videos later

Topics, sources, facts, sets and the host are independent of video length. Long form needs chapters, a landscape layout,
and a script planner that works chapter by chapter.

## Running by itself

`scripts/app.sh` makes the app and a macOS launch agent that keeps `scripts/run.sh` running. `run.sh` puts a waiting update in place,
starts the dashboard and rolls back if the new version does not answer: old files come back and files that only the new version had go. Only a version whose tests passed on GitHub is fetched (`keeper.tested`, `.github/workflows/tests.yml`). Once a minute `keeper.py` looks after everything else: the writing
model, stopped or stuck workers, second tries, disk space, posting and looking for updates. One part failing never stops the others.
A copy of the history is made every day and before every update (`data/backups`, `upgrades.py`). Upgrades of the database only add to it, so an older version can still open it. A video that stops the computer three times at the same place is set aside. What the renderer and the writer say is in `data/work.log`.
A missing internet connection or writing model puts a video on hold with growing waits; it does not count as a failure.

## Several channels

The first channel lives in `data/` with its settings in `config.json`. Every other one is a folder `data/channels/NAME/` with the same contents: `studio.db`, `config.json`, `jobs/`, `private/`. `config.use(name)` sets the channel in hand; `config.DATA`, `config.DB_PATH` and `config.CATEGORIES` follow it. Settings that belong to the computer (`config.MACHINE`: renderer, models) always come from the first `config.json`. One renderer and one writer serve all channels in turn (`cli.work`, `channels.Hub`). The page asks for `/c/NAME/api/...`; addresses without `/c/` mean the first channel.

## Comedy channels
A channel with `"format": "comedy"` makes up stories for TikTok instead of researching facts for YouTube. It runs through the same eight stages, and `comedy.py` takes over where they differ:
- **Script**: scenes, and lines with who speaks, what they do and feel, and a comic sound. A small free model loses the thread of a whole script (it was tried: it went in circles), so the studio keeps the structure. A premise from `stories/comedy/premises.json` is what happens, step by step, and a twist; the hook and the last line are used word for word, and the model writes one moment at a time in between. Repeats, raw names and missing people are caught, and a story that still fails is refused. When the premises run low, the model thinks of new ones in the same form. Finished stories also come along; `order.txt` lists them, and `dates` keeps a story for its season.
- **Storyboard**: `direct()` turns every sentence or so into a cut and picks the camera. `blender/sitcom.py` films it with the cast (`people.py`) in the places (`places.py`).
- **Plain voices**: with "Voice actors" off, every person has a free Kokoro voice with its own speed and pitch (`CAST`). They never take over by themselves: on a computer that cannot record the acted voices, such as a Mac with an Intel processor, the video waits as "needs voices" until its recordings are brought in (`ufiles voices pack` there, "Bring in the voices" here). A starred word such as `f***ing` is spoken as a harmless one and covered by a bleep, so the real word exists nowhere. Mouths take the shape of the letters that are said (`comedy.lips`: open, wide, round, closed, teeth), as loud as the sound is.
- **Styles**: a story is a normal scene, a `contest` (rounds, hearts over the two rivals that fall line by line, moves like a backflip or a dance, and a judge who holds up a number) or `told` (only Jay's calm voice, while the picture shows what he says). The shape of a premise in `formula.json` decides which; `comedy.contest` turns a written story into a match.
- **Moves**: `people.ACTS`. Those in `people.BIG` are filmed from head to toe, and `comedy.ROOM` lists what nobody can do in a chair. Shirts change from story to story (`comedy.WARDROBE`). `dribble` and `shoot` bring their own basketball (`people.ball_at`).
- **One voice each**: every person has one short recording, `assets/voices/<who>.flac`, designed once from the description in `actor.VOICES` (nobody real is copied). Chatterbox says everything in the voice of that recording. What somebody says in a row is one long take of up to 45 words (`comedy.flows`, `actor.breaths`), because separate lines sound like a robot; the pictures change on the words. `scripts/act.py` measures each take (length, pitch against `pitch.json`, croaking) and says it again if it strays; `actor.act` listens back and says it again when words are wrong. A line with `"flow": false` starts a new breath. A line with `"voice": "guy"` is said in somebody else's voice, for a fake accent that slips.
- **Three ways to record** (`voice_engine`): `mix` is the owner's choice (heard blind, December 30, 2026): `scripts/act_turbo.py` decides how the line is said with Chatterbox Turbo, copying an example in `assets/voices/light`, and `scripts/act.py` makes the sound from those speech sounds in the voice of `assets/voices/sound`. That is one step; turning finished sound into another voice made it robotic. Moose chuckles or sighs now and then (`actor.human`); captions never show it. `full` is the full Chatterbox alone, `light` is Turbo alone: 700 MB, and it needs no PyTorch, so an Intel Mac can do it. A video whose full recordings are all there keeps them; one video never mixes ways.
- **Pictures first** (`approve_pictures`): after one still of every shot the video waits as "picture review". `eyes.py` looks at each still, from where the heads really are (`sitcom.witness`) and from the picture itself: a face covered, cut off, under the captions, too small, one head right behind another, too dark or washed out. What it finds it first tries to repair by moving the camera a little (`eyes.settle`), and says what is left. It never says that a video is good. Changes to camera and light are kept in the database (`shots`), and only pictures that changed are drawn again.
- **Light**: a scene can have `"light"`: `golden`, `gloomy`, `tense` or `party` (`comedy.LIGHTS`).
- **Room sound**: `comedy.stage` puts the talk in the room (echo and a quiet background for each place), but the storyteller's asides stay dry. Music ducks under the talk and goes quiet in a pause. Gaps between lines follow the feelings; `"cut": true` lets a line cut in before the last one ends.
- **Notes on a script** (`craft.py`): what the first line does, which words come back, how it ends, how long one person talks, and what it shares with the stories before it. Every note says what was counted; there is no score. A comedy and a true story get different notes. The owner's answer to "People will send this to ..." is kept in the setting `send`.
- **Results** (`results.py`, table `results`): one reading a day for each video and platform, YouTube's by itself and TikTok's typed in. Videos are only compared at about 72 hours.
- **Money** (`money.py`, tables `money`, `deals`, `offers`): a line can name the video it belongs to, so each video shows what it earned and cost. A sponsored video names its partner at the top of its description, and the studio never posts it by itself, because only the owner can switch on the paid-promotion label. Links that pay are added to YouTube descriptions with "#ad". The platforms' rules stand in `RULES` with the page and the day they were read; after 45 days the page says to check again. The forecast is a range from the channel's own slowest and fastest weeks, and says nothing before three weeks were seen.
- **What people look up** (`radar.py`): once a day, which Wikipedia pages are read at least twice as much as a week before. No account, nothing about the owner is sent; real people and tragedies are left out. Only hints: nothing is made of them until the owner says so.
- **Check-up** (`checkup.py`): once a week and on request every part is really tried: the history and the newest safety copy are read through, a file is written, a tiny clip is encoded, Blender is started. The same page puts the warnings of the last 30 days together by kind and says whether the videos they hit were finished after all.
- **Suggestions** (`advice.py`): what the owner's own 72-hour numbers say about length and posting time. At least four videos on each side, and a difference that chance alone makes less than one time in ten; none while a test runs. Nothing changes without a yes. Every change of a setting named in `NAMES` is remembered and can be undone; posting, money, sign-ins and updates are not among them.
- **Tests** (`trials.py`): one change at a time, half of the next videos each way. A side is called better only when luck would do the same at most one time in ten, and the owner decides whether to use it.
- **Lively cuts** (`cut_style`, `edit.moves`): a second picture of the same person is a little closer, a sound effect lands with a short shake, the last line creeps in. Off until the owner or a test turns it on.
- **Races**: `play` also knows `race`, `lead`, `drop`, `back` and `steal` in the gym: somebody runs, somebody does not (`blender/plays.py`, class `Race`).
- **Basketball**: a line in the gym with `"play": {"kind": "drive", "by": "jay", "on": "moose"}` shows a real play (`blender/plays.py`: drive, three, far, miss, cross, dunk): the defender guards and jumps, the ball goes where it should, the camera follows it, and everybody else stands at the side line.
- **What is said is seen**: props (`comedy.THINGS`), a crowd (`"fans": true` in a gym or a street, where it is a party with a horse; `"cam": "horse"` or `"party"` looks at it), a police car (`"cop": true`), a name on the house (`"sign": "BANK"`), a long dress (`"wear": {"lady": {"gown": [r, g, b]}}`).
- **Filming time**: three samples a pixel (`comedy.spec`). Six looked the same side by side and took twice as long.
- **Swearing**: `"swearing": "loud"` or `"bleep"`; captions have stars either way.
- **Checks**: whole story, bleeped words, several voices, not a repeat, and the length that the setting `length` asks for: `short` is under a minute, to grow; `rewards` is over a minute, which Creator Rewards asks for (`comedy.LENGTHS`).

To add a person, a place or a prop, add it to `people.CAST`, `places.PLACES` or `places.prop`, then to the same list in `comedy.py`, and put a picture in `assets/worlds` (`who_name.jpg`, `at_place.jpg`), made with `scripts/world_art.py who_name at_place`.

## The Mac app

`mac/Studio.swift` is a window around the studio's page. It carries the whole studio as `studio.tar.gz` and, when none is installed, runs
`scripts/mac.sh` and shows its progress. Closing it stops nothing: macOS keeps `scripts/run.sh` running. Other websites open in the browser.
GitHub builds it on a Mac (`.github/workflows/mac-app.yml`) and tries it there with `mac/try.sh`: install from nothing, open, close,
crash, open again. The finished app is under **Actions, Mac app, Artifacts**. Updates to the studio do not need a new app.
