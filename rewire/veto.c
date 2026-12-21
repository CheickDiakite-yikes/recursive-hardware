// Sufficient certificate. Bit 0 means impossible. Bits 8..15 record live
// vertices, capped at ten. Bits 16..23 count distinct live rectangles,
// capped at five, with zero in this field when we abstain before counting.
static U screen(const U *graph){
    U reachable=0, n=0;
    for(U i=0;i<32;i++) reachable|=graph[i];
    for(U j=0;j<32;j++){
        if((reachable&1)&&graph[j]&&++n==10)return 10<<8;
        reachable>>=1;
    }
    if(n<=4)return (n<<8)|1;
    U out[5],in[5],count=0;
    for(U j=0,bit=1;j<32;j++,bit<<=1){
        if(!graph[j])continue;
        U src=0;
        for(U i=0;i<32;i++)src=(src<<1)|!!(graph[i]&bit);
        if(!src)continue;
        U k=0;
        while(k<count && (src!=in[k] || graph[j]!=out[k]))k++;
        if(k==count){
            in[count]=src;
            out[count]=graph[j];
            if(++count==5)break;
        }
    }
    return (n<<8)|(count<<16)|(count<=4);
}
