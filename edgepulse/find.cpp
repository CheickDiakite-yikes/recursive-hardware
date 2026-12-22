// Search for four full-score queries for an eight-layer selector.
// Verification is independent (probes.py and test_edge_signature_rtl.py).
// Two masks collide on a query when their difference, viewed as a vector
// in {-1,0,1}^8, has dot product zero with its eight layer counts.
// It suffices to check one sign from each nonzero pair: 3280 bits.
#include <array>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>

struct Probe {
    uint64_t word;
    std::array<uint64_t,52> collisions{};
    bool compatible(const Probe &b) const {
        for(size_t i=0;i<collisions.size();++i)
            if(collisions[i]&b.collisions[i]) return false;
        return true;
    }
    explicit Probe(uint64_t d): word(d) {
        int sums[6561]={}, n=1;
        for(int k=0;k<8;++k){
            int e=0;
            for(int i=0;i<32;++i) e+=((d>>i)^(d>>(32+(i^k))))&1;
            // Extend every difference vector with either sign. Mark those
            // with positive last nonzero coordinate, including byte wraps.
            for(int i=0;i<n;++i){
                sums[n+i]=sums[i]+e;
                sums[n*2+i]=sums[i]-e;
                if(sums[n+i]%256==0){
                    int j=(n-1)/2+i;
                    collisions[j/64] |= uint64_t(1)<<(j%64);
                }
            }
            n*=3;
        }
    }
};

int main(){
    std::mt19937_64 generator(917);
    std::vector<Probe> prior;
    // A clique of size four has all six pairs separating the masks.
    for(int n=0;n<25000;++n){
        Probe x(generator());
        std::vector<int> neighbors;
        for(int i=0;i<n;++i) if(prior[i].compatible(x)){
            std::vector<int> triangles;
            for(int j:neighbors) if(prior[i].compatible(prior[j])){
                for(int k:triangles) if(prior[j].compatible(prior[k])){
                    std::printf("%d %d %d %d\n",n,i,j,k);
                    for(uint64_t w:{x.word,prior[i].word,prior[j].word,prior[k].word})
                        std::printf("%016llx\n",static_cast<unsigned long long>(w));
                    return 0;
                }
                triangles.push_back(j);
            }
            neighbors.push_back(i);
        }
        prior.push_back(x);
    }
    return 1;
}
