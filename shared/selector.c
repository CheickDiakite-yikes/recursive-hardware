// RV32I. Workload of at most 15 distinct words of three 10-bit symbols.
// 30 weighted coupons fit in one word. No candidate dictionary is supplied.
typedef unsigned U;
typedef struct { U name, bits; } Item;
static inline U count(U bits, U *weight) {
    U total=0;
    for (U i=0;bits;i++,bits>>=1)
        if (bits&1) total+=weight[i>>1];
    return total;
}
int main(void) {
    volatile U *io=(volatile U *)0x10000;
    U *words=(U *)0x3010, *weights=(U *)0x5000;
    U n=*(volatile U *)0x3000;
    Item v[45];
    U m=0, ans[3]={0,0,0}, best=0;
    if(n>15 || !n) {io[7]=~0u; for(;;){}}
    for(U i=0;i<n;i++){
        U w=words[i];
        for(U j=0;j<3;j++){
#if POLICY==2
            if(j!=1)continue;
#elif POLICY==3
            if(j!=2)continue;
#endif
            U key=j==0?(w|(1u<<30)):j==1?w&0xfffff:w>>10;
            U k=0;
            while(k<m && v[k].name!=key)k++;
            if(k==m){v[m].name=key;v[m++].bits=0;}
            v[k].bits|=(j?1u:3u)<<(2*i);
        }
    }
    if (m<3) {io[7]=~0u;for(;;){}}
#if POLICY==1
    for(U i=0;i<m-2;i++)for(U j=i+1;j<m-1;j++)for(U k=j+1;k<m;k++){
        U score=count(v[i].bits|v[j].bits|v[k].bits,weights);
        if(score>best){
            best=score;ans[0]=i;ans[1]=j;ans[2]=k;
        }
    }
#else
    U taken=0;
    for(U i=0;i<3;i++){
        U largest=0;
        for(U j=0;j<m;j++){
            U gain=count(v[j].bits&~taken,weights);
            if(gain>largest){largest=gain;ans[i]=j;}
        }
        best+=largest;
        taken|=v[ans[i]].bits;
    }
#endif
    U seen=0;
    for(U i=0;i<3;i++){
        Item a=v[ans[i]];
        io[3]=a.name;
        io[4]=count(a.bits&~seen,weights);
        seen|=a.bits;
    }
    io[7]=best;
    for(;;){}
}
