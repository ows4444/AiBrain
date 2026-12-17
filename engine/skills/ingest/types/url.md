# A web page (URL)

Part of `/ingest`: what to do with this kind of input before step 2.

`brain fetch <url>` saves the page's readable text to `senses/` with url, title, author and date, and prints the path and sizes. Read that file only; never fetch the page into the conversation. It exits 1 on a paywall, a fragment or a page built by JavaScript: report that, do not encode it. If the saved text is plainly missing part of the page, say so and ask the owner for a copy.
