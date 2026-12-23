import json
from pathlib import Path


def dashboard(name, queries):
    panels = []
    for i, (title, expr) in enumerate(queries.items()):
        panels.append(dict(type="timeseries", title=title, id=i+1,
                           gridPos=dict(x=i%2*12, y=i//2*8, w=12, h=8),
                           datasource=dict(type="prometheus", uid="prometheus"),
                           targets=[dict(expr=expr, refId="A")]))
    Path(__file__).with_name(name+".json").write_text(json.dumps(
        dict(uid="tickets-"+name, title="Box Office / "+name, schemaVersion=39,
             refresh="15s", panels=panels), indent=2)+"\n")


def rate(metric):
    return f'sum(rate({metric}[5m]))'


total = rate("ticket_requests_total")
dashboard("application", {
    "Requests/s": total,
    "Errors/s": rate('ticket_requests_total{result="bad"}'),
    "Success fraction": rate('ticket_requests_total{result="good"}')+"/"+total,
    **{f"P{p} seconds": f"histogram_quantile(0.{p},sum by(le)(rate(ticket_http_seconds_bucket[5m])))"
       for p in (50, 95, 99)},
    **{metric+" mean seconds": rate(metric+"_seconds_sum")+"/"+rate(metric+"_seconds_count")
       for metric in ("db_query", "job")},
    "Pending": 'max(queue_depth{namespace="tickets",service="api"})'})
dashboard("infrastructure", {
    "CPU busy": '1-avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m]))',
    "Memory used": "1-node_memory_MemAvailable_bytes/node_memory_MemTotal_bytes",
    "Disk used": '1-node_filesystem_avail_bytes{mountpoint="/"}/node_filesystem_size_bytes',
    "Restarts": 'increase(kube_pod_container_status_restarts_total{namespace="tickets"}[15m])',
    "Last exit OOM": 'kube_pod_container_status_last_terminated_reason{reason="OOMKilled"}',
    "CPU throttling": 'rate(container_cpu_cfs_throttled_seconds_total{namespace="tickets"}[5m])',
    "HPA desired": 'kube_horizontalpodautoscaler_status_desired_replicas{namespace="tickets"}',
    "Requests": 'kube_pod_container_resource_requests{namespace="tickets"}',
    "Limits": 'kube_pod_container_resource_limits{namespace="tickets"}'})
dashboard("objectives", {
    "Lab good fraction": "sli:good5m",
    "30d good fraction": "sli:good30d",
    "Budget remaining": "slo:remaining",
    "Burn multiple": "slo:burn1h",
    "Firing intervals": 'ALERTS{alertstate="firing"}',
    "Detection and recovery seconds": "incident_seconds"})
