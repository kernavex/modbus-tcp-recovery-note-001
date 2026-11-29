# Verification erratum · 2026-11-29 · v1.0.1

This is a post-review correction to the offline witness checker, not a new experiment. Parent release: `1241626ee343861adefbb532e1956414e5477b8b`.

## Defects and corrections

- Source attribution was a last-write mapping from sequence to address. The checker now requires exactly one matching origin record, ordered after the corresponding truth record (timestamp) and before the server's emit marker (timestamp and ledger index). A late, duplicate or contradictory origin cannot support a publication.
- A client socket incarnation could match transactions from more than one server incarnation. The checker now maintains a one-to-one binding between witnessed client socket incarnations and server connection IDs across successful publication paths. A new client incarnation cannot reuse a previously bound server ID. Legitimate reconnects with reused transaction IDs remain valid.
- The original mutation tests remain, with four additional origin mutations, two connection-binding regressions and a positive control permitting server accept after client connect and server close after emit but before client receipt. The same-TID reconnect control now uses distinct source sequence numbers, matching the fixture's global counter.

## Reanalysis

`python3 -m unittest discover -s verification -p 'test*.py' -v` — 8 test methods pass. `bash research-program/replay.sh` — exit 0. All 431 recorded new cohorts, 432,975 publication events, zero unmatched publications and zero reported defects under the applicable witness contract. Archived cohorts retain their original weaker contract and ambiguous links; pilot source-channel attribution remains explicitly disabled where the original instrument did not record origin. 447 joint windows, maximum absolute coverage difference 6.08235684040892e-13. All replay-generated tracked tables and text are unchanged; two gzip streams match after decompression and ten PDF documents match in extracted page text and rendered pixels (PyMuPDF, default rasterization). Original PDF and gzip bytes retained for stable hashes.

Environment of this replay: Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, matplotlib 3.10.8, Pillow 12.3.0, ReportLab 4.4.9, PyMuPDF 1.26.7. This is not the exact pinned acquisition environment. See `replay-v1.0.1.log`.

## Scope

The one-to-one binding applies to paths witnessed by publications, not all failed or unobserved exchanges; it does not authenticate sockets or log sources. Sequence uniqueness is an assumption of this fixture. The verifier does not establish absence of missing events before logging, independent clocks, or correctness of arbitrary firmware. No new acquisition, second-host experiment, statistical power extension, physical device or field validation was performed. No scientific or commercial claim is upgraded by this patch. The parent release and original evidence remain in Git history.

## Русское резюме

Исправлены временная привязка источника и взаимно однозначная привязка экземпляров соединений для подтверждённых публикаций. Повторный анализ сохранённых журналов и восемь тестов пройдены. Результаты пяти заметок не изменились. Это исправление анализатора, а не новые испытания; ограничения пилота и архивных журналов сохранены. Внешняя и аппаратная валидность не установлены.
