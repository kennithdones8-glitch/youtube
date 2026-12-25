# Privacy policy: Unknown Kitty Files

Unknown Kitty Files is a video studio that one channel owner runs on their own computer. It has no server, no user accounts, no advertising and no tracking.

**What it uses.** When the owner connects a YouTube channel, the studio uses YouTube API Services to read that channel's name, subscriber count, video list and viewing statistics, and to add videos that the owner has approved. It asks for these permissions only: `youtube.readonly`, `yt-analytics.readonly` and `youtube.upload`. It cannot edit or delete anything on the channel.

**Where it is kept.** The sign-in and the statistics are stored only on the owner's computer. The sign-in is in a file that only the owner's user account can read. Nothing is sent to the developer.

**Who it is shared with.** Nobody. The data is not sold, not shared, and not used for advertising or to train AI models. The studio talks to Google only to read the statistics and to upload approved videos.

**How long it is kept, and how to remove it.** Until the owner removes it. `uv run ufiles youtube disconnect` deletes the saved sign-in, and deleting the studio's `data` folder deletes everything else. Access can also be withdrawn at any time in the Google security settings: https://myaccount.google.com/connections

By connecting a channel, the owner agrees to the YouTube Terms of Service (https://www.youtube.com/t/terms). Google's own privacy policy is at https://policies.google.com/privacy

**Questions.** Open an issue at https://github.com/kennithdones8-glitch/youtube/issues

Last changed: 25 December 2026
