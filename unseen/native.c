// Native deployment comparison. Inputs already in RAM. All per-trial outputs
// go to volatile memory and are compared to the guest outside timed batches.
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint32_t U;
typedef unsigned char B;
typedef B Map[4][8];
static U input[64][8192];
static volatile U output[64][320];
static U sizes[64];

static uint64_t now(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))abort();
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

static U step(U word,Map table,int n){
    U x=word&7;
    for(int i=0;i<n;i++)x=table[(word>>(3+2*i))&3][x];
    return x;
}

__attribute__((noinline)) static void search(U index){
    Map past[5],fresh[4],middle[4];
    volatile U* dst=output[index];
    U written=0;
    for(U s=0;s<4;s++)for(U x=0;x<8;x++)past[0][s][x]=x;
    for(U g=0;g<4;g++){
        const U* job=input[index]+0x6800/4+g*256;
        for(U a=0;a<4;a++)for(U s=0;s<4;s++)for(U x=0;x<8;x++)
            fresh[a][s][x]=job[4*a+s]>>(x*3)&7;
        for(U a=0;a<4;a++)for(U s=0;s<4;s++)for(U x=0;x<8;x++)
            middle[a][s][x]=fresh[2+(a&1)][s][fresh[a>>1][s][x]];
        U found=0;
        for(U i=0;i<job[28];i++){
            U id=job[32+i],p=id>>5,q=(id>>2)&7;
            for(U s=0;s<4;s++)for(U x=0;x<8;x++)
                past[g+1][s][x]=past[q][s][middle[id&3][s][past[p][s][x]]];
            U score=12;
            for(U e=0;e<12;e++){
                U word=job[16+e],y=step(word,past[g+1],6);
                if(y!=word>>15){score=e|(y<<8);break;}
            }
            dst[written++]=(id<<16)|score;
            if(score==12){found=1;break;}
        }
        if(!found)abort();
        for(U s=0;s<4;s++){
            U z=0;
            for(U x=0;x<8;x++)z|=(U)past[g+1][s][x]<<(3*x);
            dst[written++]=0x80000000u|z;
            if(z!=job[96+s])abort();
        }
        for(U s=0;s<4;s++)for(U x=0;x<8;x++)
            if(past[g+1][s][x]!=(job[96+s]>>(3*x)&7))abort();
        for(U i=0;i<32;i++)dst[written++]=step(job[100+i],past[g+1],12);
    }
    sizes[index]=written;
}

int main(void){
    if(fread(input,1,sizeof input,stdin)!=sizeof input)return 1;
    for(U i=0;i<64;i++)search(i);
    for(U b=0;b<21;b++){
        uint64_t t=now();
        for(U r=0;r<256;r++)for(U i=0;i<64;i++)search((i+13*r+b)&63);
        printf("%llu\n",(unsigned long long)(now()-t));
    }
    for(U i=0;i<64;i++){
        for(U j=0;j<sizes[i];j++)printf("%u ",output[i][j]);
        printf("\n");
    }
}
