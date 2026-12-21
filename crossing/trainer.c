// RV32I, one-byte observations. No test sequence on this machine during training.
typedef unsigned U;
#include "plans.h"
#define obs ((volatile unsigned char*)0x3000)
#define io ((volatile U*)0x10000)
static U seen[16], flips[16], prob[16], v[2][16][17], act[16][17];
static U ratio(U num,U den) {
    U out=0;
    for(int i=8;i>=0;--i)
        if(num>=(den<<i)) { num-=den<<i; out+=1u<<i; }
    return out;
}
static U times(U a,U b) {
    U ans=0;
    while(b) {
        if(b&1) ans+=a;
        b>>=1; a<<=1;
    }
    return ans;
}
int main(void) {
    io[1]=0;
    io[2]=0;
    for(U offset=0;offset<32*384;offset+=384) {
        U age=0, last=2;
        for(U t=0;t<383;t++) {
            U a=obs[offset+t];
            age=a==last?(age<7?age+1:7):0;
            last=a;
            U c=8*a+age;
            seen[c]++;
            flips[c]+=obs[offset+t+1]!=a;
        }
    }
    for(U c=0;c<16;c++) {
        U den=seen[c]+2;
        prob[c]=ratio(256*(flips[c]+1)+den/2,den);
        io[3]=prob[c];
    }
    for(U t=0;t<96;t++) for(U c=0;c<16;c++) {
        U next=c%8==7?c:c+1, flip=c<8?8:0, q[17];
        for(U j=0;j<17;j++) {
            U stay=v[t&1][next][j], change=v[t&1][flip][j];
            // Signed difference represented modulo 2^32. Weighted sum fits in U.
            q[j]=cost[c>>3][j]*256+((stay*256+times(change-stay,prob[c])+128)>>8);
        }
        for(U i=0;i<17;i++) {
            U best=q[i], j=i;
            if(i && q[i-1]+256<best) { best=q[i-1]+256; j=i-1; }
            if(i<16 && q[i+1]+256<best) { best=q[i+1]+256; j=i+1; }
            v[1-(t&1)][c][i]=best;
            act[c][i]=j;
        }
    }
    for(U c=0;c<16;c++) for(U i=0;i<17;i++) io[4]=act[c][i];
    io[7]=0;
    return 0;
}
