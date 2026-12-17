# A PDF

Part of `/ingest`: what to do with this kind of input before step 2.

`brain extract <file>` saves its text to `senses/`, keeps the PDF (in `senses/assets/`, or where it already was in `senses/`), and prints the path, the pages and the words. Read that file only; check that it reads as the document does (columns in order, tables whole) and say so when it does not. The text has no title: `brain new episode --from <text> --title "<title>"`. It exits 1 with the reason when `pdftotext` is not installed, the PDF is a scan, or the text came out damaged: then read the PDF yourself and write what it says to `senses/<YYYY-MM-DD>-<slug>.md` with `transcribed_from: assets/<file>`, by the rules for an image (`image.md`, beside this file). Figures that carry the argument go to `senses/assets/`.
