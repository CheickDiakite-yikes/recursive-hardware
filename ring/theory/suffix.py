"""Diagnostic population, independent of assigned test streams. No observed fits used."""
import collections,sys,ctypes,json
from pathlib import Path
from ring.results.archive import Reference
from ring.rules.oracle import TEACHERS,truth,teacher
from ring.measure import require,save

def sweep():
    ref=Reference()
    buf=ctypes.create_string_buffer(65536)
    out={}
    counts=collections.Counter()
    classes=collections.Counter()
    teacher_counts=collections.Counter()
    effective=collections.Counter()
    by_parent={}
    for f in range(256):
        ref.c.forecast(bytes([f]),1,4,buf)
        raw=buf.raw
        predictions=[raw[s:s+256] for s in range(0,65536,256)]
        # Full set, including duplicates and simple functions, is what the guest searches.
        buckets=collections.defaultdict(list)
        for i,p in enumerate(predictions):buckets[p].append(i)
        require(len(predictions)==256,'rules')
        if f in (0,72,135,240):
            require(all(truth([f,i],4)==p for i,p in enumerate(predictions)),'cross check')
        size=len(buckets)
        counts[size]+=1
        classes.update(len(group) for group in buckets.values())
        if f in TEACHERS:
            effective[size]+=1
            evals=[len(buckets[predictions[x]]) for x in TEACHERS if x!=f]
            teacher_counts.update(evals)
            by_parent[str(f)]={'classes':size,'ambiguous_teachers':len(evals)-evals.count(1)}
        out[str(f)]=[ids for ids in buckets.values() if len(ids)>1]
    require(all(any({0,255}<=set(g) for g in groups) for groups in out.values()),'constant cancellation')
    def ceiling(parents):
        total=len(parents)*(len(TEACHERS)-1)
        lost=ambig=0
        for f in parents:
            suffixes=set(TEACHERS)-{f}
            for g in out[str(f)]:
                n=len(suffixes.intersection(g))
                lost+=max(0,n-1)
                ambig+=n
        return dict(total=total,unique_possible=total-ambig,bayes_possible=total-lost)
    dev=json.loads(Path('ring/protocol/dry.json').read_text())
    study=set(TEACHERS)-{teacher(s,1)[0] for s in dev['lineages']}
    return dict(teacher_space=ceiling(TEACHERS),study_population=ceiling(study),
        class_count_histogram=dict(counts),multiplicity=dict(classes),
        eligible_parent_class_counts=dict(effective),teacher_multiplicity=dict(teacher_counts),teacher_counts=by_parent,
        collisions=out)

if __name__=='__main__':
    data=sweep()
    for k in ('class_count_histogram','multiplicity','eligible_parent_class_counts','teacher_multiplicity'):
        print(k,data[k])
    save(Path(sys.argv[1]),data)
