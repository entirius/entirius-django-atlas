# Changelog

All notable changes to entirius-django-atlas are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 2.1.1 — 2026-11-29

- Changed: a retention of 0 days keeps everything. `prune_older_than` of the observation, integration event, change log and
  import log services used to delete every row (events: every non-critical row) for 0 and raise `ValueError` for a
  negative value; now 0 or a negative value deletes nothing and returns 0, so a retention setting of 0 (or
  `prune_source_change_logs --days 0`) turns pruning off instead of wiping the table. The two prune commands then
  print that pruning is off, and a negative `--days` on the command line is still an error. Emptying a table on
  purpose now needs another route (a direct delete in the shell or SQL).
- URL guard refuses every non-public address: an address counts as internal unless the `ipaddress` stdlib marks it
  globally reachable (shared address space `100.64.0.0/10` included), an IPv4-mapped IPv6 address is judged by its
  IPv4 address, and an address that does not parse is refused. `ATLAS_BLOCK_PRIVATE_HOSTS` works as before.

## [2.1.0] — 2026-10-12

- Access: the module declares its own access areas on its AppConfig and its admin views (copied from the
  entirius-django-access defaults; behaviour unchanged).

## [2.0.0] — 2026-08-09

Initial public release.

- Source registry discriminated by `kind` (`procurement` / `monitoring` / `enrichment`) — one
  engine, one data model shared across all three kinds. Successor to `django-suppliers`
  (frozen, deprecated).
- Feed-driven import pipeline (full + delta sync), review/approval workflow, EAN auto-match,
  primary-source selection, per-field audit log, append-only observation log.
- Kind-aware push gates: only `procurement` sources may write to PIM (enforced at
  `push_service.preflight_check`, `pim_writer`, and `pricemanager_writer` independently).
- Pluggable connector framework (`atlas_connectors` entry-point group) with `xml_feed` and
  `scraper` connectors; cron-scheduled feed dispatch.
- Admin API v2 (`/api/atlas/v2/admin/`) with supplier/competitor facades, OpenAPI via
  drf-spectacular.
- Soft integrations: `django_qms` (stock writes) and `django_pricemanager`
  (`cost_updated_signal`) — both optional at runtime.
