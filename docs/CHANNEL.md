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

## 2. Post a video yourself

Approve it on the **Your OK** page. It then appears in the **Planner** under **Ready to post**. Download it, upload it in YouTube Studio, use the copy buttons for the title and description, and paste the link back there.

## Plan what comes next

The **Planner** is a month calendar. Choose a day, or **Plan a video**, and give the idea a title, a category and the surprise that makes it worth watching. Drag a video to move it to another day. Autopilot and **Make the next video** make your dated ideas first, earliest date first. Approved videos without a date take the next free posting slot. Switch to **Board** to see every video by stage, and change your posting days and time at the bottom of the page.

**Ready to post** has the video, title and description to copy into YouTube Studio. The **Now** page shows what goes out next as a reel of posters, with empty posting days left visible, and a goal you set. Each video is shown by the 3D world it is staged in; **Worlds** has them all. Once three posted videos have their links added, Analytics compares your categories and opening styles.

You can write the script yourself in the idea: one line for each scene, 6 to 9 lines, 76 to 135 words. Your words are used exactly. Every script, yours or the studio's, can be edited while it waits for your OK. It cannot be approved until each line is linked to a verified fact.

## 3. Connect YouTube (once, about 10 minutes, free)

This shows your numbers in the studio and prepares it to post for you.

1. Go to console.cloud.google.com with the channel's Google account and make a project called "Unknown Kitty Files". No billing or card is needed; skip any offer of a trial.
2. Under **APIs & Services > Library**, enable **YouTube Data API v3** and **YouTube Analytics API**.
3. Open **Google Auth Platform**, choose **Get started**, type **External**, and fill in your email.
   If it asks for the **Branding** page: home page `https://github.com/kennithdones8-glitch/youtube`, privacy policy `https://github.com/kennithdones8-glitch/youtube/blob/main/PRIVACY.md`, authorised domain `github.com`. Leave the logo and terms of service empty.
4. Under **Audience**, choose **Publish app**. In "Testing" mode Google ends the sign-in every 7 days.
5. Under **Clients**, create a client of type **Desktop app** and download its JSON file. Leave it in Downloads.
6. In the studio, open **Analytics** and press **Connect YouTube**. The studio takes the key file from Downloads. If Google would not give you the file, open **File not in Downloads?** there and paste the client ID and client secret.
7. Google warns that the app is unverified. That is your own app: choose **Advanced**, then continue, and allow all three permissions.

The studio can then see your numbers and add videos. It cannot edit or delete anything on the channel. The sign-in is kept in `data/private/`, readable only by your user account and never uploaded. Delete the downloaded JSON afterwards. `uv run ufiles youtube disconnect` removes the sign-in.

## 4. Let the studio post for you

Open the **Planner**, and under **Ready to post** open **Let the studio post approved videos for you**, answer the "made for kids" question, and turn posting on. Google does not have to review your app for this: YouTube dropped that rule on 2 November 2026.

From then on, your **Approve** on a finished video is what posts it: it is sent up to two days early and goes public at the day you gave it, or at the next free posting time. If the day you chose has already passed, it waits until you choose a new one. Nothing else is ever sent. Posting stops by itself when a video fails three times or when YouTube keeps one private, and **Pause** stops it too.

## Homebase

The Homebase extension has a **Channel** panel. When the studio is open on the same computer it shows views, subscribers, the video being made, and what is waiting for your OK. When the studio is closed it shows the last numbers it saw, with their age.

## Autopilot

Turn it on in the dashboard's **Now** page. While the studio is open it makes your dated ideas, then finds its own stories, writes up to 5 scripts for you to read, and renders the ones you approve, until 10 videos are in the works. Scripts are written while videos render. If three videos in a row fail, it switches itself off.
