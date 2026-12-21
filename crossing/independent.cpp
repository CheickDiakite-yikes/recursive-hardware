// Second solver. Generate sorted rows, leave transposes distinct, and replace
// swap edges with incidence at a common 15-stamp subdictionary.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace std;
using U=unsigned;
using Grid=array<U,4>;
constexpr int INF=10000000;
struct State{U id,dist;int a,b; vector<int> smaller;};
vector<State> states;
vector<int> names(1<<24,-1);
int halves=0;

U encode(Grid g,U cols){
    sort(g.begin(),g.end());
    for(U row:g)cols=32*cols+row;
    return cols;
}
U key(U v){return encode({v&31,(v>>5)&31,(v>>10)&31,(v>>15)&31},v>>20);}

int parse(string word,const vector<string>& box){
    // Literal independent check of every cut of this four-character job.
    int best=4;
    for(int cuts=0;cuts<7;cuts++){
        int begin=0,used=0;
        for(int p=1;p<=4;p++)if(p==4||(cuts>>(p-1)&1)){
            if(p>begin+1&&find(box.begin(),box.end(),word.substr(begin,p-begin))==box.end()){
                used=4;break;
            }
            used++;begin=p;
        }
        best=min(best,used);
    }
    return best;
}
string spare(int j){
    string w;
    for(int k=0;k<4;k++)w+=char(1+4*j+k);
    return w;
}
void record(Grid g,U col,int count){
    U v=encode(g,col);
    if(names[v]>=0)return;
    int id=count==15?halves++:int(states.size());
    Grid permutation{0,1,2,3};
    do{
        U t[32]={};
        for(U i=0;i<32;i++){
            t[i]=i&16;
            for(U j=0;j<4;j++)if(i>>j&1)t[i]|=1u<<permutation[j];
        }
        U code=encode({t[g[0]],t[g[1]],t[g[2]],t[g[3]]},t[col]);
        assert(names[code]==-1||names[code]==id);
        names[code]=id;
    }while(next_permutation(permutation.begin(),permutation.end()));
    if(count==15)return;
    vector<string> a={"AB","CD","EF","GH"},b={"IJ","KL","MN","OP"},box;
    U missing=16;
    for(int i=0;i<4;i++){
        if(g[i]&16)box.push_back(a[i]);
        if(col>>i&1)box.push_back(b[i]);
        for(int j=0;j<4;j++)if(g[i]>>j&1){box.push_back(a[i]+b[j]);missing--;}
    }
    for(int j=0;box.size()<16;) {
        box.push_back(spare(j));
        j++;
    }
    int grid=0,extras=0;
    for(auto i:a)for(auto j:b)grid+=parse(i+j,box);
    for(int j=0;j<8;j++)extras+=parse(spare(j),box);
    states.push_back({v,missing,7*grid+3*extras,6*grid+5*extras,{}});
}

void enumerate(int count){
    for(U i=0;i<32;i++)for(U j=i;j<32;j++)for(U h=j;h<32;h++)for(U t=h;t<32;t++)
        for(U c=0;c<16;c++){
            Grid g{i,j,h,t};
            int spares=count-__builtin_popcount(encode(g,c));
            if(spares>=0&&spares<=8)record(g,c,count);
        }
}

vector<int> transition(const vector<int>& previous,bool phase,bool backwards){
    vector<int> low(halves,INF),next(previous);
    for(size_t i=0;i<states.size();i++){
        auto &s=states[i];
        if(backwards)next[i]+=phase?s.b:s.a;
        for(int index:s.smaller)low[index]=min(low[index],next[i]);
    }
    for(size_t i=0;i<states.size();i++){
        auto &s=states[i];
        for(int index:s.smaller)next[i]=min(next[i],low[index]+1);
        if(!backwards)next[i]+=phase?s.b:s.a;
    }
    return next;
}

int main(){
    // Keep separate 15/16-slot indices because the same grid can own a different number of spares.
    enumerate(16);
    fill(names.begin(),names.end(),-1);
    enumerate(15);
    vector<int> init(states.size(),INF);
    for(size_t i=0;i<states.size();i++){
        auto &s=states[i];
        if(!s.dist)init[i]=0;
        if(__builtin_popcount(s.id)<16)s.smaller.push_back(names[s.id]);
        for(U j=0;j<24;j++)if(s.id>>j&1)s.smaller.push_back(names[key(s.id^(1u<<j))]);
        for(int index:s.smaller)assert(index>=0&&index<halves);
    }
    auto start=init,shorter=init;
    for(int t=0;t<15;t++)start=transition(start,true,false);
    auto previous=start;
    start=transition(start,true,false);
    vector<vector<int>> parents(halves);
    for(size_t i=0;i<states.size();i++)for(int h:states[i].smaller)parents[h].push_back(i);
    for(int t=0;t<24;t++)shorter=transition(shorter,false,true);
    auto longer=shorter;
    for(int t=0;t<72;t++)longer=transition(longer,true,true);
    // For each exact short price, retain all terminal distances tied for the best long price.
    map<int,pair<int,U>> records;
    for(size_t i=0;i<states.size();i++){
        auto &r=records[start[i]+shorter[i]];
        int value=start[i]+longer[i];
        if(!r.first||value<r.first)r={value,0};
        if(r.first==value)r.second|=1u<<states[i].dist;
    }
    cout<<states.size()<<" "<<halves<<"\n";
    int limit=INF;
    for(auto &p:records)if(p.second.first<limit){
        limit=p.second.first;
        cout<<p.first<<" "<<limit<<" "<<p.second.second;
        set<array<unsigned,4>> last;
        for(size_t i=0;i<states.size();i++){
            if(start[i]+shorter[i]!=p.first||start[i]+longer[i]!=limit)continue;
            const auto &s=states[i];
            for(int face:s.smaller)for(unsigned j:parents[face]){
                const auto &r=states[j];
                if(previous[j]+(i!=j)+s.b==start[i])
                    last.insert({r.dist,s.dist,unsigned(r.b),unsigned(s.b)});
            }
        }
        for(auto signature:last)for(int v:signature)cout<<" "<<v;
        cout<<"\n";
    }
}
