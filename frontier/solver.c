// Suffix DP on the unmodified target. Boot code is shared with the staged miner.
// These addresses allow up to 200 words and four action credits.
typedef unsigned U;
#ifndef K
#define K 3
#endif
#define STRIDE ((K==4)?8:4)
typedef struct { U score[STRIDE]; } Cell;
static inline U inputs(U w) {
    U bits = 1u << ((w >> 15) & 31);
    if ((w & 127) == 51) bits |= 1u << ((w >> 20) & 31);
    return bits & ~1u;
}
static inline int alu(U w) { return (w&127)==19 || (w&127)==51; }
int main(void) {
    const U *code = (const U *)0x3010, *freq = (const U *)0x5000;
    Cell *dp = (Cell *)0x5800;
    unsigned char (*take)[STRIDE] = (unsigned char (*)[STRIDE])0x7200;
    unsigned char *entry = (unsigned char *)0x7900;
    volatile U *io = (volatile U *)0x10000;
    U n = *(const volatile U *)0x3000;
    if (n>200) { io[7]=~0u; for (;;) {} }
    // RAM supplied to both selectors is zero at boot.
    for (U i=0;i<n;++i) {
        U w=code[i], op=w&127, off;
        if (op==99) {
            off = ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1;
            if (w>>31) off |= 0xfffff000u;
        } else if (op==111) {
            off = (w&0xff000) | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1;
            if (w>>31) off |= 0xfff00000u;
        } else continue;
        entry[i+((int)off>>2)]=1;
    }
    for(U i=n;i--;) {
        for(U b=1;b<=K;b++) dp[i].score[b]=dp[i+1].score[b];
        U w=code[i], count=freq[i], rd=(w>>7)&31;
        if (!count || !rd || !alu(w)) continue;
        U reads=inputs(w), out=1u<<rd, gain=0;
        for(U j=i+1;j<n && j<=i+2*K;j++) {
            U v=code[j];
            if(entry[j] || !alu(v) || ((v>>7)&31)!=rd) break;
            U add=inputs(v);
            if(!(add & out)) break;
            reads |= add & ~out;
            U rest=reads&(reads-1);
            if(rest&(rest-1)) break;
            gain+=count;
            U cost=(j-i+1)>>1;
            for(U b=cost;b<=K;b++) {
                U value=dp[j+1].score[b-cost]+gain;
                if(value>=dp[i].score[b]) {
                    dp[i].score[b]=value;
                    take[i][b]=j-i+1;
                }
            }
        }
    }
    for(U i=0,b=K; i<n && b;) {
        U len=take[i][b];
        if(!len) {i++;continue;}
        io[3]=(i<<8)|len;
        io[4]=dp[i].score[b]-dp[i+len].score[b-(len>>1)];
        b-=len>>1;
        i+=len;
    }
    io[7]=dp[0].score[K];
    for (;;) {}
}
