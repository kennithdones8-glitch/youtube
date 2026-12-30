# How a Bro What Happened video is made

The rules for both channels, and what is still being tested, are in [STRATEGY.md](STRATEGY.md). They come first.

The race video (`stories/comedy/saving_it.json`) is the measure for all of them.

## The story

| Length | Words | For |
|---|---|---|
| under a minute, `"short": true` | 150 to 200 | growing; the owner asked for these on December 30 |
| over a minute | 205 to 300 | Creator Rewards, near 10,000 followers |

For a short one the owner sees a picture board of its shots before anything is recorded.
0. The first sentence is the whole joke in ten words or fewer, over a close-up (with or without a swear word: that is being tested, see STRATEGY.md): "My homeboy thinks he's a f***ing video game character!" Then what happened, in one sentence. Never open on "So we're at".
1. Jay, 17, rants about what his homeboy just did. Present tense, long run-on sentences: "so", "and", "and I'm like".
2. A small, real stake: a sandwich, forty dollars, a ride.
3. Moose has one line. It comes early, in the middle when it is worse, and last, when it means something new.
4. It gets worse three times, and Jay pays for it.
5. Jay swears in about every other line. The captions have stars.
6. Every line needs a picture: who does what, with which thing in hand.

Lines of three words or fewer come out croaky. Give them five: "Relax, bro. I got a guy."

When something happens in the middle of a long line, give the line a second picture: `"then": ["and my back goes pop", "fall", "shocked"]`. From those words on the person does the new move, so nobody lies on the floor before they fall. The voice take stays the same.

A scene may have `"light": "golden"`, `"gloomy"`, `"tense"` or `"party"`; leave it out for a normal day. A line may have `"cut": true`: it cuts in before the last one is finished. Use it once in a video, where somebody really would.

## What the big accounts do (measured December 27, 2026)
Nineteen videos by @comicalstories_ (ten videos in two weeks, 83,700 followers, best one 8.7 million views), @dannyissodrunk and @jayyallday. Transcribed here:
- Seventeen of the nineteen swear within the first two seconds. @comicalstories_ has 5 to 13 swear words a video. Swearing does not keep them off the feed.
- The first line is the premise, six to ten words: "My homeboy thinks he's ..., ...ing ...". The joke needs no setup.
- He is obsessed with one thing people are talking about right now (a dance, a song, a film, looksmaxxing), and he will not drop it.
- Nearly all of it happens at school. Everyone knows the room.
- Somebody else walks in and makes it worse: a new student, a teacher, a crush. The homeboy never admits anything.
- The next video remembers the last one ("You were Brazilian on Friday").
- 44 to 95 seconds, a new picture about every two to four seconds, one video a day or close to it.
- The caption is a thing people say to a friend, not a title, with #homeboy #comedy #friend #story.
Take the shape, never their premises, lines or characters.

## The line, step by step
| Step | What happens | Stop when |
|---|---|---|
| Write | Four stories at once, as JSON | `comedy.check`, `comedy.dull` and `comedy.slow` find nothing |
| Voices | Long takes, retaken when a word is wrong or croaks | under 95% of the words are understood |
| Storyboard | One small still for each cut, checked and then shown to the owner | the owner has not said yes, a picture does not show what is said, or two people look alike |
| Render | One video at a time, overnight | |
| Check | The first half second of every cut, loudness, words | arms smear, somebody is hidden, words are missing |
| Post | Cover, caption, five hashtags | |

Write and check a whole week before rendering any of it: a wrong line costs a minute in a script and an hour in a video.
