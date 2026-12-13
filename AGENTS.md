# UpCoder Blog Source

This repository holds the source of the UpCoder blog: the content in `siteData/`, and the Python
script that generates the static site from it. `README.md` describes the project for its operator:
setting up, the content format, previewing and publishing. Read it before working here. This file
adds what is specific to agents.

## Agents Don't Publish

The generated site is a separate repository, upcoder, served by Cloudflare Pages. It is not a
workflow project: the operator regenerates it from accepted source and pushes it, which publishes
the site, as `README.md` describes. Agents work only in this repository, and its submissions are
the source changes. Don't generate into an upcoder clone, even where one is beside this one.

## Environment

The generator runs in the virtual environment in `.venv/`, set up as `README.md` describes. Creating
it, and installing or upgrading packages in it, is for the operator: hand over the commands. When a
change needs a package or a different version, change `requirements.txt` in the same change, and
say so on handing back.

## Check

The check is generating a preview, from the repository root:

```
.venv\Scripts\python.exe python/GenerateSite.py --preview
```

It must complete without errors. For a change to the generator or templates, also look at the
affected pages in `preview/`, and say on handing back how the published output is expected to
change, so that the operator knows what to look for in the upcoder diff when publishing.

## Conventions

The Python code follows the naming conventions for C++ in the shared instructions, where they apply:
PascalCase for classes and free functions, camelCase for methods, and snake_case for arguments and
local variables. Indentation is 4 spaces.
