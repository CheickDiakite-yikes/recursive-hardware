// Exact shared-pair selection. Input contract in ENGINE.md and WEIGHTED.md.
// RAM in 0x6000..0x63ff starts at zero. Caller supplies 15 distinct triples.
typedef unsigned U;
typedef struct { U key, mask, sum, kept; } Entry;
typedef struct { U first, second, third, value; } Plan;
static inline __attribute__((always_inline)) void score(Plan *best, const U *weight, const U *words,
                         U mask, U free, U x, U y, U z){
    U a=0,b=0,c=0,i1=0,i2=0,i3=0,total=0;
    for(U i=0;i<15;i++){
        U w=weight[i],v=(mask&1)?w:0;
        mask>>=1;
        total+=v;
        if(!free)continue;
        U d=w+w-v;
        if(d>a){c=b;i3=i2;b=a;i2=i1;a=d;i1=i;}
        else if(d>b){c=b;i3=i2;b=d;i2=i;}
        else if(d>c){c=d;i3=i;}
    }
    if(free>=1)total+=a;
    if(free>=2)total+=b;
    if(free>=3)total+=c;
    if(total>best->value){
        best->value=total;
        if(free==3){x=words[i3]|(1u<<30);}
        if(free>=2){y=words[i2]|(1u<<30);}
        if(free>=1){z=words[i1]|(1u<<30);}
        best->first=x;best->second=y;best->third=z;
    }
}
int main(void){
    volatile U *io=(volatile U *)0x10000;
    const U *words=(const U *)0x3010,*weight=(const U *)0x5000;
    Entry *table=(Entry *)0x6000;
    U indices[15],keys[10],masks[10],count=0;
    if(*(volatile U *)0x3000!=15){io[7]=~0u;for(;;){}}
    for(U i=0;i<15;i++){
        U j=i;
        while(j && weight[indices[j-1]]>weight[i]){
            indices[j]=indices[j-1];
            j--;
        }
        indices[j]=i;
    }
    for(U j=0;j<15;j++){
        U i=indices[j], w=words[i], amount=weight[i];
        for(U h=0;h<2;h++){
            U t=h?w>>10:w&0xfffff;
            U slot=((t>>10)+(t<<3)+t)&63;
            while(table[slot].sum && table[slot].key!=t)slot=(slot+1)&63;
            Entry *e=&table[slot];
            U bit=1u<<i;
            if(e->mask&bit)continue;
            e->mask|=bit;e->key=t;
            if(e->sum>amount)e->kept=1;
            e->sum+=amount;
        }
    }
    for(U h=0;h<64;h++)if(table[h].kept){
        if(count==10){io[7]=~0u;for(;;){}}
        keys[count]=table[h].key;
        masks[count++]=table[h].mask;
    }
    Plan best={0,0,0,0};
    score(&best,weight,words,0,3,0,0,0);
    for(U i=0;i<count;i++){
        U x=keys[i],m=masks[i];
        score(&best,weight,words,m,2,x,0,0);
        for(U j=i+1;j<count;j++){
            U y=keys[j],p=m|masks[j];
            score(&best,weight,words,p,1,x,y,0);
            for(U k=j+1;k<count;k++)
                score(&best,weight,words,p|masks[k],0,x,y,keys[k]);
        }
    }
    U answer[3]={best.first,best.second,best.third},covered=0;
    for(U i=0;i<3;i++){
        U key=answer[i],gain=0;
        for(U j=0;j<15;j++){
            U w=words[j],bit=1u<<j,seen=(covered&bit)!=0;
            if((w|(1u<<30))==key){gain+=weight[j]<<(1-seen);covered|=bit;}
            else if(!seen && (w>>10==key || (w&0xfffff)==key)){gain+=weight[j];covered|=bit;}
        }
        io[3]=key;
        io[4]=gain;
    }
    io[4]=count;
    io[7]=best.value;
    for(;;){}
}
