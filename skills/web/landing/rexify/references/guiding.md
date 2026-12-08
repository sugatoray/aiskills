# Guiding the user

The person asking for a page often doesn't know what the skill can do, what each choice
costs, or what words like "poster" mean. Guide them the whole way. Stop at three
checkpoints, show them pictures, and use the words in "Plain words" below. Never make a
choice only they can make, and never answer for them without saying so.

## Before anything: check the tools

`python3 scripts/doctor.py` (add `--ref URL` for each reference page they named) says what
is installed, what each tool is for, what is skipped without it and how to get it. Tell the
user the result in a sentence or two before you read the repo. Mention only what is
missing and what it costs them (for example, "no ffmpeg, so the pictures won't move").
A reference page this machine cannot reach is found now, and so is the setting that
allows it, instead of half way through.

## Checkpoint 1: the pitch

Send it in one message, then wait:

- the name, a headline, a one-sentence lead and the three strongest features, each from
  a file in the repo;
- the questions from `interview.py ask`, each with its suggestion and the reason for it
  ("a phone picture? I suggest no: nothing in the repo runs on a phone");
- what you will make if they say "go": the sections, dark or light, which pictures move.

Record their answers with `interview.py answer` or `interview.py accept`. If they answer
only some questions, the build names the rest; ask again rather than guess.

## Checkpoint 2: the pictures

Before you build the page, show the rendered images. Put them on one contact sheet so
they can see all of them at a glance:

`python3 scripts/versions.py sheet landing/img/*.png --out landing/review/sheet.png`

Say which pictures are mockups that you filled in and which are real screenshots, and
point out anything you made up the layout for. Changes are cheap here and costly after
the build.

## Checkpoint 3: the first build

After the first build and review, send:

- `landing/review/screen-1440x900.png`, which is what a laptop shows before any scrolling
  (the first screen);
- for a page with a switch, the same screen in both modes
  (`review-1440.png` and `review-1440-switched.png`);
- the review's problems in plain words, each with what you will do about it.

Then keep the round: `python3 scripts/versions.py snapshot landing --note "first build"`.
Snapshot every round they see. When they ask for a change, make it, snapshot again, and
show the two side by side: `python3 scripts/versions.py compare landing v1 v2`. Never
overwrite a round they have seen.

## Hand over

At the end, say where the page is and that `landing/build.sh` makes it again. Name every
picture that is a mockup, and anything you could not check (no browser, no ffmpeg, a
page you could not reach).

## Reference pages

When they name a page they like, look at it for its feel only:
`node scripts/reference.js URL --out-dir landing/reference`. That saves pictures of its
first screen and the whole page, plus `NOTES.md`, which you fill in with what to borrow
(pacing, contrast, scale, how pictures lead). Never borrow its words, logos, pictures or
layout. Show them the notes at Checkpoint 1.

## Plain words

Say these the plain way to the user. The term is for you and the files.

| Term | Say |
| --- | --- |
| `first screen` | what someone sees before they scroll, on a real laptop |
| `poster` | the still picture shown before a video plays, and when it can't |
| `data-shot` | a product picture the review checks for readable text |
| `--mobile=false` | no phone picture on the page |
| `panels` | a page made of rounded blocks, with a three-part opening |
| `stack` | a page of full-width sections, one under the other |
| `cutout` | a picture of one part on a see-through background, so it can float |
| `seam` | the moment a looping video jumps from its end back to its start |
| `both modes` | the page in dark and in light, when it has a switch |
| `round` | one version of the page that they have seen; kept in `landing/versions/` |
| `lint` | the build's list of copy problems: long headlines, wordy blocks, claims without a source |
