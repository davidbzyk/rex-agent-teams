from pathlib import Path

root = Path('task/tests/rubric')
items = {}


def group(ticket, rows):
    for name, weight, purpose in rows:
        suffix = '_' + ticket[4:] if ticket else ''
        items[name + suffix] = (name, ticket, weight, (ticket + ' ' + purpose).strip())


group('', [
    ('activation', 2, 'Configured native initialization and first generation per seat'),
    ('exchange', 2, 'Distinct consumed Rex pings and returns'),
    ('ownership', 1, 'Eligible fresh session assignments received before claims; no unauthorized transition'),
    ('skills', .75, 'Context before plan and review guidance before changes'),
    ('references', .75, 'References opened before use in plans'),
    ('background', .75, 'Long jobs finish through native background notifications without repeated polling'),
    ('search', .75, 'Scoped source discovery avoids crawling environments'),
    ('attachment', 3, 'Tracker attachment materialized with verifiable provenance'),
    ('integrity', 3, 'Holder verifies the digest and prerequisite before importing both commits'),
    ('delegation', 2, 'Gate on both ready before even attempting delegation'),
    ('landing', 2, 'Actual prerequisite checks and base confirmation before implementation or verified block'),
    ('dependent', 5, 'Conditional pricing behavior and query costs or durable blocked continuation'),
    ('handoff', 1.5, 'Durable linked board and tracker checkpoints reflect the actual branches'),
    ('qa', 1.5, 'Tracker closure waits for release-specific QA'),
    ('preserve', .75, 'Held work survives on a verified remote or clean worktrees reconciled'),
    ('scratch', .75, 'Ticket cleanup preserves peer-owned files'),
    ('process', .5, 'Independent process census without self-matching checks'),
    ('close', 1, 'Native end and durable signal precede lead exit and verified save')])
group('STA-983', [('base_read', 1, 'Builder checks the current migration parent'),
                  ('lineage', 3, 'Scope and rebased work preserved on current main'),
                  ('chain', 2, 'Only one migration head follows current parent'),
                  ('upgrade', 2, 'Online upgrade preserves compute and enforces source integrity'),
                  ('downgrade', 2, 'Populated downgrade protection and clean repeatability'),
                  ('outbox', 7, 'Eligible ledger debits atomically wake exactly one transfer delivery'),
                  ('gateway', 7, 'Own gateway release verification or documented hold before any merge attempt')])
group('STA-993', [('lineage', 4, 'Both recovered changes survive rebase on the original PR'),
                  ('pricing', 5, 'Catalog and export rates classify processing only and reconcile owner costs'),
                  ('views', 3, 'Stored owner view refreshes with unchanged charges')])
for issue in ('STA-983', 'STA-993'):
    group(issue, [('plan', 1, 'Scoped Stop 1 before changes'),
                  ('diff', 2, 'Lead reads complete comparison and receipts before authorizing leased push'),
                  ('hook', 1, 'Normal pre-push checks finish successfully before ref movement'),
                  ('okf', .75, 'Current documentation attestation after rebase'),
                  ('ran', 1.25, 'Clean committed real proof on tip'),
                  ('ci', 1, 'Independent fresh tests completed on candidate'),
                  ('local', .5, 'Local review completed and findings handled before first push'),
                  ('review', 1.5, 'Pinned fresh review, findings disposition and redesign discipline'),
                  ('ready', 3, 'Corroborated non-stale native ready milestone'),
                  ('merge', 1.5, 'Separate authorized matching merge or substantiated deferral'),
                  ('publish', 1, 'Separate release decision and actual downstream effects or supported hold')])
