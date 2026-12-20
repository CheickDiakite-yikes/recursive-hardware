// All rule pairs and starts. Stop only on complete coverage or a repeated
// boundary state. The two-step transformation is invertible, hence a
// trajectory from (x,0) repeats within 65536 steps.
#include <cstdio>
#include <cstdint>
#include <array>
using std::array;
int main(){
    uint8_t apply[256][256]={},seen[256]={};
    for(unsigned x=0;x<256;x++)for(unsigned i=0;i<8;i++){
        unsigned bits=x|x<<8;
        unsigned j=4*((bits>>((i+7)&7))&1)+2*((bits>>i)&1)+((bits>>(i+1))&1);
        seen[x]|=1u<<j;
        for(unsigned f=0;f<256;f++)
            if((f>>j)&1)apply[f][x]|=1<<i;
    }
    for(unsigned f=0;f<256;f++)for(unsigned g=0;g<256;g++){
        array<uint8_t,256> x,b{};
        for(int i=0;i<256;i++)x[i]=i;
        bool active[256];
        for(int i=0;i<256;i++)active[i]=true;
        unsigned n=256,m=0,last=0;
        unsigned early[4]={};
        for(int t=1;t<=65536 && n && m!=255;t++){
            for(unsigned i=0;i<256;i++)if(active[i]){
                b[i]^=apply[f][x[i]];
                unsigned extra=seen[b[i]] & (~m);
                m|=extra;
                if(extra)last=t;
                x[i]^=apply[g][b[i]];
                if(i==x[i] && b[i]==0){active[i]=false;n--;}
            }
            if(t<=4)early[t-1]=m;
        }
        if(n && m!=255)return 1;
        for(int t=0;t<4;t++)if(!early[t])early[t]=m;
        printf("%u %u %u %u %u %u %u %u\n",f,g,early[0],early[1],early[2],early[3],m,last);
    }
}
