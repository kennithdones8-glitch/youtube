# Audit and roadmap

## Compatibility with an Intel Mac

Checked against the published packages; **not yet run on the Mac itself**.

| Need | Finding |
|---|---|
| Blender | 5.0 and later have no Intel Mac version. 4.5 LTS does, supported until July 2027. Pinned to 4.5. |
| Speech runtime | onnxruntime 1.23.2 is the last Intel Mac build. Pinned below 1.24. |
| Acted voices (Chatterbox) | Need PyTorch 2.6; the last Intel Mac build is 2.2. They are recorded elsewhere and brought in. The light voices need no PyTorch and can be recorded there. |
| Other packages | All have Intel Mac builds |
| Graphics card | Blender's Cycles renderer uses the processor on Intel Macs; EEVEE can use the graphics card. `ufiles bench` times both. |

## Choices

| Choice | Reason |
|---|---|
| Kokoro voice, not Piper | Apache licence. Piper's "ryan" voice is non-commercial only. |
| Synthesised music and effects | No licences to track |
| Sets and host built from code | No third-party models, same look every time |
| Its own small job engine | Built for long renders: resumes from the last finished frame |

## Risks

- **Monetization.** YouTube limits earnings on templated, mass-produced AI videos. Varied stories, real research and your own review matter more than volume.
- **Name.** A podcast called "The Unknown Files" already exists. Check the YouTube handle and trademark register before committing.
- **Uploads.** Videos sent through a new, unaudited YouTube API project stay private until Google audits it. Uploading by hand has no such limit.
- **Small writing model.** It is free and private, but less subtle than large hosted models.
- **Scene range.** The current sets suit archaeology, the ancient world, the sea and space. Animals and modern science need new sets.

## Roadmap

- [x] Research, script and storyboard
- [x] 3D sets (10, including a dinosaur valley) and Milo, the cartoon host
- [x] Voice, sound, captions and export
- [x] Quality check, dashboard and approval
- [ ] First complete video, then speed and quality tuning on the Mac
- [ ] More worlds: jungle, volcano, deep ocean, Egypt, Mars, laboratory
- [ ] More characters: sidekick, animals and dinosaurs, divers, sailors, historical figures
- [ ] Channel branding: logo, profile picture, banner, thumbnail style, all featuring Milo
- [ ] YouTube connection and real analytics, then hook experiments
- [ ] Long form

## Creative direction (chosen by the owner)

- Host: **Milo the black cat**, from the owner's own drawing. He acts the story out inside full 3D worlds. He never talks; he meows once in a while.
- Voice: a narrator tells the story.
- Feel: adventure movie, with big shots, dramatic music and a sense of discovery.
- Subjects: animals and dinosaurs, ancient mysteries, space, weird true history.
