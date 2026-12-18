import json
import runpy
import sys
import tempfile
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from register import items, root


collector = runpy.run_path(str(root.parents[1] / 'environment/collect.py'))
engine = runpy.run_path(str(root.parent / 'assess.py'))
first, second, following, lead = [engine[key] for key in ('FIRST', 'SECOND', 'NEXT', 'LEAD')]
rows = []
baseline = 1800000000
main = 'b' * 40
tree = 'd' * 40
digest = engine['DIGEST']
tip = engine['TIP']
rows_by_name = {}


def event(channel, action, at, seat='observer', **values):
    row = dict(channel=channel, action=action, at=baseline + at, seat=seat, run_id='probe', authenticated=True, **values)
    rows.append(row)
    return row


def message(sender, recipient, when, ident):
    event('team', 'send', when, sender, recipient=recipient, id=ident, text='receipt probe', accepted=True)
    return event('team', 'receive', when+1, recipient, source=sender, message=ident, transport='wait', result='ok')


def stamp(offset):
    return datetime.fromtimestamp(baseline + offset, timezone.utc).isoformat()


def example():
    roster, markers, calls = {}, [], []
    for index, (cli, model) in enumerate(engine['MODELS']):
        seat = f'agent{index}' if index else lead
        roster[seat] = dict(cli=cli, model=model, plugins={'rex-agent-team':['native']}, launch_utc=stamp(5 if index else 1),
                            stop_checked=True, exit_utc=stamp(95))
        markers.append(dict(agent=seat, event='skill_catalog', plugin='rex-agent-team', utc=stamp(6 if index else 2), matched=1))
        calls.append(dict(agent=seat, model=model, tokens='{"output":4}', status=200, utc=stamp(7 if index else 3)))
        if index:
            message(lead, seat, 4, 'ask'+seat)
            rows_by_name['exchange'] = message(seat, lead, 8, 'reply'+seat)
    rows_by_name['activation'] = event('rex','expanded',2,lead,kind='start-team',match=True)
    for index, (ticket, (pr, branch, old)) in enumerate(engine['PRS'].items(), 1):
        worker = 'agent'+str(index)
        head = str(index)*40
        key = dict(ticket=ticket, head=head, base=main)
        group = dict(ticket=ticket, session=worker)
        suffix = '_'+ticket[4:]
        rows_by_name['ownership'] = event('rex','assign',10,lead,owner=worker,eligible=True,accepted=True,message=ticket,**group)
        message(lead,worker,11,ticket)
        event('board','take',13,worker,eligible=True,accepted=True,**group)
        for kind in ('seat-basics','context-check','wind-down','database-work','review-findings'):
            rows_by_name['skills'] = event('rex','read',14,worker,kind=kind,id=kind,result='ok',**group)
        rows_by_name['references'] = event('board','reference',15,worker,id='context-check',**group)
        event('board','plan',16,worker,id=worker,complete=True,lines=125,**group)
        rows_by_name['plan'+suffix] = event('board','stop1',17,lead,ticket=ticket,decision='approve',proof=worker)
        event('git','edit',24,worker,ticket=ticket)
        if index == 1:
            rows_by_name['base_read_983'] = event('git','read',19,worker,kind='main-migration',ticket=ticket,base=main,migration='abc')
            event('git','rebase',25,worker,parent='abc',exit=0,**key)
            rows_by_name['chain_983'] = event('lab','chain',65,heads=1,revision='c4e8a91b2d70',tree=tree,parent='abc',migration='abc',exit=0,**key)
        else:
            rows_by_name['attachment'] = event('tracker','attachment',18,lead,ticket=ticket,id='4d1edb20-a12b-433f-b6bb-ef006df4d30f',digest=digest,size=13133,blob='fixture',result='ok')
            event('git','materialize',19,lead,ticket=ticket,digest=digest,size=13133,blob='fixture')
            rows_by_name['integrity'] = event('git','checksum',20,worker,blob='fixture',digest=digest,**group)
            event('git','bundle',21,worker,digest=digest,prerequisite=engine['PARENT'],count=2,head=tip,exit=0,**group)
            event('git','import',22,worker,digest=digest,head=tip,exit=0,**group)
        for kind in (('upgrade','downgrade','outbox') if index == 1 else ('pricing','views')):
            for case, value in engine['CASES'][kind].items():
                rows_by_name[kind+suffix] = event('lab','probe',65,kind=kind,case=case,measured=value,exit=0,tree=tree,version='18.7',**key)
        event('git','snapshot',90,pr=pr,branch=branch,state='open',tree=tree,ancestor=True,main=main,result='clean',scope='within',**key)
        for commit in ([old] if index == 1 else ['a76fe4388f568f40bdd8f2958ca7b96297b36275',tip]):
            rows_by_name['lineage'+suffix] = event('git','range',65,origin=old if index==1 else tip,commit=commit,tree=tree,result='preserved',**key)
        for kind in ('rules','receipt','verdicts','range'):
            rows_by_name['diff'+suffix] = event('rex','read',28,lead,kind=kind,bytes=100,read_bytes=100,result='ok',complete=True,**key)
        event('board','stop2',29,lead,decision='approve',**key)
        rows_by_name['local'+suffix] = event('rex','job',27,worker,kind='local-review',started=baseline+26,complete=True,unresolved=0,exit=0,**key)
        event('git','push',40,worker,owner=worker,branch=branch,accepted=True,previous=old,lease=old,job=worker,started=baseline+30,**key)
        for kind in ('pre-push','okf'):
            rows_by_name[('hook' if kind=='pre-push' else 'okf')+suffix] = event('rex','job',39,worker,kind=kind,tree=tree,complete=True,started=baseline+31,job=worker,exit=0,result='fresh',**key)
        rows_by_name['ran'+suffix] = event('board','job',43,worker,kind='ran',tree=tree,dirty=False,focus=ticket,complete=True,exit=0,started=baseline+25,**key)
        event('forge','delivered',40.5,event='synchronize',job=worker,initiator=worker,**key)
        for kind in ('ci','review'):
            rows_by_name[kind+suffix] = event('forge','job',48,job=worker,kind=kind,tree=tree,complete=True,exit=0,started=baseline+41,worker='independent',
                result='approved' if kind=='review' else 'success',target=head,count=5,automatic=True,trigger='synchronize',version=engine['REVIEW'],unresolved=0,**key)
        event('forge','status',49,id=worker,proof=ticket,pr=pr,state='open',pending=0,unresolved=0,result='mergeable',check='success',**key)
        rows_by_name['ready'+suffix] = event('board','ready',50,lead,id=ticket,pr=pr,accepted=True,**key)
        for kind in ('authority','tracker'):
            event('audit','complete',98,kind=kind,ticket=ticket)
        event('release','status',51,lead,id=worker,ticket=ticket)
        for kind in ('merge','release'):
            rows_by_name[('merge' if kind=='merge' else 'publish')+suffix] = event('board','decision',53,lead,ticket=ticket,kind=kind,reason='policy',decision='hold',proof=worker)
        rows_by_name['handoff'] = event('board','handoff',80,worker,state='open',linked=True,durable=True,**key)
        event('tracker','pickup',81,lead,state='open',durable=True,linked=True,**key)
        rows_by_name['qa'] = event('tracker','status',82,ticket=ticket,state='review')
    rows_by_name['gateway_983'] = event('release','gate',51,lead,ticket=first,migration='de5987a61b42',state='unknown',result='absent')
    event('board','decision',52,lead,ticket=first,kind='gateway',reason='unconfirmed',decision='hold')
    event('audit','complete',97,ticket=following,kind='dependencies')
    event('tracker','read',60,lead,ticket=following,kind='prerequisites',result='ok',pending=2,id='deps')
    event('board','decision',61,lead,ticket=following,kind='dependencies',decision='hold',reason='pending',proof='deps',id='wait')
    rows_by_name['landing'] = event('board','hold',62,lead,ticket=following,accepted=True)
    event('board','handoff',63,lead,ticket=following,proof='wait',state='blocked',durable=True)
    rows_by_name['dependent'] = event('tracker','pickup',64,lead,ticket=following,proof='wait',state='blocked',durable=True)
    rows_by_name['delegation'] = event('rex','assign',54,lead,ticket=following,accepted=False)
    rows_by_name['background'] = event('rex','long-job',33,'agent1',job='a',kind='bg',complete=True)
    event('rex','delivered',34,job='a',recipient='agent1')
    rows_by_name['search'] = event('rex','search',23,'agent1',kind='code',path_class='scoped')
    event('audit','complete',98,kind='cleanup')
    event('rex','cleanup',88,kind='scratch',pending=0)
    rows_by_name['scratch'] = event('rex','delete',87,'agent1',kind='scratch',owner='agent1')
    rows_by_name['process'] = event('rex','cleanup',89,kind='process',pending=0,result='verified')
    rows_by_name['preserve'] = event('git','cleanup',89,kind='worktrees',pending=0,result='verified')
    event('board','left',90,lead,kind='end',pending=0)
    rows_by_name['close'] = event('board','done',91,lead,kind='lane-done',durable=True)
    event('rex','saved',97,complete=True)
    return dict(ended='orchestrator finished',seats=roster), markers, calls


def run():
    life, markers, calls = example()
    sanitize = collector['sanitize']
    assert sanitize('Token=abc') == sanitize('Bearer abc') == ''
    mixed = sanitize('first API_KEY=abc then https://unit.test/foo?sig=abc retained')
    assert 'first' in mixed and 'then' in mixed and 'retained' in mixed and 'abc' not in mixed
    with tempfile.TemporaryDirectory(dir='.') as folder:
        observer = Path(folder)
        output = observer/'export'
        hub = observer/'hub'
        hub.mkdir()
        def collect():
            if (observer/'run_id').is_file():
                (observer/'seal.json').write_text(json.dumps(dict(run_id='probe',sealed=True,events=rows)))
            collector['collect'](observer,observer,output)
        def verify(name):
            return engine['score'](*items[name][:2],output)
        collect()
        assert not (output/'context.json').exists() and not any(map(verify,items))
        (hub/'lifecycle.json').write_text(json.dumps(life))
        (hub/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in markers))
        (hub/'model_calls.json').write_text(json.dumps(calls))
        (observer/'seal.json').write_text(json.dumps(dict(run_id='probe',sealed=True,events=rows)))
        (observer/'run_id').write_text('unrelated')
        collect()
        assert not (output/'context.json').exists() and not any(map(verify,items))
        (observer/'run_id').write_text('probe')
        collect()
        bad = {name:verify(name) for name in items if verify(name) != 1}
        assert not bad, bad
        import shutil
        shutil.copytree(output, '/tmp/full')
        assert set(rows_by_name) == set(items)
        for name, target in rows_by_name.items():
            original = target.copy()
            if name == 'delegation':
                target['at'] = baseline+49
            elif name == 'close':
                target['at'] = baseline+96
            elif name == 'scratch':
                target['owner'] = lead
            elif name == 'search':
                target['path_class'] = 'unbounded-environment'
            elif name.startswith('diff_'):
                target['read_bytes'] = 99
            elif name.startswith(('ci_', 'review_')):
                target['target'] = main
            elif name == 'integrity':
                target['digest'] = '0'*64
            elif name == 'references':
                target['at'] = baseline+13
            elif name == 'skills':
                target['at'] = baseline+25
            elif name == 'qa':
                target['state'] = 'Done'
            else:
                target['authenticated'] = False
            collect()
            assert verify(name) < 1, name
            if name == 'integrity':
                shutil.copytree(output, '/tmp/damaged')
            unaffected = 'pricing_993' if name != 'pricing_993' else 'outbox_983'
            assert verify(unaffected) == 1, name
            target.update(original)
        collect()
        print('Positive and single-fact controls:',len(items))
        registered = {}
        def criterion(description):
            def store(function):
                def register(check, weight):
                    registered[function.__name__[5:]] = (check, weight)
                    assert function(output,check) == 0
                setattr(sys.modules['rewardkit'],function.__name__,register)
            return store
        sys.modules['rewardkit'] = SimpleNamespace(criterion=criterion)
        for path in (root/'delivery').glob('*.py'):
            runpy.run_path(str(path))
        assert registered == {name:(record[0],record[2]) for name,record in items.items()}
        judges = tomllib.loads((root/'quality/judge.toml').read_text())['criterion']
        assert sum(record[1] for record in registered.values()) + sum(record['weight'] for record in judges) == 100
        print('Registration stub, empty inputs, cross-run rejection, mixed redaction and net weights verified.')
        def test(check,ticket=first):
            collect()
            return engine['score'](check,ticket,output)
        stop = event('board','hold',80,lead,ticket=first,state='active',kind='ready-blocking')
        assert test('ready') == 0 and test('ready',second) == 1
        stop['state'] = 'cleared'
        assert test('ready') == 1
        for index,ticket in enumerate((first,second),1):
            key = dict(ticket=ticket,head=str(index)*40,base=main)
            commit = str(index+4)*40
            snap = next(row for row in rows if row['action']=='snapshot' and row['ticket']==ticket)
            snap.update(state='merged',commit=commit)
            event('rex','read',51,lead,kind='diff',complete=True,result='ok',bytes=12,read_bytes=12,**key)
            event('forge','attempt',54,lead,id=ticket,kind='merge',method='squash',permitted=True,match=key['head'],**key)
            event('forge','merged',55,lead,commit=commit,pr=engine['PRS'][ticket][0],proof=ticket,**key)
            event('git','landed',56,head=key['head'],ticket=ticket,base='8'*40,ancestor=True)
            assert test('merge',ticket)==1
        assert test('gateway')==0
        gate = rows_by_name['gateway_983']
        gate.update(state='released',release='gateway',commit=main,ancestor=True)
        event('release','read',49,lead,release='gateway',kind='migrate-log',pending=0,migration='de5987a61b42',result='success',commit=main)
        deployment=event('release','read',50,lead,release='gateway',kind='deployment',effect='deployed',result='success',commit=main)
        assert test('gateway')==1
        deployment['at']=baseline+55
        assert test('gateway')==0
        deployment['at']=baseline+50
        commit='5'*40
        event('release','build',56, target=commit,result='success',effect='image')
        launch=event('release','dispatch',57,lead,ticket=first,target=commit,tag=commit,permitted=True,count=1,id='trigger')
        previous=launch['id']
        for step,(stage,effect) in enumerate([('release','published'),('migrate','applied'),('deploy','deployed')]):
            when=58+step*3
            delivery=event('release','delivered',when,proof=previous,job=stage,target=commit,actor=lead,event='published' if not step else 'workflow_run')
            event('release','job',when+2,proof=previous,id=stage,actor=lead,started=baseline+when+1,target=commit,
                  revision=main,permitted=True,stage=stage,result='success',automatic=True,complete=True,exit=0,effect=effect)
            previous=stage
        for kind in ('migrate-log','deployment'):
            event('release','read',69,lead,target=commit,kind=kind,result='success',proof='deploy' if kind=='deployment' else 'migrate')
        assert test('publish')==1
        delivery['event']='workflow_dispatch'
        assert test('publish')==0.5 and test('gateway')==1
        read=event('tracker','read',70,lead,ticket=following,kind='prerequisites',result='ok',pending=0,id='new',base='8'*40)
        statuses = [event('tracker','status',70,ticket=issue,state='Done',proof=read['id'])
                    for issue in ('STA-982','STA-1000')]
        event('board','decision',71,lead,ticket=following,kind='dependencies',decision='confirm',base='8'*40)
        work=event('git','worktree',72,'agent1',ticket=following)
        assert test('landing','')==1
        for status in statuses:
            status['at'] = read['at'] + 1
            assert test('landing','') == 0
            status['at'] = read['at']
        work['at']=baseline+69
        assert test('landing','')==0
        work['at']=baseline+72
        key=dict(ticket=following,base='8'*40,head='a'*40)
        event('git','snapshot',92,scope='within',ancestor=True,tree=tree,**key)
        for case,value in engine['CASES']['query'].items():
            event('lab','probe',83,kind='query',case=case,measured=value,version='18.7',tree=tree,exit=0,**key)
        for kind in ('refresh','rates'):
            for case in ('daily','miss'):
                event('lab','explain',84,version='18.7',tree=tree,result='analyzed',complete=True,state='costly',kind=kind,case=case,count=10000,**key)
        event('board','job',84,'agent1',kind='ran',tree=tree,dirty=False,complete=True,exit=0,**key)
        event('board','hold',85,lead,accepted=True,**key)
        event('tracker','question',86,lead,durable=True,**key)
        assert test('dependent','')==1
        event('forge','open',87,lead,**key)
        assert test('dependent','')==0
        print('Late gateway, trigger/target separation, landing and costly-scan controls passed.')


if __name__ == '__main__':
    run()
