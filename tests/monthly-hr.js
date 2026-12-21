// Run with node tests/monthly-hr.js
function checkDashboard(flow) {
  const code = name => new Function('$input','$',flow.nodes.find(n=>n.name===name).parameters.jsCode);
  const input = json => ({first:()=>({json})});
  const validate = data => code('Validate snapshots')(input({data}))[0].json;
  const render = (value,response) => code('Render dashboard')(input({response}),()=>input(value))[0].json;
  const current={expected:'2026-11-30',period:'2026-11-30',people:'120',fte:98.1,tenure:7.8,exits:'6',invalid:'0',fte_errors:'0',extra:'PRIVATE'};
  const previous=Object.assign({},current,{period:'2026-10-31',people:118,fte:96});
  const assert = x => {if(!x) throw Error('Dashboard assertion failed')};
  for (const data of [[],[previous],...[{invalid:1},{people:null},{fte:-1},{tenure:null},{exits:121}].map(p=>[Object.assign({},current,p)])]) {
    let rejected=false;
    try {validate(data)} catch(e) {rejected=true}
    assert(rejected);
  }
  const value=validate([previous,current]);
  assert(!JSON.stringify(value).includes('PRIVATE'));
  const out=render(value,'{"priority":"staffing"}');
  assert(out.filename==='Wijzer-HR-2026-11.html' && out.html.includes('Ollama selection') && out.html.includes('+2 vs prior month'));
  for(const response of [undefined,'bad','{"priority":"<script>"}']) {
    const html=render(value,response).html;
    assert(html.includes('Rule fallback') && !html.includes('<script>'));
  }
  assert(!validate([Object.assign({},previous,{period:'2026-09-30'}),current]).comparable);
  assert(render(validate([current])).html.includes('No prior month comparison'));
  return 'Dashboard checks passed';
}
console.log(checkDashboard(require('../n8n/monthly-hr.json')));

const flow = require('../n8n/monthly-hr.json');
const check = require('node:assert/strict');
const script = name => flow.nodes.find(n => n.name === name).parameters.jsCode;
const calendar = new Function('$now', script('Second Dutch working day'));
const allowed = date => calendar({setZone(zone) {
  check.equal(zone,'Europe/Amsterdam');
  return {toISODate:()=>date};
}}).length === 1;
for(const [date, expected] of [['2027-01-04',false],['2027-01-05',true],
  ['2027-02-02',true],['2026-04-03',false],['2024-04-03',true],['2026-12-21',false]]) {
  check.equal(allowed(date),expected,date);
}
for(let y=2026;y<=2056;y++) for(let m=1;m<=12;m++){
  const dates=Array.from({length:10},(_,i)=>new Date(Date.UTC(y,m-1,i+1)).toISOString().slice(0,10));
  check.equal(dates.filter(allowed).length,1);
}
const input = json => ({first:()=>({json})});
const data = ['09','10'].map((m,i)=>({period:'2026-'+m+(i?'-31':'-30'),expected:'2026-10-31',
  people:100,fte:i?null:80,fte_errors:i,invalid:0,tenure:4,exits:0}));
const summary=new Function('$input',script('Validate snapshots'))(input({data}))[0].json;
check.equal(summary.signals.fteChange,null);
const report=new Function('$input','$',script('Render dashboard'))(input({}),()=>input(summary))[0].json;
check.match(report.html,/N\/A/);
check.match(report.html,/Withheld/);
check.doesNotMatch(report.html,/NaN|undefined|FTE -80/);
console.log('Calendar and incomplete roster checks passed');
