# OmniAudit project page

The English page pairs the research film with conditional results. The player uses native controls, English sound captions and chapter URLs such as `?start=328#film39`. No network dependencies are needed after download. Nine chapter shortcuts are visible initially. All 34 chapters and the paired result table can be expanded separately.

## Local build

Use Python 3.10+ from the repository root. The destination must be new. By default only the six names in build.py and manifest.json are exported. The builder checks every file, its ancestors, size and SHA-256 before writing. Review changes to the files and their hashes together. There is no automatic signing step.

~~~sh
python3 -B website/test_build.py
python3 -B website/build.py preview/omni-audit
node website/serve.cjs preview 8139
~~~

Open `http://127.0.0.1:8139/omni-audit/`. The loopback server is for trusted exports only. In an isolated Python environment with playwright==1.66.1 and CHROME set to a compatible H.264/AAC Chromium executable, run the following in a second terminal.

~~~sh
python3 -B website/browser.py 8139 captures
~~~

The desktop native timeline drag uses Chromium control geometry. Inspect the screenshot and retest if that geometry changes. Phone widths emulate touch devices in the same engine.

## Approved PDF pair

Keep website/publications.json equal to an empty object until the author approves both public builds, their metadata and their distribution. Never use course copies. The integrator must compare the exact files against the independently supplied SHA-256 values. Place them in publications/paper.pdf and publications/supplementary.pdf at the repository root. In one reviewed change, set the lock to a JSON object with exactly the keys `paper.pdf` and `supplementary.pdf` and those lowercase digest strings. Never derive approval from unreviewed files. The PDF header check only detects obvious file type errors.

The empty lock ignores even present files. The paired lock requires both files, each below 24 MiB, without symlinks. It adds two root downloads beneath the byline during the build. The base manifest pins the HTML template. Record all eight output hashes from the build log, including the resulting HTML, and independently verify before approving the release commit. Rebuild in a new directory and restart the preview after changing inputs. Run the same tests and browser command above, then check both PDFs visually, including their metadata, page counts and links. Check application/pdf on GET and HEAD and compare downloaded bytes. The workflow watches and sparsely checks out both exact paths. To withdraw the links, restore the empty lock and review a fresh six-file export.

## Publishing contract

The site root is /omni-audit/. Keep the film, poster and captions at media/film39.mp4, media/film39.jpg and media/film39.vtt with their original bytes. The historical staging script and its 127-entry lock are for the previous site. The academic build has a separate lock and uses only these three files from video/site. Unsupported historic fragments show a notice. Older direct media paths require a separate retention decision. Never redirect them to a different film.

The Pages workflow builds pull requests with read-only access. Deployment requires main, a non-PR event, the exact reviewed commit in the repository variable PAGES_APPROVED_SHA, and the github-pages environment. Leave the variable unset until publication is authorized. Restrict that environment to main and retire any earlier producer before switching. On approval, dispatch the reviewed main commit. Check the root, all three MIME types and hashes, byte ranges, chapter navigation, captions and downloads after release. Keep the last reviewed static export for rollback through the same approved channel.

## Evidence and attribution

The aggregate source is docs/video_handoff at research commit 63b3fc50b7aa892a2bc6500cc5621f45ace58562. Use metrics.json with claims.json, limitations.md and assets_manifest.json. The table and summary use wav.cells, wav.audible and wav.silent. Study P follows report/main.tex and report/supplementary.tex §11 at the same commit. A is a sound identity across the two directions. The counts describe selections, not accuracy. No individual responses are distributed.

The project film and original illustrations are credited to OmniAudit. The adapted silent water shot is [Mixkit 51952](https://mixkit.co/free-stock-video/water-drop-falling-on-water-surface-in-slow-motion-51952/) under the [Mixkit Stock Video Free License](https://mixkit.co/license/). Sound effects and examples are synthetic. The film's source signals have no separate download license. No font files or third-party scripts are served. No general license to redistribute the film, project code or data is implied.
