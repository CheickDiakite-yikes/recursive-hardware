// Independent full enumeration. Input is n, k and n four-byte words in hex.
// For each subset of shared pieces try all eight cuts locally, then keep
// the best k-s whole words. No branch-and-bound or imported project code.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using namespace std;
using Mask = uint64_t;

struct Word {
    int copies = 0;
    vector<pair<int,Mask>> prices;
    int prize(Mask picked) const {
        for (const auto &[price, need] : prices)
            if ((picked & need) == need) return price;
        throw logic_error("missing literal parsing");
    }
};

struct Census {
    int n, k, num;
    vector<Word> words;
    vector<vector<int>> affected;
    array<int,64> reward{};
    pair<int,int> best;
    uint64_t count = 0;

    void read(int size, int slots) {
        if (size < 1 || size>64 || slots < 1 || slots > 8) throw invalid_argument("size");
        n=size;
        map<string,int> freq;
        for (int i=0; i<n; ++i) {
            string w;
            if (!(cin>>w) || w.size()!=8) throw invalid_argument("word");
            ++freq[w];
        }
        map<string,set<string>> owners;
        vector<pair<int,string>> order;
        for (const auto &[w,f] : freq) {
            order.emplace_back(-f,w);
            for (int a=0; a<3; ++a)
                for (int b=a+2; b<=4; ++b) owners[w.substr(2*a,2*(b-a))].insert(w);
        }
        sort(order.begin(),order.end());
        num=int(order.size());
        k=min(slots,num);
        map<string,int> bits;
        for (const auto &[piece,group] : owners)
            if (group.size()>1) {
                if (bits.size()>=63) throw length_error("too many shared pieces");
                int j=int(bits.size());
                bits.emplace(piece,j);
                affected.emplace_back();
                for (int i=0;i<num;++i) if (group.count(order[i].second))
                    affected.back().push_back(i);
            }
        for (int i=0;i<num;++i) {
            Word x;
            x.copies=-order[i].first;
            for (int cuts=0; cuts<8; ++cuts) {
                Mask needs=0;
                int a=0, length=0;
                bool legal=true;
                for (int end=1;end<=4;++end) {
                    if (end<4 && !(cuts & (1<<(end-1)))) continue;
                    if (end-a>1) {
                        auto it=bits.find(order[i].second.substr(2*a,2*(end-a)));
                        if (it==bits.end()) { legal=false; break; }
                        needs |= Mask(1)<<it->second;
                    }
                    ++length;
                    a=end;
                }
                if (legal) x.prices.emplace_back((length-1)*x.copies,needs);
            }
            sort(x.prices.begin(),x.prices.end());
            words.push_back(x);
            reward[i]=x.prize(0);
        }
        best={4*n+1,k+1};
    }

    void visit(int next, int free, Mask picked, int price) {
        ++count;
        // Higher reward first. The low bit resolves ties in favor of
        // a retained old stamp. Zero means no whole word purchased.
        int top[9]={};
        if (free) {
            for (int i=0;i<num;++i) {
                int val=2*reward[i]+(i<k);
                if (val<=top[free-1]) continue;
                int pos=free-1;
                while (pos>0 && val>top[pos-1]) {
                    top[pos]=top[pos-1];
                    --pos;
                }
                top[pos]=val;
            }
        }
        int bill=price, distance=k;
        for (int i=0;i<free;++i) {
            bill-=top[i]/2;
            distance-=top[i]&1;
        }
        best=min(best,make_pair(bill,distance));
        if (!free) return;
        for (int j=next;j<int(affected.size());++j) {
            Mask extended=picked | (Mask(1)<<j);
            int current=price;
            for (int i : affected[j]) {
                current-=reward[i];
                reward[i]=words[i].prize(extended);
                current+=reward[i];
            }
            visit(j+1,free-1,extended,current);
            for (int i : affected[j]) reward[i]=words[i].prize(picked);
        }
    }
};

int main() {
    ios::sync_with_stdio(false);
    int n,k;
    while (cin>>n>>k) {
        Census c;
        c.read(n,k);
        c.visit(0,c.k,0,4*n);
        cout<<c.best.first<<' '<<c.best.second<<' '<<c.count<<'\n';
    }
    return cin.eof() ? 0 : 1;
}
