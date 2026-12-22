"""Offline workbench checks on manufactured examples only."""
import json
import re
import shutil
import subprocess
import unittest

from pulse.demo import render


def fake(exact=True):
    mask = 2**64 - 1
    stages = []
    for g in range(5):
        cycles = dict(static=14+g, live=14+g, software=23+g, generic=16+g)
        stages.append(dict(mask=f'{mask:016x}', test=1500-g, valid=100-g, comb=1310+g, mhz=67+g,
                           scores=[[j, 110] for j in range(g, 8)] if g < 4 else [],
                           cycles=cycles if g < 4 else None))
        mask ^= 255 << (8*g)
    # 35 selected positions, including both extremes and a common 1.
    keep = (1 << 34)-1 | (1 << 63)
    common = 1 << 54
    centers = [common | i for i in range(8)] + [common | keep, common | (1 << 63)]
    report = dict(centers=[f'{v:016x}' for v in centers], stages=stages, fork='e1'*32,
                  samples=[[f'{centers[i%10]:016x}', i%10] for i in range(1, 13)],
                  costs=dict(live=.2, static=2000, native=.0001, full_test=1500, oneshot_test=1475,
                             oneshot='0000ffff0000ffff'),
                  fault='Synthetic replay.')
    if exact:
        report['exact'] = dict(stages[0], mask=f'{keep:016x}', scores=[], cycles=None)
    return report


class TestStudio(unittest.TestCase):
    def test_untrusted_diagnostic_is_text(self):
        r = fake()
        r['fault'] = '</script><script>attack()</script>&\u2028'
        page = render(r)
        self.assertEqual(page.count('</script>'), 2)
        payload = re.search(r'id="report">(.*?)</script>', page)[1]
        self.assertNotIn('<', payload)
        self.assertEqual(json.loads(payload), r)
        self.assertEqual(render(r), page)
        self.assertNotIn('innerHTML', page)
        self.assertNotIn('src=', page)

    def test_reject_inconsistent_scores_or_mask(self):
        r = fake()
        r['stages'][0]['scores'][1][1] += 1
        with self.assertRaisesRegex(ValueError, 'winning row'):
            render(r)
        r = fake()
        r['stages'][1]['scores'].pop()
        with self.assertRaisesRegex(ValueError, 'duplicate row'):
            render(r)
        r = fake()
        r['stages'][1]['cycles']['static'] = 0
        with self.assertRaisesRegex(ValueError, 'cycle'):
            render(r)

    def test_preservation_invariant(self):
        self.assertIn('id="pad"', render(fake(False)))
        r = fake()
        r['exact']['test'] -= 1
        with self.assertRaisesRegex(ValueError, 'exact pass'):
            render(r)
        r = fake()
        r['exact']['mask'] = 'ffffffffffffffff'
        with self.assertRaisesRegex(ValueError, 'support'):
            render(r)

    @unittest.skipUnless(shutil.which('node'), 'optional JS runtime')
    def test_javascript_and_pointer_logic(self):
        # Exercise the same inline program as a browser using a small in-memory
        # element substitute. This does not test layout or native event delivery.
        setup = """
        const assert = require('node:assert/strict');
        const window = {innerWidth: 1200};
        class Item {
          constructor(){
            this.style={}; this.dataset={}; this.children=[]; this.events={};
            this.classList={toggle:()=>{},add:()=>{}};
          }
          addEventListener(k,f){ this.events[k]=f; }
          setAttribute(k,v){ this[k]=v; }
          append(x){ this.children.push(x); }
          replaceChildren(){ this.children=[]; }
          focus(){}
          getBoundingClientRect(){return {left:0,top:0,width:80,height:80};}
          setPointerCapture(){}
          click(){this.events.click({detail:0});}
        }
        const document={
          createElement:()=>new Item(),
          getElementById:key=>elements[key]
        };
        """
        checks = """
        assert.equal(keys.length,64);
        assert.equal(bars.length,10);
        assert.equal($('guess').textContent,1);
        $('advance').click();
        assert.equal(stage,1);
        assert.equal($('guess').textContent,0);
        assert.equal(keys[0]['aria-pressed'],'true');
        assert.match(keys[0]['aria-label'],/ignored/);
        steps[0].click();
        $('clear').click();
        keys[0].events.keydown({key:'ArrowDown', preventDefault(){}});
        assert.equal(cursor,8);
        keys[8].click();
        assert.equal(image,256n);
        $('clear').click();
        function strokeEvent(name,x,y) {
          pad.events[name]({clientX:x,clientY:y,pointerId:1,button:0,preventDefault(){}});
        }
        for(const n of [255n,0n]){
          strokeEvent('pointerdown',5,5);
          strokeEvent('pointermove',75,5);
          strokeEvent('pointerup',75,5);
          assert.equal(image,n);
        }
        $('reset').click();
        assert.equal(image,samples[0][0]);
        $('prev').click(); assert.equal(sample,samples.length-1);
        $('next').click(); assert.equal(sample,0);
        steps[4].click(); assert.equal($('scores').children.length,3);
        $('advance').click(); assert.equal(stage,0);
        if(data.exact){
          steps[5].click();
          assert.equal(probes.length,35);
          assert.equal($('guess').textContent,1);
          $('advance').click();
          for(let i=0;i<35;i++){
            const d=$('guess').textContent, x=image;
            $('advance').click();
            assert.notEqual(d,$('guess').textContent);
            assert.equal(x^image,bit(probes[i].i));
            assert.equal($('guess').textContent,infer(image,centers,masks[0]).digit);
            $('another').click();
          }
          assert.equal(probe,0);
          $('reset').click();
          assert.equal(probe,-1);
        }
        """
        for exact in [False, True]:
            page = render(fake(exact))
            ids = re.findall(r' id="([^"]+)"', page)
            self.assertEqual(len(ids), len(set(ids)))
            payload = re.search(r'id="report">(.*?)</script>', page)[1]
            script = page.split('<script>')[1].split('</script>')[0]
            program = (setup + 'const elements = Object.fromEntries(' + json.dumps(ids)
                       + '.map(k=>[k,new Item()])); elements.report.textContent='
                       + json.dumps(payload) + ';\n' + script + checks)
            result = subprocess.run(['node'], input=program, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
