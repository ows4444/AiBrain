# Video, podcast, voice: a transcript

Part of `/ingest`: what to do with this kind of input before step 2.

Clean the transcript first (as below), save it to `senses/`, split by topic if it covers several.

**Cleaning a transcript.** Keep the transcript as it came in
`senses/assets/`, and set `transcribed_from: assets/<file>` on the cleaned
one: the owner can hold the cleaning against it, and `brain forget` removes
the two together. Punctuate, paragraph at topic shifts, label speakers, fix
mistranscribed terms (flag what you cannot resolve), and open a paragraph
with its time, `[mm:ss]` or `[h:mm:ss]`, at least every few minutes: that
is how a quotation's position is checked. Add title, speaker, url, date.
Never cut or summarise; keep hedges and self-corrections. End the cleaned
file with `## Fixed in cleaning`, one line a fix, `heard -> meant`, and a
term you could not resolve as `heard -> ?`: the owner reads the fixes there
instead of hunting for them. Too garbled to clean reliably: say so and ask
for a better copy.
