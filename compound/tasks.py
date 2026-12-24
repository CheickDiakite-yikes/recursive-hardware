"""Input selection and execution order for the third-search intervention."""
from ring.packed.tasks import schedules, stream
from ring.rules.oracle import TEACHERS, digest, target
from tools.record import require

PANELS=('original','fresh')
MODES=('neither','both','first','bank','second','sham')


def order(seed,panel):
    modes=list(MODES)
    stream(f'ring-joint-v1/{seed}/{panel}').shuffle(modes)
    return modes


def tasks(archive):
    seqs=schedules(archive.cfg)
    seen={h for row in archive.tasks.values() for h in row.values()}
    require(len(seen)==96*12,'wrong assignment list')
    for row in archive.rows:
        if row['stage']!=2:
            continue
        seed=row['seed']
        prefix=row['prefix']
        require(len(set(prefix))==len(prefix)==2,'expected two distinct inherited rules')
        original=archive.raw(f'p{seed}/g2/search/truth.bin')
        require(digest(original)==archive.tasks[str(seed)]['g2'],'old target')
        yield row,'original',4,original,seqs[seed][2]
        pool=sorted(set(TEACHERS)-set(seqs[seed])-set(prefix))
        suffix=stream(f'ring-joint-v1/fresh/{seed}').choice(pool)
        fresh=target([*prefix,suffix],6,87000000+seed,8)
        require(digest(fresh) not in seen,'duplicate')
        seen.add(digest(fresh))
        yield row,'fresh',6,fresh,suffix
