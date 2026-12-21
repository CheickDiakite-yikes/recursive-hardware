// Host certifies that no adjacent pair occurs in two distinct input words.
// Each whole word dominates its own subpairs. Same packed input, no sorted list.
typedef unsigned U;
int main(void) {
    volatile U *io = (volatile U *)0x10000;
    const U *words = (const U *)0x3010, *w = (const U *)0x5000;
    U n = *(const volatile U *)0x3000;
    if (n < 3 || n > 15) { io[7] = ~0u; for (;;) {} }
    U a=0,b=0,c=0,i=0,j=0,k=0;
    for (U t=0; t<n; t++) {
        U d = (words[t] >> 31) ? w[t] : w[t] + w[t];
        if (d>a) { c=b; k=j; b=a; j=i; a=d; i=t; }
        else if (d>b) { c=b; k=j; b=d; j=t; }
        else if (d>c) { c=d; k=t; }
    }
    U u;
    if (i>j) { u=i; i=j; j=u; }
    if (j>k) { u=j; j=k; k=u; }
    if (i>j) { u=i; i=j; j=u; }
#define SEND(t) do { U x=words[t]; io[3]=(x>>31)?x&0xfffff:x|(1u<<30); io[4]=(x>>31)?w[t]:w[t]+w[t]; } while(0)
    SEND(i); SEND(j); SEND(k);
    io[7]=a+b+c;
    for (;;) {}
}
