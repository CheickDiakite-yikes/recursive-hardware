// One cell per process. No floating-point RNG or implementation-defined distribution.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <random>
#include <set>
#include <vector>
using namespace std;
using U=uint64_t;

struct Sample {
    vector<int> count, touched, first, second, third, seen;
    int peak=0;
    Sample(int q,int n):count(q*q),first(q*q),second(q*q),third(q*q),seen(n){}
    void record(int t,int i){
        int c=++count[t];
        peak=max(peak,c);
        if(c==1){touched.push_back(t);first[t]=i;}
        if(c==2)second[t]=i;
        if(c==3)third[t]=i;
    }
    void row(int a,int b,int i){record(a,i);if(a!=b)record(b,i);}
    void report(){
        int d3=0,d4=0,overlap=0;
        for(int t:touched){
            if(count[t]==3){
                d3++;
                for(int i:{first[t],second[t],third[t]})if(seen[i]++)overlap=1;
            }
            if(count[t]>=4)d4++;
            count[t]=0;
        }
        cout<<','<<peak<<','<<d3<<','<<d4<<','<<overlap;
        touched.clear();
        fill(seen.begin(),seen.end(),0);
        peak=0;
    }
};

int main(int argc,char**argv){
    if(argc!=5)return 1;
    int q=atoi(argv[1]),n=atoi(argv[2]),N=atoi(argv[3]);
    if(q<2||q>512||n<3||n>q*q*q||N<1)return 2;
    mt19937_64 rng(strtoull(argv[4],nullptr,10));
    auto draw=[&](U m){U x;do{x=rng();}while(x<(-m)%m);return int(x%m);};
    Sample words(q,n),control(q,n);
    vector<bool> used(q*q*q);
    vector<int> rows(n);
    cout<<"trial,peak,three,four,overlap,control_peak,control_three,control_four,control_overlap\n";
    for(int trial=0;trial<N;trial++){
        for(int i=0;i<n;i++){
            int w;
            do{w=draw(q*q*q);}while(used[w]);
            used[w]=true;
            rows[i]=w;
            words.row(w/q,w%(q*q),i);
            int a=draw(q*q),b=draw(q*q);
            control.row(a,b,i);
        }
        for(int w:rows)used[w]=false;
        cout<<trial;
        words.report();
        control.report();
        cout<<'\n';
    }
}
