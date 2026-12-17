# An archive (20 or more items)

Part of `/ingest`: what to do with this kind of input before step 2.

Triage into encode / keep in senses / delete. Oldest first, ten per batch, each batch handed to the `encoder` agent so the main context stays small; log and stop for a go-ahead between batches. Read every page of batch one. Over about 200 items, propose a filter first.
