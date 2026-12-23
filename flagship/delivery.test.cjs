// Optional browser test. Compare every displayed table against Python's schedule enumeration.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
  const cases=JSON.parse(execFileSync('python3',['-B','-m','flagship.delivery','--cases']));
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const p=await browser.newPage({offline:true});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
    await p.goto(pathToFileURL(__dirname+'/delivery.html').href);
    const fits=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    for(const width of [320,375,768,1280]){
      await p.setViewportSize({width,height:850});
      for(const [id,result] of [['one','Build now'],['split','Wait'],['twice','Build now'],['edge','Build now']]){
        await p.click('#'+id);
        assert.equal(await p.innerText('#result'),result);
        await fits();
      }
      await p.fill('#h','33400');
      assert.equal(await p.innerText('#result'),'The answer varies');
      // Each panel stops disagreeing across allocations. Panels can still disagree.
      const prev=await p.locator('#rows tr').allTextContents();
      await p.fill('#y','0');
      await p.fill('#z','100000');
      const next=await p.locator('#rows tr').allTextContents();
      assert.deepEqual(prev.map(v=>v.includes('-')),next.map(v=>v.includes('-')));
      await p.click('#split');
      if(process.env.PREVIEW_DIR)await p.screenshot({path:process.env.PREVIEW_DIR+'/delivery-'+width+'.png',fullPage:true});
      await p.click('summary');
      await fits();
      await p.click('summary');
    }
    await p.fill('#x','-1');
    assert.equal(await p.innerText('#result'),'Check the numbers');
    assert.equal(await p.locator('#rows tr').count(),0);
    const display=await p.evaluate(cases=>cases.map(([job])=>{
      setJob(job);
      return Array.from(document.querySelectorAll('#rows tr'),row=>Math.round(Number(row.cells[1].textContent)*1e9));
    }),cases);
    for(let i=0;i<cases.length;i++)assert.deepEqual(display[i],cases[i][1],String(cases[i][0]));
    const extra=JSON.parse(execFileSync('python3',['-B','-m','flagship.delivery','--extra']));
    const actual=await p.evaluate(extra=>extra.map(([name,rule,job])=>{
      byId('series').value=name;
      byId('rule').value=rule;
      setJob(job);
      return Array.from(document.querySelectorAll('#rows tr'),row=>Math.round(Number(row.cells[1].textContent)*1e9));
    }),extra);
    for(let i=0;i<extra.length;i++)assert.deepEqual(actual[i],extra[i][3],String(extra[i][2]));
    for(const [id,title] of [['none','Build now'],['split','Wait'],['twice','Build now']]){
      await p.click('#'+id);
      assert.equal(await p.innerText('#result'),title);
      await fits();
    }
    assert.deepEqual(errors,[]);
    console.log('Verified',cases.length*20+actual.flat().length,'individual time differences, all presets, invalid input and four screen widths.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
