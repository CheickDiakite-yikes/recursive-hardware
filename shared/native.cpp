#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <utility>
using namespace std;
using Entry=pair<uint32_t,uint32_t>;
using Result=array<Entry,3>;

__attribute__((noinline)) unsigned select_three(const Entry *words,unsigned n,Result& out) {
    unsigned a=0,b=0,c=0,x=0,y=0,z=0;
    for(unsigned i=0;i<n;i++) {
        unsigned w=words[i].second;
        if(w>x){c=b;b=a;a=i;z=y;y=x;x=w;}
        else if(w>y){c=b;b=i;z=y;y=w;}
        else if(w>z){c=i;z=w;}
    }
    if(a>b)swap(a,b);
    if(b>c)swap(b,c);
    if(a>b)swap(a,b);
    out={words[a],words[b],words[c]};
    return x+y+z;
}
__attribute__((noinline)) unsigned empty_loop(const Entry* words,unsigned,Result& out){
    asm volatile(""::"r"(words),"r"(&out):"memory");
    return 1;
}

int main(int argc,char** argv){
    if(argc!=13)return 1;
    Entry words[6];
    for(int i=0;i<6;i++)words[i]={strtoul(argv[1+2*i],nullptr,10),strtoul(argv[2+2*i],nullptr,10)};
    Result out;
    auto expected=select_three(words,6,out);
    printf("%u",expected);
    for(auto e:out)printf(" %u %u",e.first,e.second);
    puts("");
    auto trial=[&](auto f,int n,unsigned target){
        uint64_t sum=0;
        auto t=chrono::steady_clock::now();
        for(int i=0;i<n;i++){
            asm volatile(""::"r"(words):"memory");
            sum+=f(words,6,out);
            asm volatile(""::"r"(&out):"memory");
        }
        auto delta=chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-t).count();
        if(sum!=uint64_t(target)*n)abort();
        return (long long)delta;
    };
    trial(select_three,10000,expected);
    for(int i=0;i<21;i++){
        long long a,b;
        if(i%2){a=trial(select_three,500000,expected);b=trial(empty_loop,500000,1);}
        else{b=trial(empty_loop,500000,1);a=trial(select_three,500000,expected);}
        printf("%d %lld %lld\n",i,a,b);
    }
}
