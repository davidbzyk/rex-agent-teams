-- A carried board arrives with fresh copy times. As in downs.sql, count only this VM's newest run.
with current_rows as (
    select tbl, copied, row->'body' as body,
           coalesce(row->'body'->>'by', row->>'by', case when tbl = 'messages' then row->'body'->>'from' end,
                    row->>'seat', row->>'tab', '')
               not in ('minder', 'checker', 'pr-queue', 'board') as active
    from record
    where vm = :'vm' and row->>'run_id' = (
        select r.key from record r where r.vm = :'vm' and r.tbl = 'runs'
        order by (r.row->>'started')::timestamptz desc limit 1)
), activity as (
    select count(*) filter (where active and tbl in ('events', 'comments')) > 0 as started,
           max(copied) filter (where active) as last_active,
           max(copied) filter (where tbl = 'messages' and body->>'from' = 'minder'
               and body->>'text' like 'Nothing new has reached the board for%') as last_poke
    from current_rows
)
select started, last_active, coalesce(last_poke >= last_active, false) as poked_after from activity;
