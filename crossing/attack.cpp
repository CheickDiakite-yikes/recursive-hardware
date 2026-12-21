// Direct search over a binary alphabet. No exchange or graph reduction.
// Every subset, every positive weight 1..3 on present words, every tied private
// start and every budget, subject to a limit on disjoint occurrences per pair.
#include <algorithm>
#include <array>
#include <iostream>
#include <vector>
using namespace std;
int use[16][4], work[16][4096], counts[4], active[16], weights[16], m;
long long totals[9], ranked[16], cases;
void test() {
    int b[17]={}, opt[17]={}, single[17]={};
    vector<int> tops[17];
    for(int mask=0;mask<1<<m;mask++){
        int k=__builtin_popcount(mask),v=0;
        for(int i=0;i<m;i++) if(mask>>i&1)v+=3*weights[i];
        if(v>b[k]){tops[k].clear();b[k]=v;}
        if(v==b[k])tops[k].push_back(mask);
    }
    int relevant=0;
    for(int j=0;j<12;j++)for(int i=0;i<m;i++)
        if(work[active[i]][1<<j]<4)relevant|=1<<j;
    // Enumerate all nonempty proper-stamp choices, including single-use
    // substrings. For each fixed mask a full word adds its residual cost.
    for(int stamps=relevant;stamps;stamps=(stamps-1)&relevant){
        int n=__builtin_popcount(stamps);
        if(n>m)continue;
        int base=0,delta[16];
        for(int i=0;i<m;i++){
            int cost=work[active[i]][stamps];
            base+=(4-cost)*weights[i];
            delta[i]=(cost-1)*weights[i];
        }
        sort(delta,delta+m,greater<int>());
        for(int k=n;k<=m;k++){
            if(k>n)base+=delta[k-n-1];
            opt[k]=max(opt[k],base);
        }
    }
    cases++;
    for(int k=1;k<=m;k++)for(int old:tops[k]){
        totals[0]++;
        if(opt[k]<=b[k]){totals[1]++;continue;}
        int dist=m+1;
        for(int stamps=relevant;stamps;stamps=(stamps-1)&relevant){
            int n=__builtin_popcount(stamps);
            if(n>min(k,3)||n>=dist)continue;
            for(int mask=0;mask<(1<<m);mask++){
                if(__builtin_popcount(mask)+n!=k)continue;
                int d=__builtin_popcount(old&~mask);
                if(d>=dist||d>3)continue;
                int score=0;
                for(int i=0;i<m;i++)
                    score+=(mask>>i&1?3:4-work[active[i]][stamps])*weights[i];
                if(score>b[k])dist=d;
            }
        }
        if(dist>3){
            cerr<<"counterexample budget "<<k<<" start "<<old<<"\n";
            for(int i=0;i<m;i++)cerr<<active[i]<<' '<<weights[i]<<"\n";
            exit(1);
        }
        totals[1+dist]++;
    }
}
void grow(int i) {
    if(i==16){if(m)test();return;}
    grow(i+1);
    for(int j=0;j<4;j++)if(counts[j]+use[i][j]>3)return;
    for(int j=0;j<4;j++)counts[j]+=use[i][j];
    active[m++]=i;
    for(int v=1;v<=3;v++){weights[m-1]=v;grow(i+1);}
    --m;
    for(int j=0;j<4;j++)counts[j]-=use[i][j];
}
int main(){
    for(int w=0;w<16;w++){
        // Positions increase from the low bit. Count maximum disjoint pair uses.
        for(int j=0;j<4;j++)
            use[w][j]=max(int(((w>>1)&3)==j),int((w&3)==j)+int((w>>2)==j));
        for(int s=0;s<4096;s++){
            int c[]={0,1,2,3,4};
            for(int end=1;end<=4;end++){
                c[end]=c[end-1]+1;
                for(int len=2;len<=min(3,end);len++){
                    int t=((w>>(end-len))&((1<<len)-1))+(len==3?4:0);
                    if(s>>t&1)c[end]=min(c[end],1+c[end-len]);
                }
            }
            work[w][s]=c[4];
        }
    }
    grow(0);
    cout<<"{\"weighted_lists\":"<<cases<<",\"starts\":"<<totals[0]<<",\"none\":"<<totals[1]
        <<",\"one\":"<<totals[2]<<",\"two\":"<<totals[3]<<",\"three\":"<<totals[4]<<"}\n";
}
