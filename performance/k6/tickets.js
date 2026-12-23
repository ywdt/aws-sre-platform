import http from 'k6/http';
import { check, sleep } from 'k6';
const profiles = {
  smoke: [1, 10], baseline: [3, 60], load: [10, 120],
  stress: [40, 120], spike: [50, 30], endurance: [5, Number(__ENV.SECONDS_TEST || 900)]
};
const mode = __ENV.MODE || 'baseline';
const [peak, duration] = profiles[mode];
if (duration < 5 || duration > 7200) throw Error('duration outside lab limits');
export const options = {
  stages: [{target:peak,duration:mode==='spike'?'1s':'10s'},
           {target:peak,duration:duration+'s'}, {target:0,duration:'5s'}],
  thresholds: {http_req_failed:['rate<=0.001'],http_req_duration:['p(95)<=300','p(99)<=1000']},
  summaryTrendStats: ['avg','p(95)','p(99)','max']
};
export default function(){
  const res=http.get('http://api:8080/api/tickets',{timeout:'3s'});
  check(res,{'listed':r=>r.status===200});
  sleep(0.1);
}

export function handleSummary(data) {
  const metrics = {};
  for (const key of ['http_reqs','http_req_duration','http_req_failed']) {
    metrics[key] = data.metrics[key].values;
  }
  metrics.http_req_failed.value = metrics.http_req_failed.rate;
  return {stdout: 'K6RESULT ' + JSON.stringify({metrics}) + '\n'};
}
