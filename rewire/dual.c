// For each source/destination pair, collect the relay bits that connect it.
// Count distinct unions of these supports, capped at the required 24.
// Static storage starts clear. This function runs once per restored branch.
static unsigned char seen[512];
static U screen(const U *graph){
    U reachable=0,n=0,locations[9],out[9];
    for(U i=0;i<32;i++)reachable|=graph[i];
    for(U j=0,bit=1;j<32;j++,bit<<=1)if((reachable&bit) && graph[j]){
        if(n==9)return 10<<8;
        locations[n]=bit;
        out[n++]=graph[j];
    }
    U incoming[32];
    for(U j=0,bit=1;j<32;j++,bit<<=1){
        U s=0;
        for(U k=0;k<n;k++)s=(s<<1)|!!(out[k]&bit);
        incoming[j]=s;
    }
    U unions[24],count=1;
    unions[0]=0;
    seen[0]=1;
    for(U i=0;i<32;i++){
        U word=graph[i],src=0;
        for(U k=0;k<n;k++)src=(src<<1)|!!(word&locations[k]);
        if(!src)continue;
        for(U j=0;j<32;j++){
            U support=src&incoming[j];
            if(seen[support])continue;
            U prev=count;
            for(U k=0;k<prev;k++){
                U next=unions[k]|support;
                if(!seen[next]){
                    seen[next]=1;
                    unions[count++]=next;
                    if(count==24)return (24<<16)|(n<<8);
                }
            }
        }
    }
    return (count<<16)|(n<<8)|1;
}
