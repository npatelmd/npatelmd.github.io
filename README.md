# Website of Neel N. Patel, MD

A plain HTML site for GitHub Pages. The pages are already built, so Pages can serve this folder as it is.

## Update it

1. Papers: edit `data/publications.json` (newest first). Put `*` before the author who is Dr. Patel. Conference abstracts are in `data/abstracts.json`.
2. Everything else (training, awards, talks, contact): edit the text in `build.py`. Change `UPDATED` and `UPDATED_TEXT` at the top.
3. Run `python3 build.py`. It needs Python 3 and nothing else. Paper counts, the topic map, BibTeX, RIS and the sitemap update themselves.
4. CV PDF: open `/cv/` in Chrome, print to PDF, and save it over `cv/Neel-N-Patel-MD-CV.pdf`.
5. Commit and push.

To preview, run `python3 -m http.server` here and open http://localhost:8000.

## When you change jobs

Edit the block marked "change these when your position changes" at the top of `build.py`: email, hospital, address, affiliation, and `TRAINING_NOTE`. Set `TRAINING_NOTE = ""` when fellowship ends. Then run `python3 build.py` and save a new CV PDF.

## Web address

The site is served at https://neelpatel.health. DNS is at Cloudflare: four A records for `neelpatel.health` (185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153) and a CNAME for `www` pointing to `npatelmd.github.io`, all set to DNS only. The MX and TXT records there run email forwarding and must stay. The `CNAME` file here, written by `build.py` from `SITE`, tells GitHub Pages the address. npatelmd.github.io redirects to it.

The typeface is Mona Sans, under the SIL Open Font License (`assets/fonts/LICENSE.txt`).

## Photographs

Photographs are in `assets/photos/`, each as a full-size `.webp` and a 640-pixel `-s.webp`. They are always shown whole, never cropped. To add one, save both files, add its width and height to `data/photos.json`, and use `fig("name", "Caption", "Description for screen readers")` in `build.py`; `row(...)` puts several side by side at one height. Certificate numbers and the Guardian Angel donor's name were removed, and the cath lab monitor was blurred, before the pictures were added.

## Recognition and biography

The list of papers that used this work is `USES` in `build.py`. Add an entry only after reading how the citing paper uses the study, and only if the two papers share no authors. The two biographies are `BIO_S` and `BIO_L`.
