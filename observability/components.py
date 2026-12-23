"""Render optional single-replica lab services as a Kubernetes List."""
import hashlib
import json
import os
from pathlib import Path

items = []
sources = []


def add(kind, name, api="v1", **kwargs):
    items.append(dict(apiVersion=api, kind=kind,
                      metadata=dict(name=name, namespace="monitoring"), **kwargs))


def service(name, image, path, args, ports):
    labels = dict(component=name)
    config = Path(path).read_text()
    add("ConfigMap", name, data={"config.yaml": config})
    metadata = dict(labels=labels)
    container = dict(name=name, image=image, args=args,
                     resources=dict(requests=dict(cpu="25m", memory="48Mi"),
                                    limits=dict(cpu="500m", memory="512Mi")),
                     volumeMounts=[dict(name="config", mountPath="/config", readOnly=True)])
    spec = dict(containers=[container], automountServiceAccountToken=name == "responder",
                volumes=[dict(name="config", configMap=dict(name=name))])
    if name == "responder":
        spec["serviceAccountName"] = name
        metadata["annotations"] = {"checksum/config": hashlib.sha256(config.encode()).hexdigest()}
    add("Deployment", name, "apps/v1", spec=dict(
        selector=dict(matchLabels=labels), template=dict(metadata=metadata, spec=spec)))
    add("Service", name, spec=dict(selector=labels,
                                   ports=[dict(name=f"port-{p}", port=p) for p in ports]))
    if name in ("tempo", "loki"):
        sources.append(dict(name=name, type=name, access="proxy", url=f"http://{name}:{ports[0]}"))


add("ServiceAccount", "responder")
service("responder", "python:3.13.18-slim-trixie", "observability/alertmanager/receiver.py",
        ["python", "/config/config.yaml"], [8080])
if os.getenv("TRACE", "1") == "1":
    service("tempo", "grafana/tempo:2.8.1", "observability/opentelemetry/tempo.yaml",
            ["-config.file=/config/config.yaml"], [3200, 4317])
    service("collector", "otel/opentelemetry-collector:0.130.0",
            "observability/opentelemetry/collector.yaml", ["--config=/config/config.yaml"], [4318])
if os.getenv("LOGS") == "1":
    service("loki", "grafana/loki:3.5.3", "observability/loki.yaml",
            ["-config.file=/config/config.yaml"], [3100])
    service("alloy", "grafana/alloy:v1.10.0", "observability/alloy.conf",
            ["run", "--storage.path=/tmp/alloy", "/config/config.yaml"], [12345])
    pod = items[-2]["spec"]["template"]["spec"]
    pod.update(automountServiceAccountToken=True, serviceAccountName="responder")
if sources:
    add("ConfigMap", "optional-sources", data={"extra.yaml": json.dumps(dict(apiVersion=1, datasources=sources))})
    items[-1]["metadata"]["labels"] = dict(grafana_datasource="1")
print(json.dumps(dict(apiVersion="v1", kind="List", items=items)))
