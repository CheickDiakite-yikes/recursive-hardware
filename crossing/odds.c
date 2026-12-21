// Recompute the risk of every possible position on observation 16.
// Finite differences are avoided. All counts and rescaled risks fit in 32 bits.
typedef unsigned U;
#define io ((volatile U*)0x10000)
#define observations ((volatile unsigned char*)0x6800)
#define costs ((volatile U*)0x7000)
#define INF 1000000u
static U prefix[17],tail[17],distant[17];
static U min(U a,U b){return a<b?a:b;}

static void extend(U *v,U phase,U n,U backward) {
    U work[17], next[17];
    while(n--) {
        for(U i=0;i<17;i++) work[i]=v[i]+(backward?costs[17*phase+i]:0);
        for(U i=0;i<17;i++) {
            U opt=work[i];
            if(i) opt=min(opt,work[i-1]+1);
            if(i<16) opt=min(opt,work[i+1]+1);
            next[i]=opt+(backward?0:costs[17*phase+i]);
        }
        for(U i=0;i<17;i++) v[i]=next[i];
    }
}

int main(void) {
    io[1]=0;
    io[2]=0;
    for(U i=0;i<17;i++) prefix[i]=tail[i]=i?INF:0;
    extend(prefix,1,16,0);
    extend(tail,0,24,1);
    for(U i=0;i<17;i++) distant[i]=tail[i];
    extend(distant,1,72,1);
    for(U i=0;i<17;i++) {
        io[3]=prefix[i];
        io[3]=tail[i];
        io[3]=distant[i];
    }
    for(U q=0;q<17;q++) {
        U n=0;
        for(U k=0;k<16;k++) n+=observations[q*16+k];
        U best=0xffffffff,which=0;
        for(U i=0;i<17;i++) {
            U risk=0;
            for(U j=0;j<18;j++)
                risk+=prefix[i]+(j<=n?distant[i]:tail[i]);
            if(risk<best) { best=risk; which=i; }
        }
        io[4]=which;
        io[4]=best;
    }
    io[7]=0;
    return 0;
}
