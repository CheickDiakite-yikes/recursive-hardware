// Independent unpruned oracle, scalar cells, all 256 starts.
// Deliberately independent from both the compression and guest leaf compiler.
#include <stdint.h>
static uint8_t lookup[256][256];
void initialize(void) {
    for (int f=0;f<256;f++) for(int x=0;x<256;x++){
        unsigned w=0;
        for (int j=0;j<8;j++){
            unsigned a=(x>>(j?j-1:7))%2;
            unsigned b=(x>>j)%2;
            unsigned c=(x>>(j==7?0:j+1))%2;
            if(f & (1<<(4*a+2*b+c)))w|=1<<j;
        }
        lookup[f][x]=w;
    }
}
void forecast(const uint8_t *prefix,int n,int depth,uint8_t *words){
    for(int r=0;r<256;r++){
        for(int s=0;s<256;s++){
            uint8_t x=s,b=0;
            for(int k=0;k<depth;k++){
                for(int i=0;i<=n;i++){
                    int id=i==n?r:prefix[i];
                    uint8_t t=b^lookup[id][x];
                    b=x;x=t;
                }
            }
            *words++=x;
        }
    }
}
