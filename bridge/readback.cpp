#include "Vdecoder.h"
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>

std::string input(const char* name) {
    std::ifstream in(name,std::ios::binary);
    if(!in) std::exit(2);
    return {std::istreambuf_iterator<char>(in), {}};
}
int main(int argc,char** argv) {
    if (argc!=6) return 2;
    std::string bits=input(argv[1]), expect=input(argv[2]);
    std::ofstream out(argv[3],std::ios::binary);
    int pause=std::stoi(argv[4]);
    bool error_test=std::stoi(argv[5]);
    Vdecoder dut;
    auto tick=[&](){ dut.clk=0; dut.eval(); dut.clk=1; dut.eval(); };
    dut.resetn=0; dut.enable=0; dut.data=0; tick();
    dut.resetn=1;
    size_t offset=0,bubbles=0;
    for (size_t i=0;i<bits.size();++i) {
        if(pause && i%pause==0) {
            dut.enable=0; dut.data=bits[i]=='0'; tick();
            if(dut.valid) return 3;
            ++bubbles;
        }
        if(bits[i]!='0' && bits[i]!='1') return 4;
        dut.data=bits[i]=='1'; dut.enable=1; tick();
        if(dut.error && !error_test) return 5;
        if(dut.valid) {
            for (unsigned j=0;j<4;++j) {
                uint8_t ch=uint8_t(dut.payload>>(8*j));
                if(offset>=expect.size() || ch!=uint8_t(expect[offset])) {
                    std::cerr<<"wrong INIT byte "<<offset<<" at serial bit "<<i<<"\n";
                    return 6;
                }
                out.put(char(ch)); ++offset;
            }
        }
    }
    if (error_test) {
        if(!dut.error || offset) return 7;
        for (int i=0;i<48;++i) { tick(); if(!dut.error || dut.valid) return 8; }
        dut.resetn=0; tick();
        if(dut.error || dut.valid) return 9;
    } else if(offset!=expect.size() || !dut.valid) return 10;
    out.close();
    if(!out) return 11;
    std::cout<<bits.size()<<" bits "<<bubbles<<" bubbles "<<offset/4<<" words\n";
    return 0;
}
