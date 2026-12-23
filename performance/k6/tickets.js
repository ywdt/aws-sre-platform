import http from 'k6/http';
import { check, sleep } from 'k6';
import { Trend } from 'k6/metrics';

const profiles = {
  smoke: [1, 10], baseline: [3, 60], load: [10, 120],
  stress: [40, 120], spike: [50, 30], endurance: [5, Number(__ENV.SECONDS_TEST || 900)]
};
const mode = __ENV.MODE || 'baseline';
const writes = mode === 'reservations';
const [peak, duration] = profiles[writes ? 'smoke' : mode];
if (duration < 5 || duration > 7200) throw Error('duration outside lab limits');
const api = __ENV.ISOLATED === '1' ? 'http://127.0.0.1:8081/api' : 'http://api:8080/api';
const completion = new Trend('completion_ms', true);
export const options = {
  ...(writes ? {scenarios: {writes: {executor: 'shared-iterations', vus: 2, iterations: 6, maxDuration: '90s'}}} : {
    stages: [{target:peak,duration:mode==='spike'?'1s':'10s'},
             {target:peak,duration:duration+'s'}, {target:0,duration:'5s'}]
  }),
  thresholds: {
    http_req_failed:['rate<=0.001'], http_req_duration:['p(95)<=300','p(99)<=1000'],
    checks:['rate==1']
  },
  summaryTrendStats: ['avg','p(95)','p(99)','max']
};

export default function(){
  if (!writes) {
    const res = http.get(api + '/tickets', {timeout:'3s'});
    check(res, {'listed': r => r.status === 200});
    sleep(0.1);
    return;
  }
  const start = Date.now();
  const key = (__ENV.RUN_ID || start) + '-' + __VU + '-' + __ITER;
  const params = {headers: {'Idempotency-Key': key}, timeout:'3s'};
  const submit = () => http.post(api + '/reservations/1', null, params);
  const first = submit();
  if (!check(first, {'accepted': r => r.status === 202 && !!r.json('id')})) return;
  const id = first.json('id');
  check(submit(), {'replayed': r => r.status === 202 && r.json('id') === id});
  const conflict = http.post(api + '/reservations/2', null,
    {...params, responseCallback: http.expectedStatuses(409)});
  check(conflict, {'conflict': r => r.status === 409});
  let done = false;
  while (Date.now() - start < 15000) {
    const res = http.get(api + '/status/' + id, {timeout:'3s', tags:{name:'status'}});
    if (res.status !== 200) break;
    const state = res.json('state');
    if (state !== 'pending') {
      done = state === 'confirmed' || state === 'sold_out';
      break;
    }
    sleep(0.25);
  }
  if (done) completion.add(Date.now() - start);
  check(done, {'completed': value => value});
}

export function handleSummary(data) {
  const metrics = {};
  for (const key of ['http_reqs','http_req_duration','http_req_failed','checks','completion_ms']) {
    if (data.metrics[key]) metrics[key] = data.metrics[key].values;
  }
  return {stdout: 'K6RESULT ' + JSON.stringify({mode, metrics}) + '\n'};
}
