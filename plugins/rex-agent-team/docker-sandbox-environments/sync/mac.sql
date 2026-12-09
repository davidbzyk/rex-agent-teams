-- Runs in the Mac's database: saves what lane.sql printed. It only adds and updates, so nothing a lane
-- does can remove a row here. A lane's lines are data: they come in on pstdin, never as part of this script.
begin;
create temp table incoming (tbl text, key text, row jsonb) on commit drop;
\copy incoming from pstdin
insert into record (vm, tbl, key, row)
    select :'vm', tbl, key, row from incoming where tbl <> 'end'
    on conflict (vm, tbl, key) do update set row = excluded.row, copied = now()
    where record.row is distinct from excluded.row;
-- "end" is the last line: without it the copy was cut short, so it does not count as a full one. Its key is the next :have.
insert into lane (vm, name, seen)
    select :'vm', :'name', key::bigint from incoming where tbl = 'end'
    on conflict (vm) do update set copied = now(), seen = excluded.seen;
commit;
