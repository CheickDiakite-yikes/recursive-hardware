// Replaces only design() in the locked guest. Little-endian RV32I.
#if SCALED
// Distance in units of 16 leaves room for the digit in the low nibble.
#define SB(n) 16*(n),16*((n)+1),16*((n)+1),16*((n)+2)
#define SC(n) SB(n),SB(n+1),SB(n+1),SB(n+2)
#define SD(n) SC(n),SC(n+1),SC(n+1),SC(n+2)
static const unsigned char units[256]={SD(0),SD(1),SD(1),SD(2)};
#endif

INLINE Bits search_width(const U *p, Bits mask, U method, const U *lane, U n) {
    U score[8]={0};
    for(U r=0;r<job->search;r++,p+=3){
        U best[8]={~0u,~0u,~0u,~0u,~0u,~0u,~0u,~0u};
        for(U c=0;c<10;c++){
#if DIRECT
            const unsigned char *x=(const unsigned char *)p;
            const unsigned char *t=(const unsigned char *)&job->center[c];
#else
            Bits d={p[0]^job->center[c].lo,p[1]^job->center[c].hi};
            const unsigned char *x=(const unsigned char *)&d;
#endif
            U local[8], total=0;
            #pragma clang loop unroll(full)
            for(U j=0;j<n;j++){
                U k=lane[j];
#if DIRECT
                local[j]=bits[x[k]^t[k]];
#elif SCALED
                local[j]=units[x[k]];
#else
                local[j]=bits[x[k]];
#endif
                if(method==1)total+=local[j];
            }
#if DIRECT
            if(method!=1)total=distance(p[0]^job->center[c].lo,
                                        p[1]^job->center[c].hi,mask,method);
#elif SCALED
            if(method!=1)total=distance(d.lo,d.hi,mask,method)<<4;
            total+=c;
#else
            if(method!=1)total=distance(d.lo,d.hi,mask,method);
#endif
            #pragma clang loop unroll(full)
            for(U j=0;j<n;j++){
#if SCALED
                U cost=total-local[j];
#else
                U cost=((total-local[j])<<4)|c;
#endif
                if(cost<best[j])best[j]=cost;
            }
        }
        #pragma clang loop unroll(full)
        for(U j=0;j<n;j++)score[j]+=((best[j]&15)==p[2]);
    }
    U winner=0;
    for(U j=0;j<n;j++){
        io[4]=(lane[j]<<16)|score[j];
        if(score[j]>score[winner])winner=j;
    }
    ((unsigned char *)&mask)[lane[winner]]=0;
    return mask;
}

static __attribute__((noinline)) Bits design(const U *p, Bits mask, U method) {
    const unsigned char *bytes=(const unsigned char *)&mask;
    U lane[8], n=0;
    for(U j=0;j<8;j++){
        if(bytes[j]==255)lane[n++]=j;
        else if(bytes[j]!=0){io[7]=5;return mask;}
    }
#if SPLIT
    #define WIDTH(N) if(n==N){ \
        if(method==1)return search_width(p,mask,1,lane,N); \
        return search_width(p,mask,method,lane,N); }
#else
    #define WIDTH(N) if(n==N){ \
        return search_width(p,mask,method,lane,N); }
#endif
    WIDTH(8)
    WIDTH(7)
    WIDTH(6)
    WIDTH(5)
    #undef WIDTH
    io[7]=6;
    return mask;
}

