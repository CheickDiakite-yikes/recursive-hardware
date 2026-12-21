// Independent cut-set check. A state is a subset of original word boundaries.
// No compressed operands are built. Each mask keeps bit n-1 as an end marker.
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstdint>

static void check(bool ok) { if (!ok) std::abort(); }
using I=unsigned;
#ifndef LIMIT
#define LIMIT 10
#endif
constexpr I MAXN=LIMIT;
static_assert(MAXN>=1 && MAXN<=12);
struct Record { unsigned long long states=0, sensitive=0, losses=0, budgets=0, triples=0; };
struct Trial {
    I n, head; // head external input sets are encoded in the first three bits
    I side[MAXN]={}; // later words have a blank or a single label
    I end[MAXN]={}; // maximum legal inclusive end
    I generation=0,seen[1<<MAXN]={},cache[1<<MAXN]={};
    I R=0,T=0;
    Record counts;

    bool ok(I i,I j) const {return end[i]>=j;}
    void ranges(){
        for (I i=0;i<n;++i) {
            I ext=i?(1u|side[i]):head;
            end[i]=i;
            for(I j=i+1;j<n;++j){
                ext|=side[j];
                if(__builtin_popcount(ext)>2) break;
                end[i]=j;
            }
        }
    }
    // For each original suffix, independently maximize the two statistics.
    void partitions(){
        I r[MAXN+1]={},t[MAXN+1]={};
        for(I i=n;i-- >0;)
            for(I j=i;ok(i,j);++j) {
                r[i]=std::max(r[i],j-i+r[j+1]);
                t[i]=std::max(t[i],(j-i)/2+t[j+1]);
            }
        R=r[0];T=t[0];
    }
    // Streaming construction in original endpoint coordinates.
    void left(){
        I stack[MAXN+1]={},height=0,triples=0,pairs=0;
        for(I j=0;j<n;++j){
            stack[++height]=j+1;
            while(height>=3 && ok(stack[height-3],j)){
                height-=2;
                stack[height]=j+1;
                triples++;
            }
        }
        for(I i=0;i+1<height;){
            if(ok(stack[i],stack[i+2]-1)){ ++pairs; i+=2; }
            else ++i;
        }
        check(triples==T && 2*triples+pairs==R);
    }
    // All orders. Check every terminal size and minimize the number of
    // triples among greedy runs. The mask strictly decreases on each call.
    I adversary(I mask){
        if(seen[mask]==generation) return cache[mask];
        seen[mask]=generation;
        I start=0, best=MAXN;
        for(I m=mask;m;m&=m-1){
            I two=m&(m-1),three=two&(two-1);
            if(three && ok(start,__builtin_ctz(three))){
                I clear=m^three;
                best=std::min(best,1+adversary(mask^clear));
                counts.triples++;
            }
            start=__builtin_ctz(m)+1;
        }
        if(best==MAXN){
            start=0;
            for(I m=mask;m;m&=m-1){
                I two=m&(m-1);
                if(two && ok(start,__builtin_ctz(two))){
                    I rest=adversary(mask^(m^two));
                    check(rest==0);
                    best=0;
                }
                start=__builtin_ctz(m)+1;
            }
        }
        if(best==MAXN){
            check(n-__builtin_popcount(mask)==R);
            best=0;
        }
        cache[mask]=best;
        return best;
    }
    void evaluate(){
        ++generation;
        ranges();partitions();left();
        I t=adversary((1u<<n)-1);
        check(2*t>=T && t<=T);
        bool sensitive=false;
        for(I b=1;b<n;++b){
            I optimum=std::min({2*b,b+T,R}), worst=std::min({2*b,b+t,R});
            check(4*worst>=3*optimum);
            if(worst<optimum){++counts.losses;sensitive=true;}
            counts.budgets++;
        }
        counts.states++;
        counts.sensitive+=sensitive;
    }
    void generate(I i,I names){
        if(i==n){evaluate();return;}
        for(I s=0;s<=names+1;++s){
            side[i]=s?(1u<<s):0u;
            generate(i+1,std::max(s,names));
        }
    }
};
int main(){
    puts("n,states,positive_budgets,sensitive,losses,triple_transitions");
    for(I n=1;n<=MAXN;++n){
        Trial trial{};
        trial.n=n;
        for(I head:{6u,3u,2u,1u,0u}){
            trial.head=head;
            trial.generate(1,__builtin_popcount(head>>1));
        }
        auto row=trial.counts;
        printf("%u,%llu,%llu,%llu,%llu,%llu\n",n,row.states,row.budgets,row.sensitive,row.losses,row.triples);
        fflush(stdout);
    }
}
