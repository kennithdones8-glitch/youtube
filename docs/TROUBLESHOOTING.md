# Fixing problems

The studio repairs most things itself. Anything it cannot fix is written in yellow at the top of the **Now** page.

| What you see | What it means |
|---|---|
| "The studio is restarting" | It comes back by itself, usually within a minute. If it does not, open the app again. |
| "The writing program is starting" or "Downloading the writing model" | Nothing to do. Videos that already have a script keep rendering. |
| "The internet is not answering" | Nothing to do. Waiting videos carry on when it is back. |
| "The disk is almost full" | Make room. The studio has already removed the loose frames of finished videos. |
| A video under **Needs your help** | It was tried three times. Choose Retry, or pick another topic: some subjects have too little open research. |
| A name is said wrong | Add it to `assets/pronunciation.json`, open the video, choose **Something to fix?** and make it again from the voice |
| Rendering is slow | Run `uv run ufiles bench --pick` once; it chooses the faster renderer |

What the background program did is in `data/studio.log`. To stop everything for a while, choose **Pause**. To stop it starting with
the Mac, switch it off under System Settings, General, Login Items.

Everything the studio makes is in `data/`. Copy that folder to back it up.
