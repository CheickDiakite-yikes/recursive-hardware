// Exact weighted portfolios, integer arithmetic. Trial inputs are replayable per cell.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;
using I=int64_t;
using U=uint64_t;
void demand(bool b){if(!b)throw runtime_error("invalid input or falsification");}
struct Corpus{
    vector<vector<int>> groups;
    vector<int> used;
    vector<I> w;
    Corpus(int q,int n):groups(q*q),w(n){}
    void add(int h,int id){if(groups[h].empty())used.push_back(h);groups[h].push_back(id);}
    void clear(){
        for(int h:used)groups[h].clear();
        used.clear();
    }
    bool useful(int h){
        vector<I> masses;
        for(int i:groups[h])masses.push_back(w[i]);
        sort(masses.begin(),masses.end());
        I s=0;
        for(I x:masses){if(s>x)return true;s+=x;}
        return false;
    }
    I price(const vector<int>& active,I p){
        I total=0;
        for(int h:active){
            I gain=-p;
            for(int j:groups[h])gain+=min(w[j],max<I>(p-w[j],0));
            total+=max<I>(gain,0);
        }
        return total;
    }
    vector<I> scores(const vector<int>& types,int cap){
        // For each chosen set of pairs, sort residual triple gains by a two-list merge.
        // Compute the entire surplus curve including both endpoint budgets.
        int n=w.size();
        vector<int> order(n);
        iota(order.begin(),order.end(),0);
        sort(order.begin(),order.end(),[&](int i,int j){return w[i]>w[j];});
        vector<I> full,half,base(n+1),out(n+1);
        vector<int> covered(n);
        for(int i=1;i<=n;i++)base[i]=base[i-1]+2*w[order[i-1]];
        demand(int(types.size())<=cap && cap<31);
        for(int mask=1;mask<(1<<types.size());mask++){
            int slots=0;
            I total=0;
            for(unsigned j=0;j<types.size();j++)if(mask&(1<<j)){
                slots++;
                for(int id:groups[types[j]])if(covered[id]!=mask){
                    covered[id]=mask;total+=w[id];
                }
            }
            if(slots>n)continue;
            full.clear();half.clear();
            for(int id:order){
                if(covered[id]==mask)half.push_back(w[id]);else full.push_back(2*w[id]);
            }
            unsigned a=0,b=0;
            for(int k=slots;k<=n;k++){
                out[k]=max(out[k],total-base[k]);
                if(k==n)break;
                if(a<full.size() && (b==half.size()||full[a]>=half[b]))total+=full[a++];
                else total+=half[b++];
            }
        }
        return out;
    }
    void trial(int id,const vector<int>& budgets,int cap){
        vector<int> active,large;
        vector<bool> seen(w.size());
        bool regular=true;
        for(int h:used)if(groups[h].size()>=3){
            if(groups[h].size()>3)regular=false;
            for(int i:groups[h]){if(seen[i])regular=false;seen[i]=true;}
            large.push_back(h);
            if(useful(h))active.push_back(h);
        }
        auto curve=scores(active,cap);
        I peak=*max_element(curve.begin(),curve.end());
        demand((peak>0)==!active.empty());
        auto sorted=w;
        sort(sorted.rbegin(),sorted.rend());
        cout<<id<<','<<regular<<','<<large.size()<<','<<active.size()<<','<<peak;
        for(int k:budgets){
            I bound=price(large,2*sorted[k-1]);
            demand(curve[k]<=bound);
            cout<<','<<curve[k]<<','<<bound;
        }
        cout<<'\n';
    }
};

int main(int argc,char**argv){
    demand(argc>=8);
    int q=stoi(argv[1]),n=stoi(argv[2]),N=stoi(argv[3]),cap=stoi(argv[6]);
    demand(q>=2 && q<=1000 && n>=3 && n<=q*q*q);
    mt19937_64 rng(stoull(argv[4]));
    U M=stoull(argv[5]);
    auto draw=[&](U m){U x;do{x=rng();}while(x<(-m)%m);return x%m;};
    vector<int> budgets;
    cout<<"trial,regular,degree3plus,surviving,max_surplus";
    for(int i=7;i<argc;i++){
        int k=stoi(argv[i]);
        demand(k>=1&&k<=n);
        budgets.push_back(k);
        cout<<",gain"<<i-7<<",upper"<<i-7;
    }
    cout<<'\n';
    Corpus data(q,n);
    vector<bool> seen(q*q*q);
    vector<int> rows(n);
    for(int t=0;t<N;t++){
        for(int i=0;i<n;i++){
            int w;
            do{w=draw(q*q*q);}while(seen[w]);
            seen[w]=true;
            rows[i]=w;
            data.w[i]=1+draw(M);
            int a=w/q,b=w%(q*q);
            data.add(a,i);
            if(b!=a)data.add(b,i);
        }
        data.trial(t,budgets,cap);
        data.clear();
        for(int w:rows)seen[w]=false;
    }
}
