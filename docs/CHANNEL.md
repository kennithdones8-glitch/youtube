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

Approve it in the **Approval center**. It then appears in the **Posting calendar**. Download it, upload it in YouTube Studio, use the copy buttons for the title and description, and paste the link back into the calendar.

## 3. Connect YouTube (once, about 10 minutes, free)

This shows your numbers in the studio and prepares it to post for you.

1. Go to console.cloud.google.com with the channel's Google account and make a project called "Unknown Kitty Files". No billing or card is needed; skip any offer of a trial.
2. Under **APIs & Services > Library**, enable **YouTube Data API v3** and **YouTube Analytics API**.
3. Open **Google Auth Platform**, choose **Get started**, type **External**, and fill in your email.
   If it asks for the **Branding** page: home page `https://github.com/kennithdones8-glitch/youtube`, privacy policy `https://github.com/kennithdones8-glitch/youtube/blob/main/PRIVACY.md`, authorised domain `github.com`. Leave the logo and terms of service empty.
4. Under **Audience**, choose **Publish app**. In "Testing" mode Google ends the sign-in every 7 days.
5. Under **Clients**, create a client of type **Desktop app** and download its JSON file. Leave it in Downloads.
6. In the studio, open **Analytics** and press **Connect YouTube**. The studio takes the key file from Downloads. If Google would not give you the file, open **No file from Google?** there and paste the client ID and client secret.
7. Google warns that the app is unverified. That is your own app: choose **Advanced**, then continue, and allow all three permissions.

The studio can then see your numbers and add videos. It cannot edit or delete anything on the channel. The sign-in is kept in `data/private/`, readable only by your user account and never uploaded. Delete the downloaded JSON afterwards. `uv run ufiles youtube disconnect` removes the sign-in.

## 4. Let the studio post for you

YouTube locks every video as private, for good, when it was sent by an app that Google has not reviewed. So:

1. Ask for the review: the **YouTube API Services Audit and Quota Extension Form**, linked from developers.google.com/youtube/v3/guides/quota_and_compliance_audits. It is free. Until it is granted, post by hand as in step 2.
2. When Google says yes, open the **Posting calendar**, answer the "made for kids" question, tick that the review is done, and turn posting on.

From then on, your **Approve** on a finished video is what posts it: it is sent up to two days early and goes public at its time in the calendar. Nothing else is ever sent. Posting stops by itself when a video fails three times or when YouTube keeps one private, and **Pause everything** stops it too.

## Homebase

The Homebase extension has a **Channel** panel. When the studio is open on the same computer it shows views, subscribers, the video being made, and what is waiting for your OK. When the studio is closed it shows the last numbers it saw, with their age.

## Autopilot

Turn it on in the dashboard's Overview. While the studio is open it finds stories, writes up to 5 scripts for you to read, and renders the ones you approve, until 10 videos are in the works. Scripts are written while videos render. If three videos in a row fail, it switches itself off.
