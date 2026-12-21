const assert = require('node:assert/strict');
const ai = require('../n8n/ollama.json');
const quality = require('../n8n/quality.json');
const code = (flow, name) => flow.nodes.find(n => n.name === name).parameters.jsCode;
assert.equal(code(ai,'Classify'),code(quality,'Classify'));
const classify = new Function('$input',code(ai,'Classify'));
const advice = new Function('$input','$',code(ai,'Constrain advice'));
const input = json => ({first: () => ({json})});
const check = row => classify(input({data:[row]}))[0].json;
const row = {key_issue:0,date_issue:0,volume:'stable',unexpected:'discard'};
assert.deepEqual(check(row),{status:'PASS',issues:[]});
assert.throws(() => check({...row,volume:'unexpected'}));
assert.throws(() => check({...row,date_issue:null}));
const flags = check({...row,key_issue:1,volume:'review'});
assert.deepEqual(flags,{status:'REVIEW',issues:['keys','review']});
for (const response of ['bad JSON','{"priority":"none"}','{"priority":"unexpected"}',undefined]) {
  const output = advice(input({response}),()=>input(flags))[0].json;
  assert.equal(output.status,'REVIEW');
  assert.equal(output.origin,'rule fallback');
}
assert.equal(advice(input({response:'{"priority":"review"}'}),()=>input(flags))[0].json.origin,'local model');
console.log('Workflow rules, field filtering and model fallback passed');

const volume = require('../n8n/raw-volume.json');
const classifyVolume = new Function('$input',code(volume,'Classify'));
const feeds = [100,105,106,94,0,100].map((latest,i)=>({feed:String(i),latest,previous:100,batches:i===5?1:2,stale:i===4?1:0}));
assert.deepEqual(classifyVolume(input({data:feeds})).map(x=>x.json.status),['PASS','PASS','REVIEW','REVIEW','STALE','BASELINE']);
assert.throws(()=>classifyVolume(input({data:feeds.slice(1)})));
console.log('Six-feed baseline, freshness and volume checks passed');
