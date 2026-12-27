# How a Bro What Happened video is made

The race video (`stories/comedy/saving_it.json`) is the measure for all of them.

## The story, 205 to 300 words
1. Jay, 17, rants about what his homeboy just did. Present tense, long run-on sentences: "so", "and", "and I'm like".
2. A small, real stake: a sandwich, forty dollars, a ride.
3. Moose has one line. It comes early, in the middle when it is worse, and last, when it means something new.
4. It gets worse three times, and Jay pays for it.
5. Jay swears in about every other line. The captions have stars.
6. Every line needs a picture: who does what, with which thing in hand.

Lines of three words or fewer come out croaky. Give them five: "Relax, bro. I got a guy."

When something happens in the middle of a long line, give the line a second picture: `"then": ["and my back goes pop", "fall", "shocked"]`. From those words on the person does the new move, so nobody lies on the floor before they fall. The voice take stays the same.

## The line, step by step
| Step | What happens | Stop when |
|---|---|---|
| Write | Four stories at once, as JSON | `comedy.check` and `comedy.dull` find nothing |
| Voices | Long takes, retaken when a word is wrong or croaks | under 95% of the words are understood |
| Storyboard | One small still for each cut | a picture does not show what is said, or two people look alike |
| Render | One video at a time, overnight | |
| Check | The first half second of every cut, loudness, words | arms smear, somebody is hidden, words are missing |
| Post | Cover, caption, five hashtags | |

Write and check a whole week before rendering any of it: a wrong line costs a minute in a script and an hour in a video.
