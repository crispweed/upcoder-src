# UpCoder Blog Source

The source of the UpCoder blog (upcoder.com): the posts and other content, the page templates, and
a Python script that generates the static site from them. The generated site lives in a separate
repository, `crispweed/upcoder`, which Cloudflare Pages serves. Pushing that repository's `main`
publishes the site.

The usual cycle is:

1. Write or edit a post in `siteData/`.
2. Preview it locally.
3. Generate the site into a clone of the upcoder repository, check the diff, and commit and push it.

## Setting Up

This is done once per machine.

1. Clone this repository and the upcoder repository side by side, in the same parent directory, as
   `upcoder-src` and `upcoder`. The generator writes into `../upcoder`.
2. Check that Python 3.10 or later is installed: `python --version`.
3. From the root of `upcoder-src`, create a virtual environment in `.venv/`, which Git ignores,
   and install the pinned packages into it:

   ```
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   When `requirements.txt` changes, run the second command again.

Commands below are run from the root of `upcoder-src`, in PowerShell. On Linux, write
`.venv/bin/python` in place of `.venv\Scripts\python.exe`. On Debian, `sudo apt install chromium`
installs a browser for rendering preview images, if there isn't one that will do.

## Writing a Post

Each post is a directory in `siteData/posts/`, named `<id>.<title>`, such as
`21.Is There a Power Play Overhang__questionmark__`. The id is the number in the post's URL. The
title is the one shown on the site, with characters a directory name can't hold written as
`__questionmark__` (?), `__forwardslash__` (/) and `__colon__` (:). The directory holds:

- `post.md`: the body, in Markdown. A line `<!-- more -->` on its own marks where the front page
  cuts the post off; there must be exactly one. Top level headings are written with `#`. Code
  blocks are fenced with three backticks and a language name, such as `cpp`, for highlighting.
  `%%name.svg|description%%` puts in an image from `siteData/static/image/posts/`, with the
  description as its alternative text, for readers who can't see it. The description may wrap
  over several lines, but can't contain square brackets. Without one, as in older posts, the
  alternative text is "(inline image)". The file is served beside
  the post's page, as it is, and the page links to it.

  A note set apart from the main text in a box, such as one about the series a post belongs to,
  is written as an admonition: a line `!!! note "Title"`, followed by the note's paragraphs
  indented by four spaces. The note ends at the first line that isn't indented. Feed readers don't
  load the site's CSS, so in the feed a note is a block quote instead, starting "Side note: Title"
  in bold.

  A table is written with `|` between the cells, and a line such as `|---|---|` under its headings.

  A footnote, such as for a source, is a reference `[^name]` in the text, and a paragraph starting
  `[^name]:` at the end of the file, with any further lines indented by four spaces. The page
  numbers the footnotes and links them both ways. Put references only after the `<!-- more -->`
  line, since the front page shows what comes before it without the footnotes.

  A post to be signed starts with a header, which puts what the post is inside the signed bytes:

  ```
  signed-text v1
  Type: post
  From: <name> <https://upcoder.com>
  To: public
  Date: <date of signing, as YYYY-MM-DD>
  Subject: <the post's title>

  ```

  A blank line ends it. The page leaves the header out, but the served file includes it. The
  generator stops with an error if a field is missing or out of order, or if the subject isn't the
  post's title. The file must have no tabs or trailing spaces, which the generator doesn't check:
  for a line break in Markdown, end the line with a backslash.
- `post.md.sig`, optionally: a detached signature of `post.md`, served beside it and linked from
  the page. It is an SLH-DSA-SHAKE-128s signature in base64, which readers can check with OpenSSL or
  a short Python script. `tasks/script-verifiable-signatures.md` in the ai-planning repository
  describes the format, which is still a draft, and gives the commands. Sign the file as checked out
  (with LF line endings). Whenever it changes, update the header's date and sign it again, since the
  generator doesn't check the signature.
- `before_break.txt` and `after_break.txt`, in older posts, instead of `post.md`: the body split
  at the break, in two files. These posts have no source or signature served.
- `published_date.txt`: when the post was published, in local (Paris) time, in the form
  `2024-10-27_13.25.00`. **A post without this file is unpublished**: it appears in previews, but
  not on the site. Adding it is what publishes the post.
- `tagline.txt`, optionally: a subtitle, shown in brackets after the title.
- `preview_image.txt`, optionally: the name of an SVG, PNG or JPEG in `siteData/static/image/posts/`,
  shown where a link to the post is shared, such as on LinkedIn, and given in the feed for readers
  that show an image beside each post. Sites that show link previews don't accept SVG, and show
  images at about 1.91 to 1, so the generator renders an SVG to a PNG of that shape, trimming its
  blank borders. `name.svg` becomes `name-preview.png`, in the generated site only. This needs
  Microsoft Edge, Chromium or Google Chrome. The shared link's description is the post's first paragraph.
- `comments.xml`, optionally: archived comments from when the blog had them, shown as they are.

Other content:

- `siteData/series/<id>.<title>.txt`: a series of posts, listing the post ids one per line.
- `siteData/blog_roll.txt`: the blogs listed in the sidebar, as `name:address` lines, with the
  address leaving out `http://`.
- `siteData/static/`: CSS and images, copied into the site as they are.
- `siteData/templates/`: the page templates, in Jinja2.
- `imageSource/`: the sources of the post images. Export a changed image to
  `siteData/static/image/posts/` by hand.

## Previewing

Generate a preview, including unpublished posts, into `preview/`, which Git ignores, and serve it:

```
.venv\Scripts\python.exe python/ServePreview.py
```

and browse to `http://localhost:8006/`. Stop it with Ctrl+C.

While it runs, it regenerates the preview within a second or so of any change in `siteData/`, so
refreshing a page shows the change. It tells the browser not to cache anything, so a plain refresh
shows changed images too. A change to the generator's own code needs a restart. If generating
fails, it prints the error and goes on serving the last preview.

To see roughly how posts look in a feed reader, browse to
`http://localhost:8006/feed-preview.html`. It shows the unpublished posts, then the
posts in the published feed, without the site's CSS. It is made only for previews. Feed readers
each add their own styling, so the real thing varies.

To generate the preview without serving it:

```
.venv\Scripts\python.exe python/GenerateSite.py --preview
```

Unpublished posts are dated with the time of generation. An unpublished post directory without
`post.md` or `before_break.txt` is skipped, with a message.

## Publishing

1. Make sure the upcoder clone is up to date and has no changes of its own:

   ```
   git -C ../upcoder pull
   git -C ../upcoder status
   ```

2. Generate the site into it:

   ```
   .venv\Scripts\python.exe python/GenerateSite.py
   ```

3. Review what changed. Regenerating without content changes gives no diff, so everything in it
   should be explained by what you changed in `siteData/`:

   ```
   git -C ../upcoder status
   git -C ../upcoder diff
   ```

4. Commit and push. Pushing publishes the site:

   ```
   git -C ../upcoder add --all
   git -C ../upcoder commit -m "Publish <what changed>"
   git -C ../upcoder push
   ```

The generator writes the pages, `feed` and `static/`. It doesn't delete anything, and it leaves the
upcoder repository's own files alone: `_headers`, which serves `feed` as RSS; `_redirects`; and
`CNAME`. If a post is renamed or unpublished, delete its old directory in the upcoder clone by
hand.

Also commit this repository's changes to `siteData/`, so that the source matches what's published.

For where to announce a new post once it's published, see `ANNOUNCING.md`.

## Notes on the Generator

`python/GenerateSite.py` is the entry point, with the `blog` package beside it, which loads the
content, converts Markdown and writes the RSS feed.

- **URLs must stay stable.** Posts are at `/<id>/<slug>/` and series at `/series/<id>/<slug>/`,
  with slugs made from titles the way Django's `slugify` made them, since the site was first
  generated with Django. Changing how slugs are made would break existing links.
- **Line endings are LF**, as `.gitattributes` says. The generator reads its sources with line
  endings normalised and always writes LF, so its output doesn't depend on the machine.
- **Package versions are pinned**, since a new version of Markdown or Pygments can change the
  generated HTML. After upgrading one, regenerate and check the diff in the upcoder clone before
  publishing.
- **Preview images are rendered only when their source changes.** A browser may write different bytes for
  the same picture on another machine or after an update, so each rendered PNG records a hash of
  what it was made from, and one already in the output with the right hash is left alone. To render
  one again regardless, delete it from the output.
