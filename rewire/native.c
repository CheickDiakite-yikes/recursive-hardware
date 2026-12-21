#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
typedef uint32_t U;
typedef struct { U x,y; } Pair;
typedef struct {U fixed,row[32];Pair work[128];U gate[24];Pair demo[12];} Task;
_Static_assert(sizeof(Task)==337*4,"layout");
static Task inputs[24];
static volatile U observed[24][208];
static unsigned size[24];

static uint64_t now(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))abort();
    return t.tv_sec*UINT64_C(1000000000)+t.tv_nsec;
}
static inline U apply(U map[8][16],U x){
    U u=0;
    for(int k=0;k<8;k++){u|=map[k][x&15];x>>=4;}
    return u;
}

__attribute__((noinline)) static void solve(int i){
    const Task *t=&inputs[i];
    U map[8][16],front[12];
    for(int j=0;j<8;j++){
        const U *r=&t->row[4*j];
        for(int k=0;k<16;k++)
            map[j][k]=(k&1?r[0]:0)|(k&2?r[1]:0)|(k&4?r[2]:0)|(k&8?r[3]:0);
    }
    for(int j=0;j<32;j++)if(apply(map,1u<<j)!=t->row[j])abort();
    unsigned n=0;
    for(int j=0;j<128;j++)observed[i][n++]=apply(map,apply(map,t->work[j].x)&t->work[j].y);
    for(int j=0;j<12;j++)front[j]=apply(map,t->demo[j].x);
    for(int k=0;k<24;k++){
        U gate=t->gate[k];
        U j=0;
        while(j<12 && apply(map,front[j]&gate)==t->demo[j].y)j++;
        observed[i][n++]=gate;
        observed[i][n++]=j;
        if(j==12){
            for(int h=0;h<32;h++)observed[i][n++]=apply(map,t->row[h]&gate);
            size[i]=n;
            return;
        }
    }
    abort();
}

int main(void){
    int n=(int)fread(inputs,sizeof(Task),24,stdin);
    if(n==0)return 1;
    for(int i=0;i<n;i++)solve(i);
    for(int b=0;b<21;b++){
        uint64_t t=now();
        for(int j=0;j<1024;j++)for(int i=0;i<n;i++)solve((i+j)%n);
        printf("%llu\n",(unsigned long long)(now()-t));
    }
    for(int i=0;i<n;i++){
        for(unsigned j=0;j<size[i];j++)printf("%u ",observed[i][j]);
        printf("\n");
    }
}
