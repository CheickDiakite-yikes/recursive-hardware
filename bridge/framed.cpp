#include "Vstager.h"
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>

// Input records contain one frame, one space and a byte-exact expected sequence.
int main(int argc,char** argv) {
    if(argc!=4) return 2;
    std::ifstream in(argv[1]);
    if(!in) return 3;
    int pause=std::stoi(argv[2]);
    bool reject=std::stoi(argv[3]);
    Vstager dut;
    auto tick=[&](){dut.clk=0;dut.eval();dut.clk=1;dut.eval();};
    std::string bits,hex;
    unsigned frames=0,nbits=0,words=0,stalls=0;
    while(in>>bits>>hex) {
        ++frames;
        dut.resetn=0; dut.enable=0; dut.data=0; tick();
        if(dut.valid || dut.error) return 4;
        dut.resetn=1;
        size_t pos=0;
        for(size_t i=0;i<bits.size();++i) {
            if(pause && i%pause==0) {
                dut.enable=0;dut.data=bits[i]=='0';tick();
                if(dut.valid) return 5;
                ++stalls;
            }
            if(bits[i]!='0' && bits[i]!='1') return 6;
            dut.enable=1; dut.data=bits[i]=='1'; tick(); ++nbits;
            if(dut.error && !reject) return 7;
            if(dut.valid) {
                if(reject || pos+8>hex.size()) return 8;
                ++words;
                for(unsigned j=0;j<4;++j,pos+=2) {
                    if(uint8_t(dut.payload>>(8*j))!=std::stoul(hex.substr(pos,2),nullptr,16)) {
                        std::cerr<<"wrong byte "<<pos/2<<" in frame "<<frames<<"\n";
                        return 9;
                    }
                }
            }
        }
        if(reject) {
            if(!dut.error || pos) return 10;
            for(int i=0;i<64;++i){tick();if(!dut.error || dut.valid) return 11;}
        } else if(!dut.valid || pos!=hex.size()) return 12;
    }
    if(!in.eof() || !frames) return 13;
    std::cout<<frames<<" "<<nbits<<" "<<words<<" "<<stalls<<"\n";
    return 0;
}
