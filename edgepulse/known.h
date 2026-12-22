// k layers requested. Probe a = mask | 0xff00 and b = 1.
// Expected score = (k+9) + k*(k+7). Use the eight-bit count ROM
// and nine constants to avoid software multiplication on RV32I.
INLINE U probe_failed(U mask) {
    static const unsigned char expected[9]={9,18,29,42,57,74,93,114,137};
    U want=expected[bits[mask]];
    U mismatches=0;
    for(U t=0;t<REPEAT;t++)
        mismatches+=((op0(mask|0xff00u,1)>>24)!=want);
    return mismatches>REPEAT/2;
}
