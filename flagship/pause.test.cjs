// Off-network browser checks against the integer arithmetic in joint.py.
const {execFileSync}=require('node:child_process');
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
(async()=>{
  const refs=JSON.parse(execFileSync('python3',['-B','-m','flagship.pause','--cases']));
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const page=await browser.newPage({offline:true}),errors=[];
    page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(__dirname+'/pause.html').href);
    for(const width of [320,375,768,1280]){
      await page.setViewportSize({width,height:865});
      for(const [id,net] of [['clear','1,172.89'],['pause','368.96'],['switch','772.89'],['both','-31.04']]){
        await page.click('#'+id);
        assert.equal(await page.innerText('#net'),net+' ms');
        assert.match(await page.innerText('#title'),id==='both'?/^Wait wins/:/^Build wins/);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
      }
      if(process.env.PREVIEW_DIR)await page.screenshot({path:process.env.PREVIEW_DIR+'/pause-'+width+'.png',fullPage:true});
    }
    const result=await page.evaluate(refs=>refs.map(([t])=>{
      el('time').value=t;
      return [0,100,200,400,580].map(n=>{el('delay').value=n;return show()});
    }),refs);
    assert.deepEqual(result,refs.map(([,m])=>[0,100,200,400,580].map(n=>m-2e6*n)));
    assert.deepEqual(errors,[]);
    console.log('Verified 505 margins, four worked examples at four widths, no external requests.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
