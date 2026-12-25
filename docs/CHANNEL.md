# Setting up the channel

Everything here is free. Steps 1 and 2 work from a phone or computer; step 3 needs the Mac.

## 1. Create the channel

1. Sign in at youtube.com, open your picture, and choose **Create a channel**.
2. The channel: **UnknownKittyFiles**, [@UnknownKittyFiles](https://www.youtube.com/@UnknownKittyFiles).
3. In YouTube Studio, open **Customization**: upload `assets/channel/logo.png` as the picture and `assets/channel/banner.png` as the banner.
4. Paste this description:

> True stories nobody told you. Milo the cat walks into lost worlds, ancient mysteries, dinosaurs and deep space, and every story is checked against real sources, listed under each video.
>
> The scenes are 3D animated reconstructions. The narrator is a synthetic voice.

5. Answer YouTube's "made for kids" question yourself, truthfully, for the channel or each video. It is a legal question about who the videos are aimed at, and "made for kids" turns off comments and personalised ads.

## 2. Post a video

Approve it in the **Your OK**. It then appears in the **Planner** with a download button. Upload it in YouTube Studio, paste in the description from the video's page, and paste the link back into the planner.

## Plan what comes next

The **Planner** is a month calendar. Choose a day, or **Plan a video**, and give the idea a title, a category and the surprise that makes it worth watching. Drag a video to move it to another day. Autopilot and **Make the next video** make your dated ideas first, earliest date first. Approved videos without a date take the next free posting slot. Switch to **Board** to see every video by stage, and change your posting days and time at the bottom of the page.

**Ready to post** has the video, title and description to copy into YouTube Studio. The **Now** page shows what goes out next as a reel of posters, with empty posting days left visible, and a goal you set. Each video is shown by the 3D world it is staged in; **Worlds** has them all. Once three posted videos have their links added, Analytics compares your categories and opening styles.

You can write the script yourself in the idea: one line for each scene, 6 to 9 lines, 76 to 135 words. Your words are used exactly. Every script, yours or the studio's, can be edited while it waits for your OK. It cannot be approved until each line is linked to a verified fact.

## 3. Show your numbers (once, about 10 minutes)

The studio only gets **view** access. It cannot post, change or delete anything.

1. Go to console.cloud.google.com with the channel's Google account and make a project called "Unknown Kitty Files". No billing or card is needed; skip any offer of a trial.
2. Under **APIs & Services > Library**, enable **YouTube Data API v3** and **YouTube Analytics API**.
3. Open **Google Auth Platform**, choose **Get started**, type **External**, and fill in your email.
4. Under **Audience**, choose **Publish app**. In "Testing" mode Google ends the sign-in every 7 days.
5. Under **Clients**, create a client of type **Desktop app** and download its JSON file.
6. In the dashboard, open **Analytics**, choose that file and press **Connect YouTube**. (Or in Terminal: `uv run ufiles youtube connect ~/Downloads/client_secret_XXXX.json`)
7. Google warns that the app is unverified. That is your own app: choose **Advanced**, then continue, and allow both view permissions.

Numbers refresh every three hours while the studio is open. The sign-in is kept in `data/private/`, readable only by your user account and never uploaded. Delete the downloaded JSON afterwards. `uv run ufiles youtube disconnect` removes it.

## Homebase

The Homebase extension has a **Channel** panel. When the studio is open on the same computer it shows views, subscribers, the video being made, and what is waiting for your OK. When the studio is closed it shows the last numbers it saw, with their age.

## Autopilot

Turn it on in the dashboard's Now page. While the studio is open it finds stories, writes up to 5 scripts for you to read, and renders the ones you approve, until 10 videos are in the works. It never posts. If three videos in a row fail, it switches itself off.
