# MkDocs PackReady

Catch a missing font, stylesheet or image in the **rendered site** before copying
your documentation to a laptop, USB drive or offline training environment.
The plugin runs [PackReady](https://github.com/Foxy9795/packready) after MkDocs
writes the site. It reads the output locally, without rewriting pages or fetching URLs.

## Try it

Use Python 3.11 or later in a virtual environment. Install the
[release wheel](https://github.com/Foxy9795/mkdocs-packready/releases/tag/v0.1.0)
with its dependencies:

```sh
python -m pip install https://github.com/Foxy9795/mkdocs-packready/releases/download/v0.1.0/mkdocs_packready-0.1.0-py3-none-any.whl
```

Keep your existing plugins and add PackReady last in `mkdocs.yml`.
Include search explicitly if you use MkDocs' default search plugin.

```yaml
plugins:
  - search
  - packready:
      fail_on: missing
      max_findings: 20
```

Run `mkdocs build`. If `custom.css` contains `url('assets/texture.png')` but
that image is missing from the generated site, the build fails and identifies
`custom.css:1` and `assets/texture.png`. Copy the image into the corresponding
docs folder or correct the URL, then rebuild.

## Choose a policy

| fail_on | Build fails when |
| --- | --- |
| missing (default) | A local reference has a missing target. |
| blockers | PackReady identifies a blocker, including remote assets and paths outside the site. |
| never | Findings are informational. Scanner errors still fail the build. |

The plugin prints failures first. A positive `max_findings` limits log detail,
not the number checked. Use normal verbosity to see informational findings.
A scan that hits the scanner limit or reads no sources fails under every policy.

## Interpreting the results

A theme can load fonts or highlighting styles from a CDN. A generated 404 page
can use root-relative paths that need an HTTP server. Review these findings
before choosing the blockers policy. The default theme can also contain large
minified files that PackReady skips and flags for review.

A successful build does not prove that a site works offline. Dynamic requests,
heading anchors, browser behaviour and resources loaded by later build hooks need
separate testing. Use a clean build to avoid stale files hiding omissions.
Build logs can include relative paths and hostnames.

## Build the offline example

The [example](example/) uses a local theme, system fonts and a CSS compass image.
From a checkout in a fresh virtual environment:

```sh
python -m pip install -r example/requirements.txt .
python -m mkdocs build --strict -f example/mkdocs.yml
```

Open `example/site/index.html` directly. To see a failure, temporarily rename
`example/docs/compass.svg` and rebuild. The error points to the stylesheet.
Restore the filename and rebuild to clear the error. The example pins its
dependencies for repeatable builds. Library users keep the version ranges
declared in pyproject.toml.

## Development

Install from this checkout with `python -m pip install -e .`. Run
`python -m unittest discover -s tests -v`. The tests build temporary MkDocs
sites with search enabled and exercise both failing and repaired assets.

Maintained by the author of PackReady. MIT licensed.
