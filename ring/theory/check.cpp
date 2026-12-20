// Independent all-state simulation and direct, lexicographic distinguishing tests.
// No bit-set cover solver, packed guest functions or precomputed automaton tables.
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <set>
#include <vector>
using Byte=uint8_t;
using Row=std::array<Byte,256>;
using Table=std::array<Row,256>;
static unsigned rotate(unsigned v){return ((v<<1)&255)+(v>>7);}
static unsigned step(unsigned f,unsigned x,unsigned b){
    unsigned next=b;
    // View neighborhood i-1,i,i+1 as a window of a threefold repeated word.
    unsigned repeat=x*0x10101u;
    for(unsigned i=0;i<8;i++){
        unsigned w=(repeat>>(7+i))&7;
        unsigned pos=((w&1)<<2)|(w&2)|(w>>2);
        if(f & (1u<<pos))next^=1u<<i;
    }
    return next;
}
static std::vector<unsigned> reps;
static unsigned long long count=0;
static unsigned witness[8],sel[8];
static void choose(const Table &tab,unsigned need,unsigned at,unsigned k,unsigned goal){
    if(need){
        for(unsigned j=at;j+need<=reps.size();j++){
            sel[k]=reps[j];
            choose(tab,need-1,j+1,k+1,goal);
        }
        return;
    }
    // Exact equality on selected outputs. Ignore no pairs, including aliases.
    std::array<uint64_t,256> outputs{};
    for(unsigned i=0;i<256;i++)
        for(unsigned j=0;j<k;j++)outputs[i]=(outputs[i]<<8)|tab[i][sel[j]];
    std::sort(outputs.begin(),outputs.end());
    if((unsigned)(std::unique(outputs.begin(),outputs.end())-outputs.begin())==goal){
        if(!count)std::copy_n(sel,k,witness);
        ++count;
    }
}
int main(){
    Table x{},b{};
    for(unsigned s=0;s<256;s++){
        unsigned r=rotate(s);
        while(r>s)r=rotate(r);
        if(r==s)reps.push_back(s);
        for(auto &t:x)t[s]=s;
    }
    if(reps.size()!=36)return 1;
    for(unsigned d=1;d<=16;d++){
        for(unsigned i=0;i<256;i++)for(unsigned s=0;s<256;s++){
            unsigned y=step(i,x[i][s],b[i][s]);
            b[i][s]=x[i][s];x[i][s]=y;
        }
        std::set<Row> distinct(x.begin(),x.end());
        for(auto &t:x)for(unsigned s=0;s<256;s++)
            if(t[rotate(s)]!=rotate(t[s]))return 2;
        printf("%u %zu",d,distinct.size());
        if(d==4||d==13){
            count=0;
            for(unsigned k=1;k<=5;k++){
                choose(x,k,0,0,distinct.size());
                if(count){
                    printf(" %u %llu",k,count);
                    for(unsigned j=0;j<k;j++)printf(" %u",witness[j]);
                    break;
                }
            }
        }
        puts("");
    }
}
