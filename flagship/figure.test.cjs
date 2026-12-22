// Optional local integration test. Reads only the offline artifact and its numerical source.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const data = require('./service.json').cases;
(async function test() {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const p=await browser.newPage({offline:true});
    const errors=[];
    p.on('pageerror', e=>errors.push(e.message));
    p.on('request', r=>{ if(!r.url().startsWith('file:')) errors.push(r.url()) });
    await p.goto(pathToFileURL(__dirname+'/figure.html').href);
    let count=0;
    for(const width of [320,375,768,1280]){
      await p.setViewportSize({width,height:870});
      await p.selectOption('#case','optical');
      await p.selectOption('#start','cold');
      await p.selectOption('#seed','7');
      await p.click('#clear');
      if(process.env.PREVIEW_DIR)await p.screenshot({path:process.env.PREVIEW_DIR+'/figure-'+width+'.png',fullPage:true});
      const details=p.locator('details');
      for(const d of await details.all())if(!await d.evaluate(e=>e.open))await d.locator('summary').click();
      const verify=async (obs,n,batches)=>{
        const got=await p.locator('tbody tr').evaluateAll(rr=>rr.map(row=>[row.dataset.id,row.lastChild.textContent]));
        const expect=Object.entries(obs.totals_s).map(([k,v])=>[k,v+n.reduce((a,b,i)=>a+b*batches[k][i],0)/25000000]).sort((a,b)=>a[1]-b[1]);
        assert.deepEqual(got,expect.map(([k,v])=>[k,v.toFixed(4)]));
        const title=await p.locator('#headline').innerText();
        assert.ok(title.includes(expect[0][0]==='continuous'?'original':'programmable'));
        assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
        count++;
      };
      for(const [name,d] of Object.entries(data)){
        await p.selectOption('#case',name);
        for(const l of d.layouts){
          await p.selectOption('#seed',String(l.seed));
          for(const start of ['warm','cold']){
            await p.selectOption('#start',start);
            await p.click('#clear');
            const t=l[start].first_equal_batches_per_gap_for_programmable;
            await verify(l[start],[0,0,0],d.service_ticks);
            assert.equal(await p.isVisible('#switch'),t>0);
            if(t){
              await p.click('#before');await verify(l[start],[t-1,t-1,t-1],d.service_ticks);
              await p.click('#switch');await verify(l[start],[t,t,t],d.service_ticks);
            }
            await p.uncheck('#sync');
            for(const i of [0,1,2])await p.fill('#n'+i,String([0,4050,10000][i]));
            await verify(l[start],[0,4050,10000],d.service_ticks);
          }
        }
      }
      await p.fill('#n0','10001');
      assert.ok(await p.locator('#error').innerText());
      await p.click('#clear');
      assert.equal(await p.locator('#error').innerText(),'');
      await p.locator('#r0').press('ArrowRight');
      assert.equal(await p.inputValue('#n2'),'1');
      for(const d of await details.all())await d.locator('summary').click();
    }
    assert.deepEqual(errors,[]);
    console.log(count,'states, ten costs per state, 4 widths. No remote requests or script errors.');
  } finally {
    await browser.close();
  }
})().catch(e=>{console.error(e); process.exitCode=1});
