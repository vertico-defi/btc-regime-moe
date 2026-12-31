"""Read-only comparison. Exposes no start, timer, service or grant entry point."""
import ast
import json


def assess(legacy,rows,invocation,now):
    reject=legacy.Assessment('incident evidence unmatched')
    try:
        # Never expand eligibility. Preserve baseline cooldown, manager provenance and invocation binding.
        verdict=legacy.assess_incident(rows,invocation,now)
        if verdict.reason not in ('eligible','cooldown'):return verdict
        checkpoints=set()
        guard_sets=set()
        last=-1
        boots=set()
        for row in rows:
            own=row.get('_SYSTEMD_USER_UNIT')==legacy.c.UNIT and row.get('_SYSTEMD_INVOCATION_ID')==invocation
            manager=row.get('_COMM')=='systemd' and row.get('USER_UNIT')==legacy.c.UNIT and row.get('USER_INVOCATION_ID')==invocation
            if not (own or manager):continue
            t=int(row['__MONOTONIC_TIMESTAMP'])
            if t<last or t>now:return reject
            last=t
            boots.add(row.get('_BOOT_ID'))
            if not own:continue
            msg=row['MESSAGE']
            if msg.startswith(legacy.GUARD_PREFIX):
                values=ast.literal_eval(msg[len(legacy.GUARD_PREFIX):])
                if not isinstance(values,list) or not values:return reject
                guards=frozenset(values)
                if not (guards<=legacy.RESOURCE or guards==legacy.HEARTBEAT):return reject
                guard_sets.add(guards)
            elif msg.startswith('{'):
                data=json.loads(msg)
                if data.get('status')!='active_paper_clean_drain':return reject
                checkpoints.add(data['last_timestamp_ms'])
            elif msg and not msg.startswith((' ', 'Traceback (most recent call last):')):
                # Any other terminal line in that actor's invocation is unresolved.
                return reject
        if len(boots)!=1 or len(checkpoints)!=1 or len(guard_sets)!=1:return reject
        return verdict
    except (ValueError,SyntaxError,KeyError,AttributeError,TypeError):
        return reject


def comparison(base,events,start,end):
    import sys
    from unittest.mock import patch
    sys.path.insert(0,str(base/'recovery'))
    from test_recover import incident,INV
    import recover as legacy
    baseline=legacy.assess_incident
    now=3600000020
    clean,swap,deny=incident(['swap_activity'])
    def guarded(values,stamp):
        return {**swap,'MESSAGE':legacy.GUARD_PREFIX+repr(values),'__MONOTONIC_TIMESTAMP':str(stamp)}
    deny={**deny,'__MONOTONIC_TIMESTAMP':'9'}
    other=guarded(['lost_ownership'],3)
    cases={'swap':[clean,swap,deny],'ownership':[clean,other,deny],
           'mixed':[clean,guarded(['swap_activity','lost_ownership'],2),deny],
           'swap_then_ownership':[clean,swap,other,deny],
           'ownership_then_swap':[clean,other,guarded(['swap_activity'],4),deny],
           'cross_invocation':[clean,swap,{**other,'_SYSTEMD_INVOCATION_ID':'b'*32},deny],
           'duplicate_resource':[clean,swap,guarded(['swap_activity'],3),deny],
           'duplicate_denial':[clean,swap,deny,{**deny,'__MONOTONIC_TIMESTAMP':'10'}],
           'truncated':[swap,deny],'missing_denial':[clean,swap],'out_of_order':[swap,clean,deny],
           'additional_transport_error':[clean,swap,{**other,'MESSAGE':'RuntimeError: lost transport'},deny],
           'conflicting_checkpoint':[clean,{**clean,'MESSAGE':clean['MESSAGE'].replace('100','200')},swap,deny]}
    with patch.object(legacy.c,'ctl',side_effect=AssertionError('unit dispatch prohibited')),patch.object(legacy,'run',side_effect=AssertionError('no dispatcher')):
        table={k:[baseline(v,INV,now).reason,assess(legacy,v,INV,now).reason] for k,v in cases.items()}
        for k in ('swap_then_ownership','ownership_then_swap','additional_transport_error','conflicting_checkpoint'):
            assert table[k]==['eligible','incident evidence unmatched']
        for k in ('swap','duplicate_resource','duplicate_denial','cross_invocation'):assert table[k]==['eligible']*2
        for k in ('ownership','mixed','missing_denial','truncated'):assert table[k]==['incident evidence unmatched']*2
        assert table['out_of_order']==['eligible','incident evidence unmatched']
        grouped={}
        for r in events:
            if (r.get('_COMM')=='systemd' and r.get('USER_UNIT')==legacy.c.UNIT and
                r['MESSAGE']==legacy.c.UNIT+': Start request repeated too quickly.' and start<=int(r['__REALTIME_TIMESTAMP'])//1000<end):
                grouped.setdefault((r['_BOOT_ID'],r['USER_INVOCATION_ID']),[]).append(int(r['__MONOTONIC_TIMESTAMP']))
        replay=[]
        for (boot,i),times in grouped.items():
            rs=[r for r in events if r['_BOOT_ID']==boot and int(r['__MONOTONIC_TIMESTAMP'])<=max(times)]
            when=max(times)+3600000000
            replay.append(dict(notices=len(times),baseline=baseline(rs,i,when).reason,offline=assess(legacy,rs,i,when).reason))
    return dict(cases=table,observed=replay)
