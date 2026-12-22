"""Account for one service-and-search history and a cold start separately."""
import math
from .build import LOCK
from tools.record import require


def fixed_name(mask):
    return f'fixed-{mask:016x}'


def ledger(a, masks):
    events,meta = a.events,a.meta
    seeds = LOCK['route_seeds']
    hz = LOCK['common_mhz']*1e6
    load = 8193  # 8192 writes and one reset tick
    def wall(name, keys):
        return sum(events[name][k]['wall_s'] for k in keys)

    def total(name,arm='0'):
        m=meta[name]
        return load+m['prefix']+m['arms'][arm]['cycles']

    def route(name,i,field='mhz'):
        return meta[name]['routes'][i][field]

    def fixed(i):
        return fixed_name(masks[i])

    def priced(name):
        m = meta[name]
        parts = dict(generate=m['generate_ns']/1e9,
                     proof=wall(name,['proof']),
                     adversarial=wall(name,['mutant','traffic-build','traffic']),
                     synthesis=wall(name,['synth']))
        for seed in seeds:
            for step in ['pnr','pack']:
                k = step+str(seed)
                parts[k]=wall(name,[k])
        single = sum(parts[k] for k in ('generate','proof','adversarial','synthesis','pnr7','pack7'))
        return dict(parts_s=parts,seed7_s=single,all_s=sum(parts.values()))

    builds = {name:priced(name) for name in meta if name.startswith('fixed-') or name=='live'}
    fw = wall('fw',['compiler','flat'])
    static_parts = [total('static'+str(i)) for i in range(4)]
    # The fourth new design is built and receives its image. No fifth search.
    static_cycles = sum(static_parts)+load
    setup = sum(builds[fixed(i)]['seed7_s'] for i in range(1,5))
    setup3 = sum(builds[fixed(i)]['all_s'] for i in range(1,5))
    transferred = sum(route(fixed(i),0,'bytes') for i in range(1,5))
    static = static_cycles/hz+setup
    dyn = {key:total('chain',key) for key in meta['chain']['arms']}
    persistent = total('persistent0','5')
    live = dyn['0']/hz
    require(meta['persistent0']['arms']['5']==meta['chain']['arms']['5'], 'retained timing drift')
    # Clock sensitivity concerns target operation only. Repricing a matched
    # placement also requires that placement's own build time for every route.
    sens = []
    for j,s in enumerate(seeds):
        def target(name,count):
            return count/(route(name,j)*1e6)
        def single(name):
            p=builds[name]['parts_s']
            return sum(p[k] for k in ('generate','proof','adversarial','synthesis','pnr'+str(s),'pack'+str(s)))
        redesigned = sum(target(fixed(i),c) for i,c in enumerate(static_parts+[load]))
        sens.append(dict(seed=s,static_s=redesigned,live_s=target('live',dyn['0']),
                         retained_s=target(fixed(0),persistent),
                         static_build_s=sum(single(fixed(i)) for i in range(1,5))))
    by_stage = []
    for i in range(4):
        key = 'static'+str(i)
        def search(case,mode):
            return meta[case]['arms'][mode]['stages'][0]['search']
        base = search('live'+str(i),'0')
        delta = search(key,'5')-search(key,'0')
        require(base==search(key,'0') and base==meta['chain']['arms']['0']['stages'][i]['search'],
                'checkpoint changed search time')
        by_stage.append(dict(search_saved_vs_retained=delta,full_stage_cycles=static_parts[i],
                             new_build_s=builds[fixed(i+1)]['seed7_s']))
    # Repetitions of the same already-known four designs on warmed chips.
    # This generous bound charges one set of builds, then free reconfiguration.
    saving = persistent-static_cycles
    lower = math.ceil(setup*hz/saving) if saving>0 else None
    host = [v for group in events.values() for v in group.values()]
    return dict(program_s=fw,builds=builds,steps=by_stage,chain_cycles_with_load=dyn,
                static_cycles=static_cycles,live_s=live,static_s=static,retained_s=persistent/hz,
                static_new_build_s=setup,static_three_seeds_s=setup3+static_cycles/hz,
                static_cold_s=static+fw+builds[fixed(0)]['seed7_s'],
                live_cold_s=live+fw+builds['live']['seed7_s'],
                retained_cold_s=persistent/hz+fw+builds[fixed(0)]['seed7_s'],
                static_incremental_bytes=transferred,
                static_at_1_MB_per_s=static+transferred/1e6,static_at_100_MB_per_s=static+transferred/1e8,
                fixed_repeat_break_even_no_transfer=lower,estimated_at_route_clocks=sens,
                observed_commands_s=sum(v['wall_s'] for v in host),
                observed_simulation_s=sum(v['wall_s'] for v in host if v['stage']=='sim'),
                max_child_rss_bytes=max(v['peak_rss_bytes'] for v in host),
                observed_audit_s=sum(m.get('audit_ns',0) for m in meta.values())/1e9,
                observed_one_shot_s=meta['controls']['opt_ns']/1e9,
                native_s={k:v['median_s'] for k,v in meta['native']['methods'].items()})
