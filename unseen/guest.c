// RV32I. A single binary includes every competing program.
typedef unsigned U;
typedef struct { U word[4]; } Map;
typedef struct {
    Map a[2],b[2];          // 0..63
    U examples[12];         // 64..111
    U count, pad[3];        // 112..127
    U order[52], gap[12];   // 128..383
    U reference[4];         // 384..399 (only after a signed-off proposal)
    U tests[TESTS];
} Job;
_Static_assert(__builtin_offsetof(Job, reference)==384,"wire layout");
_Static_assert(sizeof(Job)<=1024,"too many tests");
#define io ((volatile U*)65536)
#define strategy (*(volatile U*)0x67fc)
static Map past[5],center[4];
static U saved[5];

#define OP(name,number) static inline U name(U a,U b) { U z; \
    __asm__ volatile(".insn r 0x2b, 0, " #number ", %0, %1, %2":"=r"(z):"r"(a),"r"(b));return z; }
OP(compose,0)
OP(apply,1)
OP(use,2)
OP(write_row,3)
OP(after,4)
OP(before,5)

static inline void install(const Map *m,U slot){
    for(U s=0;s<4;s++){
        U z=write_row(m->word[s],slot+s);
        if(z)io[7]=0xff;
    }
}

static inline void make(Map *m,U p,U i,U q){
    for(U s=0;s<4;s++){
        U v=center[i].word[s];
        if(p)v=compose(past[p].word[s],v);
        if(q)v=compose(v,past[q].word[s]);
        m->word[s]=v;
    }
}

// A temporary candidate owns slot zero. Three past winners can be sources.
static inline void make_hot(Map *m,U p,U i,U q,U mask){
    U hasp=p && ((mask>>(p-1))&1);
    U hasq=q && ((mask>>(q-1))&1);
    #pragma clang loop unroll(full)
    for(U s=0;s<4;s++){
        U v=center[i].word[s];
        if(p) v=hasp?before(v,4*p+s):compose(past[p].word[s],v);
        if(q) v=hasq?after(v,4*q+s):compose(v,past[q].word[s]);
        m->word[s]=v;
    }
}

// The inner loop is specialized once per way of evaluating the same hypothesis.
#define OBSERVE(BODY) do { \
    for(U t=0;t<12;t++) { \
        U obs=job->examples[t],x=obs&7; \
        _Pragma("clang loop unroll(full)") \
        for(U i=0;i<6;i++){U s=(obs>>(3+2*i))&3; BODY} \
        if(x!=(obs>>15))return t|(x<<8); \
    } return 12; } while(0)
#define NOTHING
#define CALL_P x=use(x,basep+s);
#define CALL_Q x=use(x,baseq+s);
#define READ_P x=apply(x,mp->word[s]);
#define READ_Q x=apply(x,mq->word[s]);
#define BETWEEN x=apply(x,m->word[s]);
#define TRIAL(P,Q) OBSERVE(P BETWEEN Q)
__attribute__((noinline))
static U modular(volatile Job *job,U id,U enabled){
    U p=id>>5,q=(id>>2)&7;
    U basep=p*4,baseq=q*4;
    const Map *mp=past+p,*mq=past+q,*m=center+(id&3);
    U left=p?1+((enabled>>(p-1))&1):0;
    U right=q?1+((enabled>>(q-1))&1):0;
    switch(3*left+right) {
    case 0: TRIAL(NOTHING,NOTHING);
    case 1: TRIAL(NOTHING,READ_Q);
    case 2: TRIAL(NOTHING,CALL_Q);
    case 3: TRIAL(READ_P,NOTHING);
    case 4: TRIAL(READ_P,READ_Q);
    case 5: TRIAL(READ_P,CALL_Q);
    case 6: TRIAL(CALL_P,NOTHING);
    case 7: TRIAL(CALL_P,READ_Q);
    default:TRIAL(CALL_P,CALL_Q);
    }
}

__attribute__((noinline))
static U flattened(volatile Job *job,Map *m,U cache){
    if(cache){install(m,0);OBSERVE(x=use(x,s););}
    OBSERVE(BETWEEN);
}

// Production loops know whether a parent is a slot or a row of ordinary data.
// The two loops differ only in the source of the map. Both keep a trial in
// scratch and publish a software copy only when a candidate passes.
__attribute__((noinline))
static U score_scratch(volatile Job *job){
    OBSERVE(x=use(x,s););
}
__attribute__((noinline))
static U score_home(volatile Job *job,U home){
    OBSERVE(x=use(x,s+home););
}
static inline __attribute__((always_inline))
U fast(volatile Job *job,Map *result,U hot,U home){
    U count=job->count;
    for(U j=0;j<count;j++) {
        U id=job->order[j],p=id>>5,q=(id>>2)&7;
        Map trial;
        #pragma clang loop unroll(full)
        for(U s=0;s<4;s++){
            U v=center[id&3].word[s];
            if(p)v=hot?before(v,p*4+s):compose(past[p].word[s],v);
            if(q)v=hot?after(v,q*4+s):compose(v,past[q].word[s]);
            trial.word[s]=v;
            U status=write_row(v,s+home);
            if(status)io[7]=0xff;
        }
        U score=home?score_home(job,home):score_scratch(job);
        io[4]=(id<<16)|score;
        if(score==12){
            *result=trial;
            return id;
        }
    }
    return 255;
}

__attribute__((noinline))
static U solve(volatile Job *job,U g,U version,U mask){
    // Strategies: 0 inherited, 1 registers, 2 flattened, 3 temporary,
    // 4 cold cache, 5 flattened with cached service, 6 hot vector, 7 cold vector.
    // 8 optimized persistent, 9 optimized reload, 10 optimized scratch.
    // 11 permanent table file. Each generation writes directly to its own address.
    U enabled=version==0||version==6?mask:version==4||version==7?7:0;
    io[3]=0xa0+g;
    if(version==4||version==7||version==9)for(U j=1;j<=g;j++)install(past+j,j*4);
    for(U i=0;i<4;i++)for(U s=0;s<4;s++)
        center[i].word[s]=compose(job->a[i>>1].word[s],job->b[i&1].word[s]);
    Map *result=&past[g+1];
    U flat=(version==2 || version==3 || version>=5);
    U win=255;
    if(version==11)win=fast(job,result,1,((g+1)&3)*4);
    else if(version==10)win=fast(job,result,0,0);
    else if(version>=8)win=fast(job,result,1,0);
    else for(U j=0,count=job->count;j<count;j++){
        U id=job->order[j],score;
        if(flat){
            if(version>=6)make_hot(result,id>>5,id&3,(id>>2)&7,enabled);
            else make(result,id>>5,id&3,(id>>2)&7);
            score=flattened(job,result,version==3||version>=6);
        }else score=modular(job,id,enabled);
        io[4]=(id<<16)|score;
        if(score==12){win=id;break;}
    }
    if(win==255)return 1;
    if(!flat)make(result,win>>5,win&3,(win>>2)&7);
    // Commit all outputs before the reference becomes readable.
    for(U s=0;s<4;s++)io[4]=0x80000000|result->word[s];
    io[3]=0xb0000000|win;
    for(U s=0;s<4;s++){
        U v=job->reference[s];
        if(result->word[s]!=v)return 2;
        saved[s]=v;
    }
    io[3]=0xc0+g;
    U cached=version!=1 && version!=2;
    U base=(version==0||version==6||version==8||version==11)?((g+1)&3)*4:0;
    if(cached && version!=11 && version!=3 && !(version>=6&&base==0))install(result,base);
    for(U s=0;s<4;s++)for(U x=0;x<8;x++){
        U y=cached?use(x,base+s):apply(x,result->word[s]);
        if(y!=((saved[s]>>(3*x))&7))return 3;
    }
    io[3]=0xd0+g;
    for(U t=0;t<TESTS;t++){
        U d=job->tests[t],x=d&7;
        if(cached){
            #pragma clang loop unroll(full)
            for(U k=0;k<12;k++)x=use(x,base+((d>>(3+2*k))&3));
        }else{
            #pragma clang loop unroll(full)
            for(U k=0;k<12;k++)x=apply(x,result->word[(d>>(3+2*k))&3]);
        }
        io[4]=x;
    }
    io[3]=0xe0+g;
    return 0;
}

int main(void){
    U version=strategy;
    for(U g=0;g<4;g++){
        io[1]=g;
        U fail=solve((volatile Job*)(0x6800+(g<<10)),g,version,io[0]);
        if(fail){io[7]=fail;return 0;}
    }
    io[7]=0;
    return 0;
}
