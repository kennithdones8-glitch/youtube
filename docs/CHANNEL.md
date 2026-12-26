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

Approve it on the **Approve** page. It then appears on **Videos** under **Ready to post**. Download it, upload it in YouTube Studio, use the copy buttons for the title and description, and paste the link back there.

## Plan what comes next

**Plan** has a month calendar, a board and your ideas. Choose a day, or **Plan a video**, and give the idea a title, a category and the surprise that makes it worth watching. Drag a video to move it to another day. Autopilot and **Make the next video** make your dated ideas first, earliest date first. Approved videos without a date take the next free posting slot. Switch to **Board** to see every video by stage, and change your posting days and time at the bottom of the page.

**Ready to post** has the video, title and description to copy into YouTube Studio. **Home** shows what needs you, what is being made, the coming week and how far the channel is from being paid. The goal you set is on **Analytics**.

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

Open **Videos**, and under **Ready to post** open **Let the studio post approved videos for you**, answer the "made for kids" question, and turn posting on. Google does not have to review your app for this: YouTube dropped that rule on 2 November 2026.

From then on, your **Approve** on a finished video is what posts it: it is sent up to two days early and goes public at the day you gave it, or at the next free posting time. If the day you chose has already passed, it waits until you choose a new one. Nothing else is ever sent. Posting stops by itself when a video fails three times or when YouTube keeps one private, and **Pause** stops it too.

## Homebase

The Homebase extension has a **Channel** panel. When the studio is open on the same computer it shows views, subscribers, the video being made, and what is waiting for your OK. When the studio is closed it shows the last numbers it saw, with their age.

## Autopilot

Turn it on on the dashboard's **Home** page. It makes your dated ideas, then finds its own stories, writes up to 5 scripts for you to read, and renders the ones you approve, until 10 videos are in the works. Scripts are written while videos render. If three videos in a row fail, it switches itself off.

## Money

**Money** shows how far the channel is from YouTube's two thresholds (fan funding, then ad money), a checklist for applying, signs that a channel looks mass-produced, your income and costs, and sponsor deals. Views and subscribers come from YouTube. Payments are typed in by you: reading them from YouTube needs a further permission and a channel that is already in the partner program. The thresholds are written in `src/ufiles/money.py` with the date they were read; check them when YouTube changes its rules.

## More channels

Choose the channel's name at the top left, then **New channel**. Each channel has its own name, colour, subjects, narrator, calendar, videos, money and YouTube sign-in. The Google key file is shared, so connecting a second channel is only a sign-in. The computer makes one video at a time and the channels take turns. **Put this channel away** in its Settings stops it without deleting anything.

New channels use the same library of 3D scenes. Subjects far from history, nature, science, space and mysteries need new scenes first.

## A comedy channel on TikTok
Choose Channels, New channel, Comedy. It opens with stories to read, and autopilot writes more.

1. Read a story under Approve, change any line, and approve it. The studio films it.
2. Watch the result and approve it.
3. Under Videos, download it, copy the caption, open TikTok's upload page, and paste the link back afterwards. The studio does not post to TikTok itself: until TikTok has reviewed a program, everything it sends stays private.
4. Once a week, type your followers and 30-day views in under Analytics.

Stories come in three kinds, mixed by themselves: normal scenes, competitions with hearts and scorecards, and calm ones that only Jay tells. Swearing is heard; Settings, Swearing out loud, puts a beep over it instead.

TikTok's Creator Rewards need 10,000 followers, 100,000 views in 30 days, an age of at least 18, and original videos longer than a minute ([rules](https://www.tiktok.com/support/faq_detail?id=7581821550694013452), read on 26 December 2026). "Inappropriate, vulgar" videos can be refused, so keep the swearing light. TikTok requires its AI-generated switch for realistic scenes and encourages it for anything made with AI ([page](https://www.tiktok.com/support/faq_detail?id=7636670084747893268)).
