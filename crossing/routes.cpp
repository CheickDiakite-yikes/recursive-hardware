// Exact branch point for two possible durations. Vertices are full dictionaries
// modulo grid symmetries and spare labels. Edges include waiting in place.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <set>
#include <vector>
using namespace std;
using Mask=uint32_t;
using Table=array<array<Mask,256>,3>;
using Pair=pair<int,int>;
constexpr int INF=100000000;
int n,k,features,N;
Mask all,full;
vector<int> orbit;
vector<Mask> reps;
vector<vector<int>> adj;
vector<int> price[2];

int bits(Mask x){return __builtin_popcount(x);}
int spare(Mask x){return k-bits(x);}
long long choose(int a,int b){
    long long c=1;
    for(int i=1;i<=b;i++)c=c*(a-i+1)/i;
    return c;
}

vector<Table> group(bool reduce){
    vector<Table> g;
    vector<int> p(n),q(n);
    for(int i=0;i<n;i++) p[i]=q[i]=i;
    do { do {
        for(int t=0;t<2;t++) {
            array<Mask,24> to{};
            for(int i=0;i<n;i++){
                for(int j=0;j<n;j++)to[i*n+j]=1u<<(t?q[j]*n+p[i]:p[i]*n+q[j]);
                to[k+i]=1u<<(k+t*n+p[i]);
                to[k+n+i]=1u<<(k+(1-t)*n+q[i]);
            }
            Table map{};
            for(int b=0;b<3;b++) for(int j=1;j<256;j++)
                map[b][j]=map[b][j&(j-1)]|to[b*8+__builtin_ctz(j)];
            g.push_back(map);
            if(!reduce)return g;
        }
    }while(next_permutation(q.begin(),q.end()));
    }while(next_permutation(p.begin(),p.end()));
    return g;
}

int cost(Mask x,int phase){
    int count=k;
    for(int i=0;i<k;i++)if(!(x>>i&1))
        count+=3-((x>>(k+i/n))&1)-((x>>(k+n+i%n))&1);
    return count*(phase?6:7)+(8*n-3*spare(x))*(phase?5:3);
}

template<class Fn> void neighbors(Mask x,Fn emit){
    emit(x);
    Mask absent=all^x;
    for(Mask a=x;a;a&=a-1){
        Mask y=x^(a&-a);
        if(spare(x)<2*n)emit(y);
        for(Mask b=absent;b;b&=b-1)emit(y|(b&-b));
    }
    if(spare(x)>0)for(Mask b=absent;b;b&=b-1)emit(x|(b&-b));
}

void graph(bool reduce){
    auto g=group(reduce);
    orbit.assign(all+1,-1);
    long long dictionaries=0,raw=0;
    for(Mask x=0;x<=all;x++){
        if(spare(x)<0||spare(x)>2*n)continue;
        dictionaries+=choose(2*n,spare(x));
        raw++;
        if(orbit[x]<0){
            int id=int(reps.size());
            reps.push_back(x);
            for(auto &p:g){
                Mask y=p[0][x&255]|p[1][(x>>8)&255]|p[2][x>>16];
                assert(orbit[y]<0||orbit[y]==id);
                orbit[y]=id;
            }
        }
        assert(cost(x,0)==cost(reps[orbit[x]],0)&&cost(x,1)==cost(reps[orbit[x]],1));
    }
    assert(dictionaries==choose(k+4*n,k));
    N=int(reps.size());
    adj.resize(N);
    long long edges=0;
    for(int i=0;i<N;i++){
        Mask x=reps[i];
        for(int a:{0,1})price[a].push_back(cost(x,a));
        auto &v=adj[i];
        neighbors(x,[&](Mask y){assert(orbit[y]>=0);v.push_back(orbit[y]);});
        sort(v.begin(),v.end());
        v.erase(unique(v.begin(),v.end()),v.end());
        edges+=v.size();
    }
    for(int i=0;i<N;i++)for(int j:adj[i])assert(binary_search(adj[j].begin(),adj[j].end(),i));
    cout<<"{\"dictionaries\":"<<dictionaries<<",\"masks\":"<<raw<<",\"orbits\":"<<N
        <<",\"arcs\":"<<edges<<",\"group\":"<<g.size()<<",\"choices\":[";
}

using Layer=vector<int>;
vector<Layer> prefix,back;
void fill(bool monotone){
    Layer start(N,INF);
    start[orbit[full]]=0;
    prefix.push_back(start);
    back.push_back(start);
    // Prefix charges the current state. Reverse continuation charges the successor.
    for(int t=1;t<=16;t++){
        Layer next(N,INF);
        auto &v=prefix.back();
        for(int i=0;i<N;i++){
            int a=v[i];
            for(int j:adj[i]){
                if(monotone&&bits(reps[i]&full)>bits(reps[j]&full))continue;
                a=min(a,v[j]+1);
            }
            next[i]=min(INF,a+price[1][i]);
        }
        prefix.push_back(std::move(next));
    }
    for(int t=1;t<=96;t++){
        Layer next(N,INF),bill(N);
        for(int i=0;i<N;i++)bill[i]=back.back()[i]+price[t>24][i];
        for(int i=0;i<N;i++){
            int a=bill[i];
            for(int j:adj[i])a=min(a,bill[j]+1);
            next[i]=min(a,INF);
        }
        back.push_back(std::move(next));
    }
}

void witness(Mask x,int length,bool forward,bool monotone=false){
    vector<Mask> path{x};
    for(int t=length;t>0;--t){
        Mask pick=all+1;
        int i=orbit[x];
        neighbors(x,[&](Mask y){
            int j=orbit[y],step=(x!=y);
            bool ok=forward?prefix[t][i]==step+prefix[t-1][j]+price[1][i]:
                             back[t][i]==step+back[t-1][j]+price[t>24][j];
            if(ok&&(!monotone||bits(x&full)<=bits(y&full)))pick=min(pick,y);
        });
        assert(pick<=all);
        path.push_back(x=pick);
    }
    assert(x==full);
    if(forward)reverse(path.begin(),path.end());
    cout<<"[";
    for(int i=1;i<=length;i++)cout<<(i==1?"":",")<<path[i];
    cout<<"]";
}
int main(int argc,char **argv){
    if(argc<3||argc>4)return 2;
    bool monotone=argc==4;
    n=atoi(argv[1]);
    if(n<2||n>4||(n==4&&!atoi(argv[2])))return 2;
    k=n*n; features=k+2*n; full=(1u<<k)-1; all=(1u<<features)-1;
    graph(atoi(argv[2]));
    fill(monotone);
    map<Pair,int> frontier;
    map<Pair,Mask> distances;
    for(int i=0;i<N;i++){
        int p=prefix[16][i];
        assert(p<INF&&back[24][i]<INF);
        Pair key(p+back[24][i],p+back[96][i]);
        frontier.emplace(key,i);
        distances[key]|=1u<<(k-bits(reps[i]&full));
    }
    int best=INF;
    for(auto &entry:frontier){
        Pair pair=entry.first;
        if(pair.second>=best)continue;
        if(best!=INF)cout<<",";
        best=pair.second;
        int id=entry.second;
        cout<<"{\"cost\":["<<pair.first<<","<<best<<"],\"first\":"<<prefix[16][id]
            <<",\"distance_mask\":"<<distances[pair]<<",\"prefix\":";
        witness(reps[id],16,true,monotone);
        set<array<int,4>> endings;
        for(int cur=0;cur<N;cur++){
            int prior=prefix[16][cur];
            if(pair.first!=prior+back[24][cur]||pair.second!=prior+back[96][cur])continue;
            for(int last:adj[cur]){
                int from=k-bits(reps[last]&full),to=k-bits(reps[cur]&full);
                if(monotone&&from>to)continue;
                if(prior==prefix[15][last]+(last!=cur)+price[1][cur])
                    endings.insert({from,to,price[1][last],price[1][cur]});
            }
        }
        cout<<",\"endings\":[";
        bool first=true;
        for(auto x:endings){
            if(!first)cout<<",";
            cout<<"["<<x[0]<<","<<x[1]<<","<<x[2]<<","<<x[3]<<"]";
            first=false;
        }
        cout<<"]";
        cout<<",\"short\":";witness(reps[id],24,false);
        cout<<",\"long\":";witness(reps[id],96,false);
        cout<<"}";
    }
    cout<<"]}\n";
}
