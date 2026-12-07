const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '../..');
const implementations = ['index.html', 'index-cn.html'].map(file => {
  const html = fs.readFileSync(path.join(root, file), 'utf8');
  assert(html.includes('https://raw.githubusercontent.com/Bean-Young/bean-young.github.io/google-scholar-stats/gs_data_shieldsio.json'));
  return html.match(/    function updateProfileStatBadges\(\) \{[\s\S]*?\n    \}/)[0];
});
assert.equal(implementations[0], implementations[1]);

async function run(responses) {
  const value = { textContent: '51' };
  const badge = { dataset: {statUrl:'https://raw.githubusercontent.com/Bean-Young/bean-young.github.io/google-scholar-stats/gs_data_shieldsio.json', statFallback:'51'}, querySelector:()=>value };
  const urls = [];
  const context = { document:{querySelectorAll:()=>[badge]}, setTimeout, clearTimeout, AbortController, Date,
    fetch:async url=>{
      urls.push(url);
      const data = responses.shift();
      if(data instanceof Error) throw data;
      return {ok:true,json:async()=>data};
    }};
  vm.runInNewContext(implementations[0] + '\nupdateProfileStatBadges();', context);
  await new Promise(resolve=>setTimeout(resolve, 25));
  return {value:value.textContent,badge,urls};
}

(async()=>{
  let result=await run([{message:'65',label:'citations',status:'ok',last_success:new Date().toISOString()}]);
  assert.equal(result.value,'65'); assert.equal(result.badge.dataset.statStatus,'ok');
  assert.equal(result.urls.length,1);
  result=await run([{message:'51',label:'citations',status:'stale',last_success:'2026-11-01T14:33:17Z'}]);
  assert.equal(result.badge.dataset.statStatus,'stale'); assert(result.badge.title.includes('Cached'));
  result=await run([new Error('unavailable'),{message:'0',label:'citations',status:'ok',last_success:new Date().toISOString()}]);
  assert.equal(result.value,'0'); assert.equal(result.urls.length,2); assert(result.urls[1].startsWith('https://cdn.jsdelivr.net/'));
  result=await run([{message:'invalid'},new Error('blocked')]);
  assert.equal(result.value,'51'); assert.equal(result.badge.dataset.statStatus,'unavailable');
  console.log('PASS: bilingual direct source, fresh/stale data, CDN fallback, valid zero, invalid response preservation');
})().catch(error=>{console.error(error);process.exitCode=1;});
