// MODE 0 generic, 1 support <=2, 2 superincreasing, 3 private price certificate.
// Shared front end for 15 distinct triples, positive integer weights. No paid lookup.
typedef unsigned U;
typedef struct { U key, score, mask, aux; } Entry;
static inline __attribute__((always_inline)) U loss(U bits,const U *weight){
    U v=0;
    while(bits){if(bits&1)v+=*weight;bits>>=1;weight++;}
    return v;
}
int main(void){
    volatile U *io=(volatile U *)0x10000;
    const U *words=(const U *)0x3010,*weights=(const U *)0x5000;
    Entry *table=(Entry *)0x6000,*list[45],*x,*y,*z;
    U order[15],N=15,top=0,second=1,third=2,price=0;
    if(*(volatile U *)0x3000!=15){io[7]=~0u;for(;;){}}
    for(U i=0;i<15;i++){
        Entry *e=table+64+i;
        e->key=words[i]|(1u<<30);
        e->mask=1u<<i;
        e->score=weights[i]*2;
        list[i]=e;
#if MODE==2
        U j=i;
        while(j && weights[order[j-1]]>weights[i]){order[j]=order[j-1];j--;}
        order[j]=i;
#endif
    }
    // A stable top-three scan, processing all private keys first.
    top=second=third=79; // zero sentinel
    for(U i=64;i<79;i++){
        U s=table[i].score;
        if(s>table[top].score){third=second;second=top;top=i;}
        else if(s>table[second].score){third=second;second=i;}
        else if(s>table[third].score)third=i;
    }
    price=table[third].score;
    U peak=0;
    for(U j=0;j<15;j++){
#if MODE==2
        U i=order[j];
#else
        U i=j;
#endif
        U w=words[i],v=weights[i];
        for(U h=0;h<2;h++){
            U key=h?w>>10:w&0xfffff, t=((key>>10)+(key<<3)+key)&63;
            while(table[t].score && table[t].key!=key)t=(t+1)&63;
            Entry *e=table+t;
            U bit=1u<<i;
            if(bit&e->mask)continue;
            e->mask|=bit;e->key=key;
#if MODE==1
            e->aux++;
#elif MODE==2
            if(e->score>v)e->aux=1;
#elif MODE==3
            U r=v>=price?0:price-v;
            e->aux+=(r<v?r:v);
            if(e->aux>peak)peak=e->aux;
#endif
            e->score+=v;
        }
    }
    U reason=0;
#if MODE==3
    if(peak<=price)reason=1;
#endif
    if(!reason){
        for(U i=0;i<64;i++){
            Entry *e=table+i;
#if MODE==1
            if(e->aux<3)continue;
#elif MODE==2
            if(!e->aux)continue;
#else
            if(!e->score)continue;
#endif
            list[N++]=e;
            U s=e->score;
            if(s>table[top].score){third=second;second=top;top=i;}
            else if(s>table[second].score){third=second;second=i;}
            else if(s>table[third].score)third=i;
        }
    }
    x=table+top;y=table+second;z=table+third;
    U best=x->score+y->score+z->score;
    if(!reason && !((x->mask&y->mask)|((x->mask|y->mask)&z->mask)))reason=2;
    if(!reason){
        best-=loss(x->mask&y->mask,weights)+loss((x->mask|y->mask)&z->mask,weights);
        for(U i=1;i<N;i++){
            Entry *v=list[i];
            U j=i;
            while(j && v->score>list[j-1]->score){list[j]=list[j-1];j--;}
            list[j]=v;
        }
        for(U i=0;i+2<N;i++){
            Entry *a=list[i];
            if(a->score+list[i+1]->score+list[i+2]->score<=best)break;
            for(U j=i+1;j+1<N;j++){
                Entry *b=list[j];
                U raw=a->score+b->score;
                if(raw+list[j+1]->score<=best)break;
                U two=raw-loss(a->mask&b->mask,weights);
                for(U k=j+1;k<N;k++){
                    Entry *c=list[k];
                    if(two+c->score<=best)break;
                    U value=two+c->score-loss((a->mask|b->mask)&c->mask,weights);
                    if(value>best){x=a;y=b;z=c;best=value;}
                }
            }
        }
    }
    io[3]=x->key;io[4]=x->score;
    io[3]=y->key;io[4]=y->score-loss(x->mask&y->mask,weights);
    io[3]=z->key;io[4]=z->score-loss((x->mask|y->mask)&z->mask,weights);
    io[4]=reason;
    io[7]=best;
    for(;;){}
}
