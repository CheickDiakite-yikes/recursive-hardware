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

uint64_t choose(int n, int r) {
    if (r<0 || r>n || n>64 || r>8) throw invalid_argument("binomial");
    uint64_t result = 1;
    for (int i=1;i<=r;++i) result=result*(n+1-i)/i;
    return result;
}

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
    uint64_t count = 0, starts = 0, targets = 0;
    int near=0, far=0, quota=0, cutoff=0;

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
        cutoff=words[k-1].copies;
        for (int i=0; i<k; ++i) quota+=words[i].copies==cutoff;
        int eligible=0;
        for (const Word &w : words) eligible+=w.copies==cutoff;
        starts=choose(eligible,quota);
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
        if (bill<=best.first) {
            // For this shared subset all completions take all prizes
            // above the purchase cutoff and some at it. Classes 0,1,2
            // denote forced, tied and excluded in a best whole-word start.
            int forced[3]={}, tied[3]={};
            int buy=free;
            if (free) {
                const int last=top[free-1]/2;
                for (int i=0;i<num;++i) {
                    int cls=words[i].copies>cutoff ? 0 : words[i].copies==cutoff ? 1 : 2;
                    if (reward[i]>last) { ++forced[cls]; --buy; }
                    else if (reward[i]==last) ++tied[cls];
                }
            }
            auto distance_to_best_start = [&](bool closest) {
                int need=buy, kept[3]={forced[0],forced[1],forced[2]};
                for (int j=0;j<3;++j) {
                    const int cls=closest ? j : 2-j;
                    int take=min(need,tied[cls]);
                    kept[cls]+=take;
                    need-=take;
                }
                if (need!=0) throw logic_error("insufficient whole words");
                return k-kept[0]-min(quota,kept[1]);
            };
            const int a=distance_to_best_start(true), b=distance_to_best_start(false);
            if (bill<best.first) { near=a; far=b; targets=0; }
            else { near=min(near,a); far=max(far,b); }
            targets+=choose(tied[0]+tied[1]+tied[2],buy);
            best=min(best,make_pair(bill,distance));
        }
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
        cout<<c.best.first<<' '<<c.best.second<<' '<<c.count<<' '<<c.near<<' '<<c.far<<' '<<c.starts<<' '<<c.targets<<'\n';
    }
    return cin.eof() ? 0 : 1;
}
