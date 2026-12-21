// Exact four-slot oracle for a batch of blocks of up to 64 natural four-byte words.
// Bit j indexes an occurrence, so popcount is a weighted sum with no rounding.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <string>
#include <utility>
#include <vector>

using Bits = std::uint64_t;
using std::string;
struct Stamp {
    string s;
    Bits left = 0, middle = 0, right = 0, triple = 0;
    int support = 0;
};

struct Solver {
    int best = 1000;
    std::vector<std::pair<string, Bits>> words;
    std::vector<Stamp> shared;
    std::vector<string> answer, picked;
    int n = 0;
    explicit Solver(const string& row) {
        if (row.empty() || row.size()%8 || row.size()>64*8) std::exit(2);
        std::map<string,Bits> counts;
        for (size_t i=0; i<row.size(); i+=8) {
            counts[row.substr(i,8)] |= Bits(1) << n++;
        }
        std::map<string,Stamp> proper;
        for (auto& [w,m] : counts) {
            words.emplace_back(w,m);
            std::map<string,int> unique;
            for (int k:{4,6}) for (int i=0; i+k<=8; i+=2) {
                auto s = w.substr(i,k);
                Stamp& a=proper[s];
                if (!unique[s]++) ++a.support;
                a.s=s;
                if (k==6) a.triple |= m;
                else if (i==0) a.left |= m;
                else if (i==2) a.middle |= m;
                else a.right |= m;
            }
        }
        for (auto& [s,a] : proper) if(a.support>=2) shared.push_back(a);
    }
    static int size(Bits x) { return __builtin_popcountll(x); }
    void search(size_t first, Bits left, Bits middle, Bits right, Bits triple) {
        // First unit saved by any pair or triple. Second by two ends or a triple.
        Bits any = left|middle|right|triple, two = (left&right)|triple;
        int cost = 4*n-size(any)-size(two);
        int free = std::min<int>(4-picked.size(),words.size());
        std::array<std::pair<int,int>,5> top{};
        if (free) for (size_t i=0;i<words.size();++i) {
            Bits m = words[i].second;
            int gain = 3*size(m)-size(m&any)-size(m&two);
            int j = free;
            while (j && top[j-1].first<gain) {
                top[j]=top[j-1];
                --j;
            }
            top[j]={gain,int(i)};
        }
        for (int i=0;i<free;++i) cost-=top[i].first;
        if(cost<best) {
            best=cost;
            answer=picked;
            for(int i=0;i<free;++i) answer.push_back(words[top[i].second].first);
        }
        if (picked.size()==4 || best==n) return;
        for(size_t i=first;i<shared.size();++i) {
            const auto& a=shared[i];
            picked.push_back(a.s);
            search(i+1,left|a.left,middle|a.middle,right|a.right,triple|a.triple);
            picked.pop_back();
        }
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    string row;
    while(std::cin >> row) {
        Solver solver(row);
        solver.search(0,0,0,0,0);
        std::cout << solver.best;
        for(auto& s:solver.answer) std::cout << ' ' << s;
        std::cout << '\n';
    }
    return std::cin.eof() && std::cout ? 0:1;
}
