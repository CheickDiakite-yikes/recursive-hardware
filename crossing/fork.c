// Only the read after the 16th B batch reveals the continuation.
typedef unsigned U;
typedef U (*reader)(U);
typedef void (*writer)(U);
#include "library.h"
#define io ((volatile U*)0x10000)
#define history ((volatile unsigned char*)0x6900)
#define sample_size (*(volatile U*)0x6800)
#define feed ((volatile unsigned char*)0x6804)
static U slot[32], state[24], mask;

static U times(U a,U b) {
    U value=0;
    while(b) {
        if(b&1) value+=a;
        b>>=1; a<<=1;
    }
    return value;
}

static U select_plan(U seen) {
    U n=sample_size, count=0;
    U offset=seen==28?0:n;
    for(U i=0;i<n;i++) count+=history[offset+i];
    U best=0xffffffff, choice=0;
    for(U j=0;j<20;j++) {
        U value=times(prices[j][0],n+1-count)+times(prices[j][1],count+1);
        if(value<best) { best=value;choice=j; }
    }
    return choice;
}

static void batch(U phase,U trade) {
    if(trade) {
        U take=trade&31, give=trade>>5;
        U dest=slot[give];
        slot[take]=dest;slot[give]=16;
        write_slot[dest](bits[take]);
        mask^=(1u<<give)|(1u<<take);
    }
    for(U i=0;i<24;i++) {
        U code[4],len=0,repeat=i<16?(phase?6:7):(phase?5:3);
        U id=i<16?i:i+8;
        if(slot[id]<16)code[len++]=slot[id];
        else if(i<16) {
            U row=i>>2,col=i&3;
            if(slot[16+row]<16)code[len++]=slot[16+row];
            else { code[len++]=32+2*row;code[len++]=33+2*row; }
            if(slot[20+col]<16)code[len++]=slot[20+col];
            else { code[len++]=40+2*col;code[len++]=41+2*col; }
        } else {
            for(U k=0;k<4;k++)code[len++]=48+4*(i-16)+k;
        }
        U x=state[i];
        while(repeat--) for(U j=0;j<len;j++) x=read_slot[code[j]](x);
        state[i]=x;
    }
    io[3]=mask;
}

int main(void) {
    io[1]=0;
    io[2]=0;
    mask=65535;
    for(U i=0;i<32;i++)slot[i]=i<16?i:16;
    for(U i=0;i<16;i++)write_slot[i](bits[i]);
    for(U i=0;i<24;i++)state[i]=i&7;
    U a=0;
    while(!feed[a]) { batch(0,0);a++; }
    U choice=select_plan(a);
    for(U j=0;j<16;j++)batch(1,steps[choice][j]);
    // If this observation is B, it continues for 72 more batches. Otherwise the tail starts here.
    U long_spell=io[0];
    if(long_spell)for(U j=0;j<72;j++)batch(1,steps[choice][40+j]);
    for(U j=0;j<24;j++)batch(0,steps[choice][(long_spell?112:16)+j]);
    for(U i=0;i<24;i++)io[4]=state[i];
    io[7]=choice;
    return 0;
}
