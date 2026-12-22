"""Boundary cases for the packed arithmetic and synthetic split trace."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from edgepulse import race


def tiny_trace():
    """Use all zero examples so every class, layer and service response ties."""
    args = (0,)*10, [[(0, 0)]]*4, [[(0, 1)]]*4
    tape, calls = race.expected(*args)
    codes = [(k << 25) | 0xab for k in range(3)]
    firmware = struct.pack('<3I', *codes)
    text = ['M 7', 'E 1 1 9 3 0', 'Z 10 3 0 0 1 3 0']
    for mode in (0, 1, 4):
        text.append('M '+str(mode))
        t, seen, retired = 10, 0, 0
        for tag, value, count in tape:
            while seen < count:
                k, d, result = calls[seen]
                text.append(f'R {t} {t+3} {4*k} {codes[k]} {d&0xffffffff} {d>>32} {result} 0')
                seen += 1
                retired += 1
                t += 5
            retired += 1
            t += 5
            text.append(f'E {tag} {value} {t} {retired} {seen}')
            t += 1
        text.append(f'Z {t-10} {retired} {seen} 2 {len(tape)} {retired} 0')
    return '\n'.join(text), firmware, args


class RaceTest(unittest.TestCase):
    def test_probe_signature(self):
        def signatures(d):
            return {tuple(z >> 24 for _, _, z in race.custom('split', d, m, True))
                    for m in range(256)}
        self.assertEqual(len(signatures(race.PROBE)), 256)
        self.assertEqual(len(signatures(1)), 25)
        self.assertEqual(len({sum(pair) for pair in signatures(1)}), 9)

    def test_faults(self):
        text, fw, args = tiny_trace()
        result = race.audit(text, fw, *args)
        self.assertEqual(result['masks'], [1, 3, 7, 15])
        lines = text.splitlines()
        for field in (2, 3, 4, 5, 6, 7, 8):
            changed = lines.copy()
            i = next(i for i, line in enumerate(lines) if line.startswith('R ') and
                     int(line.split()[5]) == race.PROBE & 0xffffffff)
            record = changed[i].split()
            record[field] = str(int(record[field]) ^ 1)
            changed[i] = ' '.join(record)
            with self.assertRaises(ValueError):
                race.audit('\n'.join(changed), fw, *args)
        for changed in (text.replace('E 5 1 ', 'E 5 2 ', 1),
                        text.replace('E 4 1 ', 'E 4 0 ', 1),
                        text.replace('M 4', 'M 3')):
            with self.assertRaises(ValueError):
                race.audit(changed, fw, *args)

    @unittest.skipUnless(shutil.which('cc'), 'C compiler required')
    def test_compiled_lane_arithmetic(self):
        # Test the actual C helper with stand-in PCPI values. Give neighboring
        # lanes opposite extremes to expose any carry or borrow between lanes.
        src = Path('edgepulse/race.c').read_text()
        helpers = src[src.index('typedef struct { U x, y; } Banks;'):src.index('INLINE void service(')]
        header = """
        typedef unsigned U;
        #define INLINE static inline
        typedef struct { U lo, hi; } Bits;
        static struct { Bits center[10]; } data;
        #define job (&data)
        static U bank[10][2];
        static U op0(U a,U b) { return bank[a < 10 ? a : 0][0]; }
        static U op1(U a,U b) { return bank[a < 10 ? a : 0][1]; }
        """
        harness = """
        int main(void) {
            U row[3] = {0,0,4};
            for(U j=0;j<10;++j) {
                job->center[j].lo=j;
                bank[j][0]=140u<<24;
            }
            for(U label=3;label<=5;label+=2)
            for(int delta=-35;delta<=35;++delta)
            for(U a=0;a<=32;++a)
            for(U b=0;b<=32;++b){
                bank[label==3?5:3][0]=140u<<24;
                bank[label==3?5:3][1]=0;
                bank[4][0]=60u<<24;
                bank[label][0]=(U)(60+delta)<<24;
                bank[4][1]=bank[label][1]=0;
                U expected[2]={0,0};
                for(U k=0;k<8;++k) {
                    U u=k%3==0 ? a : k%3==1 ? (32-(a&1)) : (a&1);
                    U v=k%3==0 ? b : k%3==1 ? (b&1) : (32-(b&1));
                    U shift=(k%4)*6;
                    bank[4][k/4] |= u<<shift;
                    bank[label][k/4] |= v<<shift;
                    if((int)u+(label<4) <= delta+(int)v) expected[k/4] |= 32u<<shift;
                }
                Banks live={required(0),required(0)};
                Banks out=correct(row,live);
                if(out.x!=expected[0] || out.y!=expected[1]) return 1;
            }
            U weights[8]={18,10,14,16,16,18,14,10};
            for(U installed=0;installed<256;++installed){
                bank[0][0]=30u<<24;
                bank[0][1]=0;
                for(U k=0;k<8;++k)
                    if(installed>>k&1) bank[0][k/4]+=weights[k]<<24;
                for(U wanted=0;wanted<256;++wanted)
                    if((probe_failed(wanted)==0)!=(wanted==installed)) return 2;
            }
            return 0;
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'lanes'
            subprocess.run(['cc', '-std=c11', '-O2', '-x', 'c', '-', '-o', exe],
                           input=header+helpers+harness, text=True, check=True, timeout=20)
            subprocess.run([exe], check=True, timeout=5)
