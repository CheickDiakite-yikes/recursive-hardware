"""Transform only independent register operations. Plan over the original image."""
from bootstrap.isa import validate, decode, rd, oracle, unit, rewrite, winner
from tools.record import require


def pure(w):
    return w&127 in (19,51) and rd(w)!=0


def independent(x,y):
    return (pure(x) and pure(y) and rd(x)!=rd(y) and
            rd(x) not in decode(y)[1:] and rd(y) not in decode(x)[1:])


def schedule(base):
    """Sink the previous definition next to a consumer if every swap commutes."""
    targets=validate(base,0)
    code=base.copy()
    swaps=[]
    for i in reversed(range(1,len(code))):
        w=code[i]
        if i in targets or not pure(w) or rd(w) not in decode(w)[1:]:
            continue
        for j in reversed(range(i)):
            if j in targets or not pure(code[j]):
                break
            if rd(code[j])==rd(w):
                if all(independent(code[j],t) for t in code[j+1:i]):
                    for k in range(j,i-1):
                        code[k],code[k+1]=code[k+1],code[k]
                        swaps.append(k)
                break
    return code, swaps


def check_schedule(base, code, swaps):
    targets=validate(base,0)
    fresh=base.copy()
    for i in swaps:
        require(i not in targets and i+1 not in targets, 'moved branch entry')
        require(independent(fresh[i],fresh[i+1]), 'register dependence')
        fresh[i],fresh[i+1]=fresh[i+1],fresh[i]
    require(fresh==code,'wrong permutation')


def collapse(code, counts, spans, site, g):
    i,size=divmod(site,256)
    require(len(set(counts[i:i+size]))==1,'incoherent counts')
    code=rewrite(code,[site],g)
    counts=counts[:i+1]+counts[i+size:]
    spans=spans[:i]+[(spans[i][0],spans[i+size-1][1])]+spans[i+size:]
    return code,counts,spans


def forecast(base,weights,k=3):
    code,counts=base,weights
    spans=[(i,i+1) for i in range(len(base))]
    sites=[]
    for g in range(k):
        rows=oracle(code,counts,g)
        site=winner(rows)
        if not site:
            break
        choice=unit(code,site)
        code,counts,spans=collapse(code,counts,spans,site,g)
        sites.append(dict(choice=choice,score=dict(rows)[site],span=spans[site>>8]))
    return sites, code, [256*i+j-i for i,j in spans if j>i+1]


def optimal(code,counts,k=3):
    """All optimal scores by suffix. Prefer a longer block at the earliest tie."""
    n=len(code)
    options=[[] for _ in code]
    for site,score in oracle(code,counts,0,1+2*k):
        i,size=divmod(site,256)
        require(len(set(counts[i:i+size]))==1, 'unequal weights')
        options[i].append((size,score))
    dp=[[(0,[]) for b in range(k+1)] for i in range(n+1)]
    for i in reversed(range(n)):
        for b in range(1,k+1):
            top=dp[i+1][b]
            for length,gain in options[i]:
                if length//2<=b:
                    value,rest=dp[i+length][b-length//2]
                    if gain+value>=top[0]:
                        top=gain+value,[i*256+length]+rest
            dp[i][b]=top
    return dp[0]
