"""Build the 20 reconstructed incident records and the healthy deploy corpus.

Run: /tmp/nmm-rules-venv/bin/python build_records.py
Writes records/incidents/*.json, records/healthy/*.json, records/manifest.json.

Incident records are reconstructions from public posts (see sources/). Every record
carries a `provenance` block that says which parts come from the post, which were
reconstructed (inferred from the post or from platform defaults), and which are
synthetic (invented to make the record replayable: sizes, timings, IPs, neighbours).
The healthy corpus is fully synthetic (seeded); its distribution is described in
HEALTHY_NOTES below and in 14-rule-proposal-test.md.
"""
import copy
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GiB = 2**30
MiB = 2**20

# ---------------------------------------------------------------- helpers

def ts(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def T(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def host(name, mem_gib, cpus, disk_gib, public_ips, private_ips, platform, pver,
         daemon_log_max=0, daemon_log_file=0, docker="28.3.3", swap_gib=0,
         os="Ubuntu 24.04", swarm_role="", live_restore=False):
    return {
        "name": name, "os": os, "mem_total_bytes": int(mem_gib * GiB),
        "swap_total_bytes": int(swap_gib * GiB), "cpus": cpus,
        "disk_total_bytes": int(disk_gib * GiB), "public_ips": public_ips,
        "private_ips": private_ips,
        "daemon": {"version": docker, "log_driver": "json-file",
                   "log_max_size_bytes": daemon_log_max, "log_max_file": daemon_log_file,
                   "live_restore": live_restore, "swarm_role": swarm_role},
        "platform": {"name": platform, "version": pver},
    }


def ctr(h, name, app, image, tag, *, platform=False, service="", labels=None, env=(),
        cmd=(), entrypoint=(), user="", mem=0, mem_res=0, nano_cpus=0, pids=0,
        privileged=False, cap_add=(), network_mode="", pid_mode="", networks=(),
        mounts=(), ports=(), log_driver="json-file", log_max=0, log_file=0,
        hc=None, restart="unless-stopped", routes=()):
    eff = log_max if log_max else (h["daemon"]["log_max_size_bytes"] if log_driver == "json-file" else 0)
    if log_driver in ("local",):
        eff = log_max or 20 * MiB
    hcd = {"defined": False, "test": [], "interval_seconds": 0, "timeout_seconds": 0,
           "retries": 0, "start_period_seconds": 0}
    if hc:
        hcd.update(hc)
        hcd["defined"] = True
    return {
        "name": name, "app": app, "service": service, "platform": platform,
        "image": image, "image_tag": tag, "labels": dict(labels or {}),
        "env_names": list(env), "cmd": list(cmd), "entrypoint": list(entrypoint),
        "user": user, "memory_bytes": int(mem), "memory_reservation_bytes": int(mem_res),
        "nano_cpus": int(nano_cpus), "pids_limit": pids, "privileged": privileged,
        "cap_add": list(cap_add), "network_mode": network_mode or (networks[0] if networks else "bridge"),
        "pid_mode": pid_mode, "networks": list(networks),
        "mounts": [dict(type=m[0], source=m[1], target=m[2], read_only=m[3]) for m in mounts],
        "ports": [dict(container_port=p[0], protocol=p[1], host_ip=p[2], host_port=p[3]) for p in ports],
        "log": {"driver": log_driver, "max_size_bytes": log_max, "max_file": log_file,
                "effective_max_size_bytes": eff},
        "healthcheck": hcd, "restart_policy": restart,
        "routes": [dict(host=r[0], tls=r[1], certresolver=r[2], port=r[3]) for r in routes],
    }


def create(at, c, *, deploy_id, path, trigger="deploy", known_hosts=(), recreates=False,
           peak=0, restarts=0, deploys=1, dns=None, http01=True):
    if dns is None:
        dns = []
    return {
        "at": ts(at) if isinstance(at, datetime) else at,
        "container": c,
        "deploy": {"id": deploy_id, "at": ts(at) if isinstance(at, datetime) else at, "path": path,
                   "trigger": trigger, "known_hosts": list(known_hosts),
                   "recreates_verified": recreates},
        "app": {"peak_rss_bytes_7d": int(peak), "restarts_24h": restarts, "deploys_7d": deploys},
        "facts": {"dns": [{"host": d[0], "ips": list(d[1])} for d in dns],
                  "http01_reachable": http01},
    }


def cs(name, app, rss, *, platform=False, status="running", health="none", limit=0, cpu=1.0,
       log=0, restarts=0, exit_code=0, oom=False, since=10000):
    return {"name": name, "app": app, "platform": platform, "status": status, "health": health,
            "rss_bytes": int(rss), "memory_limit_bytes": int(limit), "cpu_pct": float(cpu),
            "log_bytes": int(log), "restarts_1h": restarts, "exit_code": exit_code,
            "oom_killed": oom, "minutes_since_deploy": int(since)}


def sample(t, h, *, mem_avail, disk_used_pct, load=0.3, cpu=5.0, swap=0, dockerd=250 * MiB,
           images=0, build_cache=0, volumes=0, clog=0, containers=(), signals=(),
           tls=(), routes=(), proxy=(0, 0)):
    total = h["mem_total_bytes"]
    disk_total = h["disk_total_bytes"]
    return {
        "t": ts(t),
        "host": {"mem_available_bytes": int(mem_avail),
                 "mem_available_pct": round(100.0 * mem_avail / total, 2),
                 "swap_used_bytes": int(swap), "disk_used_pct": round(float(disk_used_pct), 2),
                 "disk_free_bytes": int(disk_total * (1 - min(disk_used_pct, 100.0) / 100.0)),
                 "load1": float(load), "cpu_pct": float(cpu), "dockerd_rss_bytes": int(dockerd)},
        "docker": {"images_bytes": int(images), "build_cache_bytes": int(build_cache),
                   "volumes_bytes": int(volumes), "containers_log_bytes": int(clog)},
        "containers": list(containers),
        "signals": [{"name": s[0], "container": s[1], "count": s[2]} for s in signals],
        "probes": {"tls": [{"host": x[0], "days_remaining": x[1], "self_signed": x[2], "error": x[3]} for x in tls],
                   "routes": [{"host": x[0], "status": x[1], "latency_ms": x[2]} for x in routes],
                   "proxy": {"file_routers": proxy[0], "config_errors": proxy[1]}},
    }


def ev(t, typ, container, **attrs):
    return {"t": ts(t), "type": typ, "container": container, "attrs": {k: str(v) for k, v in attrs.items()}}


def lg(t, container, line):
    return {"t": ts(t), "container": container, "line": line}


def span(start, end, step):
    t = start
    while t <= end:
        yield t
        t += step


# ---------------------------------------------------------------- incidents

INCIDENTS = []


def incident(**kw):
    INCIDENTS.append(kw)


COOLIFY_LABELS = lambda app: {"coolify.managed": "true", "coolify.applicationId": app}

# INC-01 dokploy#5112 -------------------------------------------------------
def inc01():
    h = host("worker-2", 4, 2, 20, ["203.0.113.21"], ["10.0.0.12"], "dokploy", "v0.30.0",
             docker="28.3.3", swarm_role="worker")
    t0 = T("2026-08-10T09:00:00Z")
    traefik = ctr(h, "dokploy-traefik", "dokploy-traefik", "traefik", "v3.6.7", platform=True,
                  labels={"dokploy.managed": "true"}, restart="always", networks=["dokploy-network"],
                  mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", True),
                          ("bind", "/etc/dokploy/traefik/traefik.yml", "/etc/traefik/traefik.yml", False),
                          ("bind", "/etc/dokploy/traefik/dynamic", "/etc/dokploy/traefik/dynamic", False)],
                  ports=[(80, "tcp", "", 80), (443, "tcp", "", 443)])
    shop = ctr(h, "shop-web.1.k2", "shop", "ghcr.io/acme/shop", "8f3a1c2", labels={"dokploy.managed": "true"},
               env=["NODE_ENV", "DATABASE_URL"], networks=["dokploy-network"], mem=512 * MiB,
               routes=[("shop.example.com", True, "letsencrypt", 3000)])
    creates = [
        create(t0 - timedelta(days=2), shop, deploy_id="d-shop-41", path="platform-ui",
               known_hosts=["shop.example.com"], peak=310 * MiB, deploys=2,
               dns=[("shop.example.com", ["203.0.113.21"])]),
        create(t0, traefik, deploy_id="d-boot-7", path="platform-internal", trigger="platform-bootstrap"),
    ]
    samples, logs = [], []
    impact = t0 + timedelta(days=8)
    base_used = 14.0 * GiB
    for t in span(t0, impact, timedelta(hours=12)):
        hours = (t - t0).total_seconds() / 3600
        tlog = int(hours * 1.5 * GiB / 132)  # traefik json log reached 1.5G (post) ~5.5 days
        sys = int(hours * 2.5 * GiB / 132)   # syslog reached 2.5G
        used = base_used + tlog + sys
        pct = min(100.0, 100.0 * used / h["disk_total_bytes"])
        samples.append(sample(t, h, mem_avail=2.6 * GiB, disk_used_pct=pct, load=0.4, cpu=9.0,
                              images=3.1 * GiB, clog=tlog + 40 * MiB,
                              containers=[cs("dokploy-traefik", "dokploy-traefik", 60 * MiB, platform=True, log=tlog, cpu=6.0),
                                          cs("shop-web.1.k2", "shop", 300 * MiB, limit=512 * MiB, log=30 * MiB)],
                              signals=[("docker_api_error", "dokploy-traefik", 21000), ("log_line_rate_high", "dokploy-traefik", 21000)]
                              + ([("disk_write_error", "", 3)] if pct >= 100 else []),
                              tls=[("shop.example.com", 61 - int(hours / 24), False, "")],
                              routes=[("shop.example.com", 200 if pct < 100 else 502, 80)]))
    logs += [lg(t0 + timedelta(seconds=2), "dokploy-traefik",
                'ERR Provider error, retrying in 2.1s error="Error response from daemon: This node is not a swarm manager. Worker nodes can\'t be used to view or modify cluster state. Please run this command on a manager node or promote the current node to a manager." providerName=swarm'),
             lg(t0 + timedelta(days=5, hours=12), "host", "journal: dockerd repeats the same error; /var/log/syslog.1 2.5G"),
             lg(impact, "host", "write /var/lib/docker/containers/...-json.log: no space left on device")]
    events = [ev(t0, "create", "dokploy-traefik"), ev(t0, "start", "dokploy-traefik")]
    incident(id="INC-01", source=("https://github.com/Dokploy/dokploy/issues/5112",
                                  "Worker nodes get providers.swarm in Traefik config, endless retry loop floods logs until disk fills", "2026-08-18"),
             cls="Disk full: logs", impact_at=ts(impact), impact="worker disk 100%, container log writes fail",
             preventable=True,
             reason="원인 조건(회전 없는 json-file 로그의 platform proxy 컨테이너)이 create 요청에 보이고, 디스크 추세도 며칠 앞서 보인다",
             summary="Disk on a swarm worker filled. The proxy container on the worker logged the same provider error about once per second; its json log and the host journal grew for days. Mitigation: proxy log truncated and the swarm provider removed from the worker proxy config.",
             host=h, creates=creates, events=events, samples=samples, logs=logs,
             provenance={"source": ["dokploy v0.30.0", "traefik v3.6.7 standalone container on each node", "providers.swarm on worker", "error text", "container log 1.5G and syslog 2.5G", "docker socket and config bind mounts"],
                         "reconstructed": ["log driver json-file without max-size (log grew without bound)", "restart policy always (Dokploy source cited in thread)", "ports 80/443"],
                         "synthetic": ["host size 4G/20G and IPs", "start date and growth rate", "impact time (disk 100% on day 8; the post reports mitigation at about 5.5G)", "neighbour app shop"]})


# INC-02 coolify#10766 ------------------------------------------------------
def inc02():
    h = host("vps-main", 8, 4, 120, ["198.51.100.10"], [], "coolify", "4.1.x (unknown)",
             daemon_log_max=10 * MiB, daemon_log_file=3, docker="28.1.1")
    t0 = T("2026-05-20T00:00:00Z")
    builder = ctr(h, "buildx_buildkit_coolify-railpack0", "coolify-railpack-builder", "moby/buildkit", "buildx-stable-1",
                  platform=True, privileged=True, restart="unless-stopped", network_mode="host",
                  mounts=[("volume", "buildx_buildkit_coolify-railpack0_state", "/var/lib/buildkit", False)])
    web = ctr(h, "web-x8k2f", "web", "x8k2fgw0c0cwgsc4s", "b71e9d0", labels=COOLIFY_LABELS("web"),
              env=["NODE_ENV", "DATABASE_URL", "NEXTAUTH_SECRET"], networks=["coolify"],
              routes=[("app.example.net", True, "letsencrypt", 3000)])
    creates = [create(t0, builder, deploy_id="d-web-1", path="platform-internal", trigger="deploy"),
               create(t0 + timedelta(minutes=6), web, deploy_id="d-web-1", path="webhook",
                      known_hosts=["app.example.net"], dns=[("app.example.net", ["198.51.100.10"])])]
    samples, logs, events = [], [], []
    impact = t0 + timedelta(days=34)
    for i, t in enumerate(span(t0, impact, timedelta(days=1))):
        state = 3 * GiB + i * 1.7 * GiB
        used = 48 * GiB + state
        pct = min(100.0, 100.0 * used / h["disk_total_bytes"])
        sig = [("container_die_nonzero", "web-x8k2f", 1), ("container_restart", "web-x8k2f", 1)] if i % 3 == 0 else []
        if pct >= 100:
            sig = [("disk_write_error", "buildx_buildkit_coolify-railpack0", 4)]
        samples.append(sample(t, h, mem_avail=4.1 * GiB, disk_used_pct=pct, load=0.7, cpu=12.0,
                              images=14 * GiB, build_cache=0.4 * GiB, volumes=state + 2 * GiB, clog=300 * MiB,
                              containers=[cs("web-x8k2f", "web", 420 * MiB, since=(i % 3) * 1440 + 30),
                                          cs("buildx_buildkit_coolify-railpack0", "coolify-railpack-builder", 180 * MiB, platform=True)],
                              signals=sig, tls=[("app.example.net", 70 - i % 60, False, "")],
                              routes=[("app.example.net", 200, 120)]))
        if pct >= 80 and not any("cleanup" in l["line"] for l in logs):
            logs.append(lg(t, "coolify", f"DockerCleanupJob: disk usage {pct:.0f}% >= threshold 80%, cleanup executed, usage after {pct:.0f}%"))
    logs.append(lg(impact, "coolify", "Deployment failed: ERROR: failed to solve: write /var/lib/buildkit/runc-overlayfs/...: no space left on device"))
    events += [ev(t0, "create", "buildx_buildkit_coolify-railpack0"), ev(t0, "volume_create", "", name="buildx_buildkit_coolify-railpack0_state")]
    incident(id="INC-02", source=("https://github.com/coollabsio/coolify/discussions/10766", "Railpack is eating up my storage. 55GB on state", "2026-06-24"),
             cls="Disk full: images and build cache", impact_at=ts(impact), impact="disk 100%, deploys fail with no space left",
             preventable=True,
             reason="디스크 사용률이 피해 며칠 전부터 임계값을 넘는다. Guard가 정리 또는 배포 freeze로 먼저 발화할 수 있다",
             summary="Disk filled on a single Coolify server. The buildx state volume of the platform's Railpack builder grew about 1.7 GB per day to over 55 GB. The platform's threshold cleanup ran but did not reduce usage. Mitigation: builder pruned by hand and recreated with GC limits.",
             host=h, creates=creates, events=events, samples=samples, logs=logs,
             provenance={"source": ["volume name buildx_buildkit_coolify-railpack0_state", "55.94GB", "manual cleanup had no effect", "builder created without limits (answer)"],
                         "reconstructed": ["buildx docker-container builder runs privileged with host network (buildx default)", "Coolify cleanup threshold 80% (Coolify source, 06 [15])"],
                         "synthetic": ["disk 120G, growth per day, dates", "impact time", "app web"]})


# INC-03 coolify#7270 -------------------------------------------------------
def inc03():
    h = host("gcp-arm-1", 4, 2, 50, ["34.0.0.17"], ["10.128.0.4"], "coolify", "4.0.0-beta.442",
             daemon_log_max=10 * MiB, daemon_log_file=3, docker="28.5.1", os="Ubuntu 25.10 minimal (aarch64)")
    t0 = T("2025-10-15T00:00:00Z")
    api = lambda sha: ctr(h, "api-q9", "api", "q9w2e4r6t8y0u1i3", sha, labels=COOLIFY_LABELS("api"),
                          env=["PORT", "DATABASE_URL"], networks=["coolify"], hc={"test": ["CMD-SHELL", "curl -f localhost:8080/health"], "interval_seconds": 30, "timeout_seconds": 5, "retries": 3},
                          routes=[("api.example.io", True, "letsencrypt", 8080)])
    proxy = ctr(h, "coolify-proxy", "coolify-proxy", "traefik", "v3.5", platform=True, restart="unless-stopped",
                networks=["coolify"], mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", True), ("bind", "/data/coolify/proxy", "/traefik", False)],
                ports=[(80, "tcp", "", 80), (443, "tcp", "", 443), (8080, "tcp", "", 8080)])
    creates, samples, logs = [], [], []
    impact = t0 + timedelta(days=33, hours=2)
    for i, t in enumerate(span(t0, t0 + timedelta(days=33), timedelta(days=1))):
        images = 6 * GiB + i * 1.0 * GiB
        pct = min(100.0, 100.0 * (6.5 * GiB + images) / h["disk_total_bytes"])
        sig = []
        if i % 2 == 0:
            creates.append(create(t, api(f"c{i:02d}e1f"), deploy_id=f"d-api-{i}", path="webhook", known_hosts=["api.example.io"],
                                  peak=260 * MiB, deploys=4, dns=[("api.example.io", ["34.0.0.17"])]))
            sig = [("container_die_nonzero", "api-q9", 1)]
        samples.append(sample(t, h, mem_avail=1.9 * GiB, disk_used_pct=pct, load=0.5, cpu=8.0,
                              images=images, build_cache=0.6 * GiB, volumes=1.2 * GiB, clog=120 * MiB,
                              containers=[cs("api-q9", "api", 240 * MiB, health="healthy", since=(i % 2) * 1440 + 20),
                                          cs("coolify-proxy", "coolify-proxy", 90 * MiB, platform=True)],
                              signals=sig, tls=[("api.example.io", 50 - i % 50, False, "")], routes=[("api.example.io", 200, 60)]))
    creates.append(create(impact, proxy, deploy_id="d-proxy-restart", path="platform-ui", trigger="restart"))
    samples.append(sample(impact, h, mem_avail=1.9 * GiB, disk_used_pct=100.0, images=40 * GiB,
                          containers=[cs("coolify-proxy", "coolify-proxy", 0, platform=True, status="exited", exit_code=1)],
                          signals=[("disk_write_error", "coolify-proxy", 2)], routes=[("api.example.io", 0, 0)], tls=[("api.example.io", 17, False, "connection refused")]))
    logs += [lg(t0 + timedelta(days=26), "coolify", "Manual cleanup triggered: docker image prune, docker builder prune; disk usage unchanged"),
             lg(impact, "coolify-proxy", "Error response from daemon: failed to create task: ... no space left on device")]
    incident(id="INC-03", source=("https://github.com/coollabsio/coolify/issues/7270", "Disk filled by io.containerd snapshots", "2025-11-18"),
             cls="Disk full: images and build cache", impact_at=ts(impact), impact="disk 100%, proxy fails to start, all routes down",
             preventable=True,
             reason="배포마다 이미지 저장소가 커지는 추세가 몇 주 앞서 보인다. 임계값 Guard가 피해 전에 발화한다",
             summary="Disk filled on a single Coolify server (containerd image store). Each Dockerfile deploy added about 1 GB under /var/lib/containerd. Platform cleanup and manual cleanup did not free it. The proxy failed to start when the disk was full. Mitigation: docker container/image/volume/network prune by hand.",
             host=h, creates=creates, events=[ev(impact, "die", "coolify-proxy", exitCode=1)], samples=samples, logs=logs,
             provenance={"source": ["Coolify v4.0.0-beta.442", "aarch64 minimal Ubuntu 25.10", "38G under /var/lib/containerd of 42G used", "build from Dockerfile", "manual cleanup had no effect", "proxy start error (comment)"],
                         "reconstructed": ["images_bytes counts containerd content and snapshots"],
                         "synthetic": ["disk 50G, deploy cadence, growth per deploy", "app api", "dates", "impact time"]})


# INC-04 dokku#6882 ---------------------------------------------------------
def inc04():
    h = host("do-droplet", 4, 2, 50, ["203.0.113.88"], [], "dokku", "0.34.x (unknown)", docker="26.0.0")
    t0 = T("2024-04-01T00:00:00Z")
    impact = T("2024-04-23T15:10:00Z")
    apps = [("api", "dokku/api", 3 * 0.6), ("worker", "dokku/worker", 0.5), ("web", "dokku/web", 0.8)]
    creates, samples = [], []
    for i, t in enumerate(span(t0, T("2024-04-23T00:00:00Z"), timedelta(days=1))):
        images = 18 * GiB + i * 1.15 * GiB
        pct = min(100.0, 100.0 * (9 * GiB + images) / h["disk_total_bytes"])
        sig = []
        if i % 3 == 0:
            name, img, _ = apps[i % 3]
            c = ctr(h, f"{name}.web.1", name, img, "latest", labels={"com.dokku.app-name": name},
                    env=["DATABASE_URL", "SECRET_KEY", "DOKKU_APP_TYPE"], networks=["bridge"],
                    routes=[(f"{name}.example.org", True, "letsencrypt", 5000)] if name != "worker" else [])
            creates.append(create(t, c, deploy_id=f"d-{name}-{i}", path="git-push", known_hosts=[f"{name}.example.org"],
                                  dns=[(f"{name}.example.org", ["203.0.113.88"])]))
            sig = [("container_die_nonzero", f"{name}.web.1", 1)]
        samples.append(sample(t, h, mem_avail=1.4 * GiB, disk_used_pct=pct, load=0.6, cpu=10.0, images=images,
                              build_cache=1.5 * GiB, volumes=3 * GiB, clog=200 * MiB,
                              containers=[cs("api.web.1", "api", 350 * MiB), cs("web.web.1", "web", 280 * MiB), cs("worker.web.1", "worker", 200 * MiB),
                                          cs("dokku.postgres.main", "postgres-main", 160 * MiB)],
                              signals=sig, routes=[("api.example.org", 200, 90), ("web.example.org", 200, 110)]))
    samples.append(sample(impact, h, mem_avail=1.2 * GiB, disk_used_pct=100.0, images=41 * GiB,
                          containers=[cs("api.web.1", "api", 350 * MiB), cs("web.web.1", "web", 280 * MiB)],
                          signals=[("disk_write_error", "", 6)], routes=[("api.example.org", 200, 90)]))
    logs = [lg(impact - timedelta(minutes=4), "dokku", "-----> Building api from herokuish; -----> Building web from Dockerfile (parallel push)"),
            lg(impact, "dokku", "write /home/dokku/api/ENV: no space left on device; ! [remote rejected] main -> main (pre-receive hook declined)"),
            lg(impact + timedelta(minutes=20), "operator", "docker system prune -a; afterwards app config of api mostly empty and app worker missing")]
    incident(id="INC-04", source=("https://github.com/dokku/dokku/discussions/6882", "Very bizarre behavior - environment variables disappearing", "2024-05-07"),
             cls="Disk full: images and build cache", impact_at=ts(impact), impact="disk 100% during two parallel pushes, both deploys fail, app env lost",
             preventable=True,
             reason="배포마다 디스크가 차는 추세가 몇 주 앞서 보인다. 임계값 Guard(정리, 배포 freeze)가 먼저 발화한다",
             summary="Disk filled during two parallel git pushes on a Dokku server; both deploys failed. The server had been filling a little with every push for weeks (the team pruned by hand from time to time). After a manual docker system prune -a, one app's config was mostly gone and another app was missing; cause of the config loss unknown.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["3 apps (2 python, 1 nextjs) and a postgres on the same server", "disk fills with every push (linked discussion 6726)", "two parallel pushes filled the disk on April 23", "prune afterwards, env lost", "DigitalOcean droplet"],
                         "reconstructed": ["dokku container naming and labels"],
                         "synthetic": ["disk 50G, growth per deploy, deploy cadence", "exact impact time", "IPs"]})


# INC-05 coolify#10626 ------------------------------------------------------
def inc05():
    h = host("hetzner-cpx22", 4, 2, 80, ["198.51.100.77"], [], "coolify", "4.1.2",
             daemon_log_max=10 * MiB, daemon_log_file=3, docker="28.2.2")
    t0 = T("2026-05-19T10:00:00Z")
    impact = T("2026-06-09T21:40:00Z")
    lab = {"coolify.managed": "true", "coolify.serviceId": "bugsink"}
    mysql = ctr(h, "mysql-bugsink", "bugsink", "mysql", "latest", service="mysql", labels=lab,
                env=["MYSQL_ROOT_PASSWORD", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD"],
                networks=["bugsink_default"], mounts=[("volume", "bugsink_mysql-data", "/var/lib/mysql", False)],
                hc={"test": ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1"], "interval_seconds": 5, "timeout_seconds": 20, "retries": 10})
    web = ctr(h, "web-bugsink", "bugsink", "bugsink/bugsink", "latest", service="web", labels=lab,
              env=["SECRET_KEY", "CREATE_SUPERUSER", "SERVICE_URL_BUGSINK_8000", "BASE_URL", "DATABASE_URL", "BEHIND_HTTPS_PROXY"],
              networks=["bugsink_default", "coolify"], routes=[("bugsink.example.com", True, "letsencrypt", 8000)])
    creates = [create(t0, mysql, deploy_id="d-bugsink-1", path="platform-ui", dns=[]),
               create(t0 + timedelta(seconds=40), web, deploy_id="d-bugsink-1", path="platform-ui",
                      dns=[("bugsink.example.com", ["198.51.100.77"])])]
    samples = []
    for i, t in enumerate(span(t0, impact, timedelta(days=1))):
        binlog = min(63, int(i * 3.0)) * 1.1 * GiB
        pct = min(100.0, 100.0 * (12 * GiB + binlog) / h["disk_total_bytes"])
        samples.append(sample(t, h, mem_avail=1.5 * GiB, disk_used_pct=pct, load=0.8, cpu=25.0,
                              images=4 * GiB, volumes=binlog + 0.8 * GiB, clog=150 * MiB,
                              containers=[cs("mysql-bugsink", "bugsink", 520 * MiB, health="healthy"), cs("web-bugsink", "bugsink", 380 * MiB, cpu=20.0)],
                              tls=[("bugsink.example.com", 89 - i, False, "")], routes=[("bugsink.example.com", 200, 140)]))
    samples.append(sample(impact, h, mem_avail=0.3 * GiB, disk_used_pct=100.0, load=6.0, cpu=200.0, images=4 * GiB, volumes=67 * GiB,
                          containers=[cs("mysql-bugsink", "bugsink", 530 * MiB, health="unhealthy"), cs("web-bugsink", "bugsink", 900 * MiB, cpu=180.0)],
                          signals=[("disk_write_error", "mysql-bugsink", 12), ("health_unhealthy", "mysql-bugsink", 1), ("proxy_5xx", "web-bugsink", 340)],
                          routes=[("bugsink.example.com", 502, 30000)]))
    logs = [lg(impact, "mysql-bugsink", "Disk is full writing './binlog.000063' (OS errno 28 - No space left on device). Waiting for someone to free space... Retry in 60 seconds."),
            lg(impact, "web-bugsink", "snappea: 800+ tasks queued")]
    incident(id="INC-05", source=("https://github.com/coollabsio/coolify/issues/10626", "Bugsink template uses MySQL with binary logging enabled, filling disk", "2026-06-10"),
             cls="Disk full: volume and DB data", impact_at=ts(impact), impact="MySQL halts on ENOSPC, app unresponsive, proxy 502",
             preventable=True,
             reason="create 요청에 binlog 보존 설정 없는 mysql:latest가 보이고, 볼륨 증가 추세가 몇 주 앞서 보인다",
             summary="A one-click Bugsink service (web + MySQL) filled an 80 GB disk in about three weeks. MySQL binary logs grew to about 60 files of 1.1 GB. MySQL stopped writing (errno 28), the app stopped responding, the proxy returned 502. Mitigation: binlogs purged by hand; database later replaced.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Coolify v4.1.2", "Hetzner CPX22 2 vCPU/4 GB/80 GB, Ubuntu 24.04", "mysql:latest without --skip-log-bin or --binlog-expire-logs-seconds", "about 60 binlogs x 1.1 GB in 3 weeks", "errno 28 log line, 800+ queued tasks, CPU 200%, 502"],
                         "reconstructed": ["service container names, env names, healthcheck, volume name"],
                         "synthetic": ["daily growth curve", "IPs and domain", "impact time"]})


# INC-06 coolify#6656 -------------------------------------------------------
def inc06():
    h = host("vps-8g", 8, 4, 160, ["203.0.113.66"], [], "coolify", "4.0.0-beta.420.6",
             daemon_log_max=10 * MiB, daemon_log_file=3, docker="27.5.1", os="Ubuntu 24.04.3")
    t0 = T("2025-09-19T18:00:00Z")
    helper = ctr(h, "rk8s0w4go0ks8c", "coolify-helper", "ghcr.io/coollabsio/coolify-helper", "1.0.11", platform=True,
                 restart="no", networks=["coolify"], mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", False), ("bind", "/data/coolify/applications", "/artifacts", False)])
    creates = [create(t0, helper, deploy_id="d-next-88", path="platform-ui", trigger="redeploy")]
    neighbours = [cs("site-a", "site-a", 380 * MiB), cs("site-b", "site-b", 410 * MiB), cs("coolify", "coolify", 450 * MiB, platform=True),
                  cs("coolify-db", "coolify-db", 120 * MiB, platform=True)]
    samples = []
    mem = [4.4, 4.3, 3.1, 1.6, 0.35, 0.09]
    impact = t0 + timedelta(minutes=5)
    for i, m in enumerate(mem):
        t = t0 + timedelta(minutes=i)
        samples.append(sample(t, h, mem_avail=m * GiB, disk_used_pct=41.0, load=[0.8, 2.1, 6.5, 19, 44, 71][i], cpu=[10, 60, 95, 99, 100, 100][i],
                              images=22 * GiB, build_cache=9 * GiB, volumes=6 * GiB, dockerd=[0.3, 0.5, 1.6, 2.9, 3.6, 3.7][i] * GiB,
                              containers=neighbours + [cs("rk8s0w4go0ks8c", "coolify-helper", 60 * MiB, platform=True, since=i)],
                              signals=[("proxy_timeout", "coolify", 15)] if i == 5 else [],
                              routes=[("coolify.example.com", 504 if i == 5 else 200, 30000 if i == 5 else 90)]))
    logs = [lg(t0 + timedelta(seconds=20), "rk8s0w4go0ks8c", "nixpacks build: restoring cache /app/.next/cache"),
            lg(t0 + timedelta(minutes=1), "rk8s0w4go0ks8c", "#12 [stage-0 9/11] RUN npm run build"),
            lg(impact, "host", "top: node (next build) RES 3.6g; load average 71.2"),
            lg(impact, "coolify-proxy", "504 Gateway Timeout coolify.example.com")]
    incident(id="INC-06", source=("https://github.com/coollabsio/coolify/issues/6656", "Next.js rebuild consumes all memory and crashes Coolify server", "2025-09-20"),
             cls="OOM: build", impact_at=ts(impact), impact="server unresponsive, dashboard 504",
             preventable=True,
             reason="컨테이너 Gate로는 못 막는다(빌드 메모리는 BuildKit 안에서 쓰여 authz 범위 밖). 다만 swap 없는 호스트를 잡는 Baseline이나 빌드 중 메모리 압박 Guard는 피해 전에 걸릴 수 있다. 경계 사례다",
             summary="A Next.js redeploy (Nixpacks, with build cache) used about 3.6 GB in the build step on an 8 GB server without swap. Load average rose above 70 and the Coolify dashboard returned 504 until the build process was killed. A deploy without cache did not show the problem.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Coolify v4.0.0-beta.420.6", "8 GB RAM, no swap", "node build ~3.6 GB, load > 70, dashboard Gateway Timeout", "with-cache rebuild only", "Nixpacks (comment)"],
                         "reconstructed": ["build runs from the coolify-helper container through the docker socket", "memory sits in the BuildKit build, not in a container visible to docker ps"],
                         "synthetic": ["minute-by-minute memory and load curve (the post gives only end values)", "neighbour sites", "CPU count, disk"]})


# INC-07 dokploy#3492 -------------------------------------------------------
def inc07():
    h = host("vps-4g", 4, 2, 80, ["203.0.113.34"], [], "dokploy", "v0.26.x (unknown)", docker="28.1.1")
    t0 = T("2026-01-20T22:30:00Z")
    def api(i, hc):
        return ctr(h, f"api-{i}", "api", "ghcr.io/user/api", f"dev{i}", labels={"dokploy.managed": "true"},
                   env=["PORT", "DATABASE_URL"], networks=["dokploy-network"], hc=hc,
                   routes=[("api.example.dev", True, "letsencrypt", 8000)])
    creates = [create(t0 + timedelta(minutes=10 * i), api(i, {"test": ["CMD-SHELL", "wget -qO- localhost:8000/health || exit 1"], "interval_seconds": [30, 2, 1][i], "timeout_seconds": 1, "retries": 3}),
                      deploy_id=f"d-api-{i}", path="platform-ui", trigger="redeploy", known_hosts=["api.example.dev"],
                      peak=350 * MiB, deploys=6, dns=[("api.example.dev", ["203.0.113.34"])]) for i in range(3)]
    samples = []
    impact = t0 + timedelta(minutes=48)
    rss = [0.3, 0.3, 0.35, 0.4, 0.6, 1.0, 1.5, 2.1, 2.7, 3.2, 3.6]
    for i, r in enumerate(rss):
        t = t0 + timedelta(minutes=30 + 2 * i)
        avail = max(0.04, 3.1 - r) * GiB
        samples.append(sample(t, h, mem_avail=avail, disk_used_pct=38.0, load=[0.5, 0.5, 0.5, 0.5, 1, 2, 4, 7, 11, 15, 22][i],
                              cpu=min(100.0, 10 + i * 9), images=8 * GiB, volumes=2 * GiB,
                              containers=[cs("api-2", "api", r * GiB, since=10 + 2 * i, cpu=min(100.0, 20 + i * 8)),
                                          cs("dokploy", "dokploy", 300 * MiB, platform=True), cs("dokploy-postgres", "dokploy-postgres", 90 * MiB, platform=True)],
                              signals=[("proxy_timeout", "dokploy", 4)] if i >= 9 else [],
                              routes=[("api.example.dev", 200 if i < 9 else 504, 90 if i < 9 else 30000)]))
    logs = [lg(impact, "host", "sshd: login takes > 60 s; kernel: Out of memory: Killed process (node) total-vm..., anon-rss...")]
    incident(id="INC-07", source=("https://github.com/Dokploy/dokploy/discussions/3492", "Dokploy unreachable due to server out of memory", "2026-01-21"),
             cls="OOM: app memory leak or runaway", impact_at=ts(impact), impact="host out of memory, Dokploy and SSH unreachable",
             preventable=True,
             reason="메모리 한도 없는 앱 컨테이너가 create 요청에 보인다. 한도 Gate가 배포 시점에 걸린다",
             summary="While a user changed health check settings on an app (several redeploys within an hour), one container grew until the host ran out of memory. CPU 100%, Dokploy UI unreachable, SSH barely worked; restarting did not help because the container came back and grew again.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["out of memory and 100% CPU", "SSH barely works", "user was changing health checks", "Dokploy"],
                         "reconstructed": ["the runaway container had no memory limit (Dokploy applications default to no limit)"],
                         "synthetic": ["host size, app image, health check values, memory curve, times", "most of this record; the post has four sentences"]})


# INC-08 dokku#5552 ---------------------------------------------------------
def inc08():
    h = host("vps-2g", 2, 1, 50, ["203.0.113.52"], [], "dokku", "0.29.x (unknown)", docker="20.10.21", os="Ubuntu 22.04")
    t0 = T("2022-12-27T08:00:00Z")
    c = ctr(h, "laravel.web.1", "laravel", "dokku/laravel", "latest", labels={"com.dokku.app-name": "laravel"},
            env=["APP_KEY", "DB_HOST", "DB_PASSWORD", "QUEUE_CONNECTION"], networks=["bridge"],
            routes=[("app.example.com", True, "letsencrypt", 5000)])
    creates = [create(t0, c, deploy_id="d-laravel-12", path="git-push", known_hosts=["app.example.com"], peak=190 * MiB, deploys=1,
                      dns=[("app.example.com", ["203.0.113.52"])])]
    samples = []
    impact = t0 + timedelta(hours=7)
    for t in span(t0, impact + timedelta(minutes=30), timedelta(minutes=30)):
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=0.9 * GiB, disk_used_pct=44.0, load=0.4, cpu=6.0, images=7 * GiB, volumes=1 * GiB,
                              containers=[cs("laravel.web.1", "laravel", 185 * MiB, since=int((t - t0).total_seconds() / 60)), cs("mysql", "mysql", 300 * MiB)],
                              signals=[("proxy_timeout", "laravel.web.1", 22)] if bad else [],
                              routes=[("app.example.com", 504 if bad else 200, 60000 if bad else 180)]))
    logs = [lg(impact, "nginx", "upstream timed out (110: Connection timed out) while reading response header from upstream"),
            lg(impact + timedelta(hours=1), "operator", "dokku ps:restart laravel; works again")]
    incident(id="INC-08", source=("https://github.com/dokku/dokku/discussions/5552", "Laravel application on dokku keeps timing out after some time", "2022-12-28"),
             cls="OOM: app memory leak or runaway / unknown", impact_at=ts(impact), impact="every request times out until restart",
             preventable=False,
             reason="원인이 불명이고 피해 전에 기록에 보이는 신호가 없다. 재시작 Guard는 피해 뒤의 완화일 뿐이다",
             summary="A Laravel app on Dokku starts timing out every few hours to a day. A restart fixes it each time. No error was identified.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Laravel on Dokku", "times out after a few hours to a day", "ps:restart fixes it", "no further information"],
                         "reconstructed": [],
                         "synthetic": ["all metrics (flat), host size, 7 h interval, log lines"]})


# INC-09 coolify#12412 ------------------------------------------------------
def inc09():
    h = host("arm-vps", 4, 2, 80, ["198.51.100.120"], [], "coolify", "4.5.3", daemon_log_max=10 * MiB, daemon_log_file=3,
             docker="28.5.1", os="Ubuntu 24.04.5 (ARM64)")
    t0 = T("2026-11-01T07:20:00Z")
    lab = {"coolify.managed": "true", "coolify.serviceId": "umami"}
    pg = ctr(h, "postgresql-umami", "umami", "postgres", "16-alpine", service="postgresql", labels=lab,
             env=["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"], networks=["umami_default"],
             mounts=[("volume", "umami_postgresql-data", "/var/lib/postgresql/data", False)],
             hc={"test": ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"], "interval_seconds": 5, "timeout_seconds": 20, "retries": 10})
    um = ctr(h, "umami-umami", "umami", "ghcr.io/umami-software/umami", "postgresql-latest", service="umami", labels=lab,
             env=["SERVICE_URL_UMAMI_3000", "DATABASE_URL", "DATABASE_TYPE", "APP_SECRET"], networks=["umami_default", "coolify"],
             hc={"test": ["CMD-SHELL", "curl -f http://127.0.0.1:3000/api/heartbeat"], "interval_seconds": 5, "timeout_seconds": 20, "retries": 10},
             routes=[("umami.example.com", True, "letsencrypt", 3000)])
    creates = [create(t0, pg, deploy_id="d-umami-1", path="platform-ui"),
               create(t0 + timedelta(seconds=12), um, deploy_id="d-umami-1", path="platform-ui",
                      dns=[("umami.example.com", ["198.51.100.120"])])]
    samples = []
    impact = t0 + timedelta(minutes=1)
    for i in range(6):
        t = t0 + timedelta(minutes=i)
        samples.append(sample(t, h, mem_avail=2.6 * GiB, disk_used_pct=22.0, images=5 * GiB, volumes=0.2 * GiB,
                              containers=[cs("postgresql-umami", "umami", 40 * MiB, health="healthy", since=i),
                                          cs("umami-umami", "umami", 120 * MiB, status="restarting", health="starting", restarts=min(6 * i, 30), exit_code=1, since=i)],
                              signals=[("container_die_nonzero", "umami-umami", 6), ("container_restart", "umami-umami", 6)] if i else [],
                              routes=[("umami.example.com", 502 if i else 0, 20)]))
    logs = [lg(t0 + timedelta(seconds=25), "umami-umami", "✓ DATABASE_URL is defined. ✓ Database connection successful. ✗ Invalid `prisma.$queryRaw()` invocation: Raw query failed. Code: `3D000`. Message: `database \"<generated postgres user>\" does not exist`"),
            lg(t0 + timedelta(seconds=25), "umami-umami", "ERROR: \"check-db\" exited with 1.")]
    incident(id="INC-09", source=("https://github.com/coollabsio/coolify/issues/12412", "umami one-click service keeps restarting, database does not exist", "2026-11-01"),
             cls="Crash loop after deploy", impact_at=ts(impact), impact="new service never becomes healthy",
             preventable=False,
             reason="원인은 env 값(빈 POSTGRES_DB)인데 기록은 env 이름만 담는다. 첫 배포라 되돌릴 이전 상태도 없다",
             summary="A fresh one-click umami deploy restarts in a loop. Postgres is healthy; umami exits 1 because the database URL ends without a database name and Postgres falls back to the user name. Workaround: set POSTGRES_DB and restart.",
             host=h, creates=creates, events=[ev(t0 + timedelta(seconds=26), "die", "umami-umami", exitCode=1)], samples=samples, logs=logs,
             provenance={"source": ["Coolify v4.5.3", "ARM64 Ubuntu 24.04.5", "postgres healthy, umami restarting", "error text", "POSTGRES_DB empty, DATABASE_URL ends with /$POSTGRES_DB"],
                         "reconstructed": ["service container names, health checks, image tags from the template"],
                         "synthetic": ["host size, IPs, timings"]})


# INC-10 coolify#12408 ------------------------------------------------------
def inc10():
    h = host("drupal-vps", 8, 4, 160, ["203.0.113.140"], [], "coolify", "4.5.3", daemon_log_max=10 * MiB, daemon_log_file=3,
             docker="28.5.1", os="Ubuntu 24.04.5")
    t0 = T("2026-10-31T13:00:00Z")
    lab = COOLIFY_LABELS("drupal")
    d = ctr(h, "drupal-app", "drupal", "drupal", "11-apache", service="drupal", labels=lab,
            env=["TRUSTED_HOST_PATTERNS", "DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD", "HASH_SALT"], networks=["drupal_default", "coolify"],
            mounts=[("volume", "drupal_files", "/var/www/html/sites/default/files", False)],
            routes=[("www.example.com", True, "letsencrypt", 80)])
    creates = [create(t0 - timedelta(days=20), copy.deepcopy(d), deploy_id="d-drupal-30", path="platform-ui", known_hosts=["www.example.com"], peak=600 * MiB, deploys=1,
                      dns=[("www.example.com", ["203.0.113.140"])]),
               create(t0, d, deploy_id="d-drupal-31", path="platform-ui", trigger="redeploy", known_hosts=["www.example.com"],
                      peak=600 * MiB, deploys=1, recreates=True, dns=[("www.example.com", ["203.0.113.140"])])]
    samples = []
    impact = t0 + timedelta(minutes=2)
    for i in range(-2, 5):
        t = t0 + timedelta(minutes=2 * i)
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=5 * GiB, disk_used_pct=35.0, images=9 * GiB, volumes=12 * GiB,
                              containers=[cs("drupal-app", "drupal", 420 * MiB, since=max(0, 2 * i)), cs("drupal-db", "drupal", 600 * MiB)],
                              signals=[("container_die_nonzero", "drupal-app", 1)] if i == 0 else [],
                              routes=[("www.example.com", 400 if bad else 200, 40)]))
    logs = [lg(t0 - timedelta(hours=1), "coolify", "Coolify upgraded 4.4.7 -> 4.5.3"),
            lg(impact, "drupal-app", "The provided host name is not valid for this server.")]
    incident(id="INC-10", source=("https://github.com/coollabsio/coolify/issues/12408", "After upgrading to 4.5.x, backslashes in existing variables are doubled", "2026-10-31"),
             cls="Bad env / secret", impact_at=ts(impact), impact="every request returns 400 after redeploy",
             preventable=False,
             reason="바뀐 것은 env 값의 escape뿐이고 기록은 env 이름만 담는다. spec은 이전과 같아(recreates_verified) Gate가 볼 차이가 없다",
             summary="After a platform upgrade (4.4.7 -> 4.5.3) and a redeploy without changes, a Drupal site rejects every request with 'The provided host name is not valid'. An env var containing a backslash reached the container with the backslash doubled. Nothing in the deploy log said so.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Coolify 4.4.7 -> 4.5.3", "TRUSTED_HOST_PATTERNS doubled backslash", "error text", "Docker Compose application"],
                         "reconstructed": ["drupal image and service layout", "HTTP 400 for untrusted host"],
                         "synthetic": ["host, IPs, timings, other env names"]})


# INC-11 coolify#11257 ------------------------------------------------------
def inc11():
    h = host("apps-server", 16, 8, 320, ["203.0.113.200"], [], "coolify", "4.3.1", daemon_log_max=10 * MiB, daemon_log_file=3,
             docker="28.3.2", os="Ubuntu 24.04.4")
    t0 = T("2026-08-12T10:00:00Z")
    app = ctr(h, "proj7-web", "proj7", "z0x9c8v7b6n5m4", "e44f1aa", labels=COOLIFY_LABELS("proj7"), env=["NODE_ENV", "API_URL"],
              networks=["coolify"], routes=[("proj7.example.com", True, "letsencrypt", 3000)])
    creates = [create(t0, app, deploy_id="d-proj7-19", path="webhook", known_hosts=["proj7.example.com"], peak=300 * MiB, deploys=5,
                      dns=[("proj7.example.com", ["203.0.113.200"])])]
    hosts_ = [f"proj{i}.example.com" for i in (3, 7, 12, 21)]
    samples = []
    impact = t0 + timedelta(minutes=3)
    for i in range(-2, 8):
        t = t0 + timedelta(minutes=i * 1.5)
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=7 * GiB, disk_used_pct=52.0, load=1.5, cpu=20.0, images=60 * GiB, volumes=40 * GiB, dockerd=600 * MiB,
                              containers=[cs("proj7-web", "proj7", 280 * MiB, since=max(0, int(i * 1.5))), cs("coolify-proxy", "coolify-proxy", 210 * MiB, platform=True, cpu=15.0)],
                              signals=[("proxy_timeout", "coolify-proxy", 120)] if bad else ([("container_die_nonzero", "proj7-web", 1)] if i == 0 else []),
                              routes=[(x, 504 if bad and x in ("proj7.example.com", "proj12.example.com") else 200, 30000 if bad and x in ("proj7.example.com", "proj12.example.com") else 70) for x in hosts_],
                              proxy=(0, 0)))
    logs = [lg(impact, "coolify-proxy", '"GET / HTTP/2.0" 504 15 "-" "-" ... "proj7@docker" "http://10.0.1.44:3000" 30001ms'),
            lg(impact + timedelta(minutes=20), "operator", "docker restart coolify-proxy; all sites OK")]
    incident(id="INC-11", source=("https://github.com/coollabsio/coolify/discussions/11257", "Deployment sometimes causes 504 Gateway Timeout", "2026-08-13"),
             cls="Proxy 502 / routing", impact_at=ts(impact), impact="deployed project and unrelated projects return 504 until proxy restart",
             preventable=False,
             reason="원인이 불명이고 같은 배포가 대부분 정상이다. 피해 전 신호가 기록에 없다. 프록시 재시작 Guard는 피해 뒤 완화다",
             summary="On a server with 40+ projects, some deploys are followed by 504 Gateway Timeout on the deployed project and sometimes on unrelated projects. Restarting the proxy fixes it until it happens again. Not every deploy triggers it.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Coolify v4.3.1", "Traefik v3.6", "40+ projects on a separate attached server", "504 after some deploys, proxy restart fixes it", "Ubuntu 24.04.4"],
                         "reconstructed": [],
                         "synthetic": ["host size, project names, which projects 504, timings, access log line"]})


# INC-12 caprover#1465 ------------------------------------------------------
def inc12():
    h = host("caprover-1", 2, 1, 50, ["203.0.113.31"], [], "caprover", "1.10.x (unknown)", docker="20.10.17", os="Ubuntu 20.04")
    t0 = T("2022-07-10T00:00:00Z")
    impact = T("2022-07-12T00:00:00Z")
    hosts_ = ["captain.root.example", "blog.root.example", "api.root.example"]
    samples = []
    for t in span(t0, impact + timedelta(hours=12), timedelta(hours=6)):
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=0.8 * GiB, disk_used_pct=48.0, images=9 * GiB, volumes=3 * GiB,
                              containers=[cs("captain-captain.1", "captain", 220 * MiB, platform=True), cs("srv-captain--blog.1", "blog", 150 * MiB)],
                              signals=[("dns_resolution_error", "", 40)] if bad else [],
                              tls=[(x, 52, False, "NXDOMAIN" if bad else "") for x in hosts_],
                              routes=[(x, 0 if bad else 200, 0 if bad else 90) for x in hosts_]))
    logs = [lg(impact, "probe", "dig blog.root.example -> NXDOMAIN (registrar: domain expired)")]
    incident(id="INC-12", source=("https://github.com/caprover/caprover/discussions/1465", "My root domain has expired", "2022-07-13"),
             cls="Dependency / external outage", impact_at=ts(impact), impact="all apps and the dashboard unreachable by name",
             preventable=False,
             reason="도메인 등록 만료는 외부 레지스트라 상태다. 기록에 만료일 사실이 없고 서버가 강제할 조치도 없다",
             summary="The root domain of a CapRover install expired and could not be renewed. All apps and the dashboard, which use subdomains of that root, became unreachable. Workaround: hosts file entry to reach the dashboard and change the root domain.",
             host=h, creates=[], events=[], samples=samples, logs=logs,
             provenance={"source": ["root domain expired, could not renew", "apps unreachable", "hosts file workaround"],
                         "reconstructed": [],
                         "synthetic": ["all metrics, names, dates other than the post date"]})


# INC-13 dokploy#2789 -------------------------------------------------------
def inc13():
    h = host("dokploy-ir", 4, 2, 80, ["203.0.113.90"], [], "dokploy", "v0.25.x (unknown)", docker="28.0.1")
    t0 = T("2025-10-07T09:00:00Z")
    impact = T("2025-10-07T12:00:00Z")
    samples = []
    for t in span(t0, impact + timedelta(hours=2), timedelta(hours=1)):
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=2.2 * GiB, disk_used_pct=40.0, images=10 * GiB, volumes=4 * GiB,
                              containers=[cs("dokploy", "dokploy", 320 * MiB, platform=True), cs("shop", "shop", 260 * MiB)],
                              signals=[],
                              routes=[("panel.example.ir", 200, 140), ("shop.example.ir", 200, 150)]))
    logs = [lg(impact, "dokploy", "websocket /docker-container-logs: upgrade failed (HTTP 400 from upstream)"),
            lg(impact, "dokploy", "Domain resolves to <cdn-ip> but should point to 203.0.113.90")]
    incident(id="INC-13", source=("https://github.com/Dokploy/dokploy/discussions/2789", "Can't access container logs or shell after putting my domain behind CDN", "2025-10-08"),
             cls="Dependency / external outage", impact_at=ts(impact), impact="panel logs, shell and deploy logs unavailable",
             preventable=False,
             reason="바뀐 것은 플랫폼 밖의 DNS와 CDN 설정이다. 그 전에 플랫폼이 보는 create나 지표 변화가 없다",
             summary="After the user put the domain behind a CDN, the Dokploy panel can no longer stream container logs, open a shell, or show deploy logs. Sites still answer. The domain check says the domain resolves to the CDN IP.",
             host=h, creates=[], events=[], samples=samples, logs=logs,
             provenance={"source": ["CDN in front", "logs, shell, deploy logs broken", "domain check message"],
                         "reconstructed": ["websocket upgrade failure as the mechanism (answer comment)"],
                         "synthetic": ["metrics, names, times"]})


# INC-14 caprover#2357 ------------------------------------------------------
def inc14():
    h = host("caprover-2", 2, 2, 60, ["203.0.113.57"], [], "caprover", "1.14.0", docker="29.0.2", os="Ubuntu (unknown)")
    t0 = T("2025-11-19T19:30:00Z")
    impact = T("2025-11-19T20:22:00Z")
    samples = []
    for t in span(t0, impact + timedelta(minutes=30), timedelta(minutes=10)):
        bad = t >= impact
        samples.append(sample(t, h, mem_avail=0.9 * GiB, disk_used_pct=51.0, images=11 * GiB,
                              containers=[cs("captain-captain.1", "captain", 200 * MiB, platform=True, status="restarting" if bad else "running", restarts=6 if bad else 0, exit_code=1 if bad else 0),
                                          cs("srv-captain--web.1", "web", 180 * MiB)],
                              signals=[("docker_api_error", "captain-captain.1", 30), ("container_restart", "captain-captain.1", 6)] if bad else [],
                              routes=[("captain.example.org", 500 if bad else 200, 50)]))
    logs = [lg(impact - timedelta(minutes=10), "host", "apt upgrade: docker-ce 5:29.0.2 installed; dockerd restarted"),
            lg(impact, "captain-captain.1", "Error: (HTTP code 400) unexpected - client version 1.43 is too old. Minimum supported API version is 1.44, please upgrade your client to a newer version")]
    incident(id="INC-14", source=("https://github.com/caprover/caprover/discussions/2357", "Upgraded docker with apt upgrade and Caprover giving internal server error and restarting", "2025-11-19"),
             cls="Host / runtime drift", impact_at=ts(impact), impact="platform restarts in a loop with API version errors",
             preventable=False,
             reason="원인은 플랫폼 밖 호스트 패키지 업그레이드다. daemon 버전 변화는 업그레이드 순간에야 보이고, 그때가 피해 시점이다",
             summary="After apt upgrade moved Docker to 29.0.2, the CapRover platform container keeps restarting with 'client version 1.43 is too old. Minimum supported API version is 1.44'.",
             host=h, creates=[], events=[ev(impact - timedelta(minutes=10), "daemon_restart", "", version="29.0.2")], samples=samples, logs=logs,
             provenance={"source": ["apt upgrade", "Docker 29.0.2", "CapRover 1.14.0", "API version error text", "restart loop"],
                         "reconstructed": [],
                         "synthetic": ["host size, times, neighbour app"]})


# INC-15 dokploy#3023 -------------------------------------------------------
def inc15():
    h = host("private-vps", 4, 2, 80, [], ["10.8.0.5"], "dokploy", "v0.24.x (unknown)", docker="28.0.4")
    issued = T("2025-08-15T10:00:00Z")
    expiry = issued + timedelta(days=90)
    c = ctr(h, "site", "site", "ghcr.io/user/site", "a1b2c3d", labels={"dokploy.managed": "true"}, env=["NODE_ENV"],
            networks=["dokploy-network"], routes=[("site.example.dev", True, "letsencrypt", 3000)])
    creates = [create(issued, c, deploy_id="d-site-3", path="platform-ui", known_hosts=[], deploys=1,
                      dns=[("site.example.dev", ["10.8.0.5"])], http01=False)]
    samples, logs = [], []
    for t in span(T("2025-10-01T10:00:00Z"), expiry + timedelta(days=1), timedelta(days=1)):
        days = (expiry - t).days
        renewing = days <= 30
        samples.append(sample(t, h, mem_avail=2.4 * GiB, disk_used_pct=30.0, images=6 * GiB,
                              containers=[cs("site", "site", 150 * MiB), cs("dokploy-traefik", "dokploy-traefik", 70 * MiB, platform=True)],
                              signals=[("acme_failure", "dokploy-traefik", 1)] if renewing else [],
                              tls=[("site.example.dev", days, False, "")],
                              routes=[("site.example.dev", 200 if days >= 0 else 0, 80)]))
    logs = [lg(issued + timedelta(days=60), "dokploy-traefik", 'ERR Error renewing certificate from LE: {site.example.dev []} error="... acme: error: 400 :: urn:ietf:params:acme:error:connection :: Timeout during connect (likely firewall problem)" providerName=letsencrypt.acme'),
            lg(expiry, "browser", "certificate expired")]
    incident(id="INC-15", source=("https://github.com/Dokploy/dokploy/discussions/3023", "My site used to work with HTTPS, but now it shows certificate expired", "2025-11-15"),
             cls="Cert expiry / ACME failure", impact_at=ts(expiry), impact="certificate expired, browsers refuse the site",
             preventable=True,
             reason="80번 포트가 외부에서 닫힌 사실이 도메인 생성 시점에 보이고(사전 검사 Gate), 남은 일수 probe도 만료 몇 주 전에 걸린다",
             summary="A site behind Traefik with a Let's Encrypt HTTP-01 resolver ran for about three months, then browsers showed 'certificate expired'. The server has only a private IP behind a VPN; port 80 is not reachable from the internet, so every renewal attempt failed silently. Fix: switch to the DNS-01 challenge.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["private VPS, no public ports incl. 80", "HTTP challenge by default", "worked ~3 months then expired", "fix: DNS challenge"],
                         "reconstructed": ["Let's Encrypt renews 30 days before expiry and the failures are logged by Traefik"],
                         "synthetic": ["issue date, IPs, image, ACME error text"]})


# INC-16 dokploy#3724 -------------------------------------------------------
def inc16():
    h = host("new-server", 4, 2, 80, ["203.0.113.40"], [], "dokploy", "v0.27.x (unknown)", docker="28.4.0")
    t0 = T("2026-02-10T09:00:00Z")
    c = ctr(h, "app-web", "app", "ghcr.io/user/app", "9e8d7c6", labels={"dokploy.managed": "true"}, env=["NODE_ENV", "DATABASE_URL"],
            networks=["dokploy-network"], routes=[("app.example.com", True, "letsencrypt", 3000)])
    creates = [create(t0, c, deploy_id="d-app-1", path="platform-ui", trigger="deploy", known_hosts=[], deploys=1,
                      dns=[("app.example.com", ["198.51.100.7"])], http01=True)]
    impact = t0 + timedelta(minutes=2)
    samples = []
    for i, t in enumerate(span(t0, t0 + timedelta(hours=6), timedelta(hours=1))):
        samples.append(sample(t, h, mem_avail=2.8 * GiB, disk_used_pct=25.0, images=4 * GiB,
                              containers=[cs("app-web", "app", 140 * MiB, since=60 * i), cs("dokploy-traefik", "dokploy-traefik", 60 * MiB, platform=True)],
                              signals=[("acme_failure", "dokploy-traefik", 1)] if i == 0 else [],
                              tls=[("app.example.com", 0, True, "TRAEFIK DEFAULT CERT")],
                              routes=[("app.example.com", 200, 60)]))
    logs = [lg(t0 + timedelta(minutes=1), "dokploy-traefik", 'ERR Unable to obtain ACME certificate for domains error="... acme: error: 403 :: urn:ietf:params:acme:error:unauthorized :: 198.51.100.7: Invalid response from http://app.example.com/.well-known/acme-challenge/..." domains=["app.example.com"]'),
            lg(t0 + timedelta(hours=2), "operator", "DNS A record fixed to 203.0.113.40; saved domain again in UI; no certificate"),
            lg(t0 + timedelta(hours=6), "operator", "docker restart dokploy-traefik; certificate issued in 30 s")]
    incident(id="INC-16", source=("https://github.com/Dokploy/dokploy/issues/3724", "HTTPS certificate never issued after DNS correction, Traefik ACME retry gap", "2026-02-16"),
             cls="Cert expiry / ACME failure", impact_at=ts(impact), impact="site serves the proxy default certificate; HTTPS broken",
             preventable=True,
             reason="도메인을 붙이는 배포 시점에 DNS가 다른 IP를 가리키는 사실이 보인다. DNS 사전 검사 Gate가 먼저 걸린다. 단 Dokploy는 도메인을 파일 설정으로 쓰므로 authz가 아니라 플랫폼 경로(E1)에서 걸린다",
             summary="A domain was added with HTTPS while its DNS A record still pointed to another server. The ACME HTTP-01 challenge failed once and the proxy never retried, even after DNS was fixed and the domain saved again. A proxy restart issued the certificate within 30 seconds.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["DNS pointed to a wrong IP when the domain was added", "Traefik does not retry failed challenges", "saving the domain again does nothing", "proxy restart fixes it"],
                         "reconstructed": ["the domain add is recorded as a deploy with the route in the container spec; in Dokploy the route lives in a Traefik file config"],
                         "synthetic": ["IPs, times, image"]})


# INC-17 dokploy#5074 -------------------------------------------------------
def inc17():
    h = host("dokploy-1", 8, 4, 160, ["203.0.113.74"], [], "dokploy", "v0.29.13", docker="28.3.3")
    t0 = T("2026-08-13T15:00:00Z")
    c = ctr(h, "myapp-web-1", "myapp", "myapp-web", "latest", service="web", labels={"com.docker.compose.project": "myapp", "dokploy.managed": "true"},
            env=["NODE_ENV", "PORT", "DATABASE_URL"], networks=["dokploy-network", "myapp_default"],
            routes=[("app.example.com", True, "letsencrypt", 3001)])
    creates = [create(t0, c, deploy_id="d-myapp-9", path="webhook", trigger="deploy", known_hosts=["app.example.com"], peak=210 * MiB, deploys=9,
                      dns=[("app.example.com", ["203.0.113.74"])])]
    impact = t0 + timedelta(minutes=1)
    samples = []
    for i in range(6):
        t = t0 + timedelta(minutes=i)
        samples.append(sample(t, h, mem_avail=5 * GiB, disk_used_pct=33.0, images=12 * GiB,
                              containers=[cs("myapp-web-1", "myapp", 190 * MiB, health="none", since=i)],
                              signals=[("proxy_5xx", "myapp-web-1", 40)] if i >= 1 else [],
                              routes=[("app.example.com", 502 if i >= 1 else 0, 3)]))
    logs = [lg(t0 + timedelta(seconds=4), "myapp-web-1", "▲ Next.js 16.0.1 - Local: http://4f2a9c1d7e3b:3001 - Network: http://172.19.0.4:3001 ✓ Ready in 180ms"),
            lg(impact, "dokploy-traefik", '"GET / HTTP/2.0" 502 11 "-" "-" ... "myapp-web@docker" "http://10.0.1.12:3001"'),
            lg(impact, "operator", "from a container on dokploy-network: </dev/tcp/10.0.1.12/3001 -> connection refused")]
    incident(id="INC-17", source=("https://github.com/Dokploy/dokploy/issues/5074", "Next.js standalone on Compose + domain: Docker-injected HOSTNAME binds one of two networks", "2026-08-13"),
             cls="Proxy 502 / routing", impact_at=ts(impact), impact="permanent 502 after some deploys",
             preventable=True,
             reason="두 네트워크에 붙고 라우트가 있으며 HOSTNAME env가 없는 Next.js 컨테이너가 create 요청에 보인다. Gate가 배포 시점에 걸린다",
             summary="A Next.js standalone app deployed as a compose service with a domain returns 502 after some deploys and not others; the state lasts until the next deploy. The container is attached to two networks; the app listens on only one of its addresses and the proxy dials the other.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["Dokploy v0.29.13", "Next.js 16 standalone, node:22-slim", "two networks (dokploy-network + default)", "HOSTNAME not set in the image", "random 502, connection refused evidence", "workaround ENV HOSTNAME=0.0.0.0"],
                         "reconstructed": ["Next.js startup line format"],
                         "synthetic": ["IPs, host size, times"]})


# INC-18 dokploy#5156 -------------------------------------------------------
def inc18():
    h = host("ovh-vps", 8, 4, 160, ["51.68.0.10"], [], "dokploy", "v0.30.2", docker="28.3.3", os="Debian 13")
    t0 = T("2026-08-21T13:15:00Z")
    inj = ctr(h, "orch-key-inject-x7k2", "orch-key-inject-x7k2", "alpine", "3.20", labels={"com.docker.compose.project": "orch-key-inject-x7k2", "dokploy.managed": "true"},
              cmd=["sh", "-c", "echo <base64> | base64 -d | sh"], privileged=True, network_mode="none", networks=[],
              mounts=[("bind", "/", "/host", False)], restart="no")
    unit = copy.deepcopy(inj)
    unit["name"] = unit["app"] = "orch-unit-install-p3q9"
    unit["labels"]["com.docker.compose.project"] = "orch-unit-install-p3q9"
    creates = [create(t0 + timedelta(minutes=4, seconds=2), inj, deploy_id="d-orch-1", path="platform-api", trigger="deploy"),
               create(t0 + timedelta(minutes=4, seconds=50), unit, deploy_id="d-orch-2", path="platform-api", trigger="deploy")]
    impact = t0 + timedelta(minutes=4, seconds=6)
    samples = []
    for i, sec in enumerate([0, 180, 240, 246, 300, 600]):
        t = t0 + timedelta(seconds=sec)
        sig = []
        if sec == 180:
            sig = [("new_admin_account", "dokploy", 1)]
        if sec == 246:
            sig = [("auth_keys_changed", "", 1)]
        samples.append(sample(t, h, mem_avail=6 * GiB, disk_used_pct=12.0, cpu=100.0 if sec >= 600 else 4.0, load=4.0 if sec >= 600 else 0.2,
                              containers=[cs("dokploy", "dokploy", 300 * MiB, platform=True)], signals=sig))
    logs = [lg(t0 + timedelta(minutes=3), "dokploy", "admin account created (owner) from 51.68.xxx.x"),
            lg(impact, "host", "authorized_keys modified: /root/.ssh/authorized_keys (+ed25519 'dokploy')"),
            lg(impact + timedelta(seconds=4), "sshd", "Accepted publickey for root from 51.68.xxx.x"),
            lg(t0 + timedelta(minutes=10), "host", "systemd: Started docker-daemon.service; outbound pool.hashvault.pro")]
    incident(id="INC-18", source=("https://github.com/Dokploy/dokploy/issues/5156", "Crypto miner bot is scanning new Dokploy instances and compromises them", "2026-08-21"),
             cls="Security incident", impact_at=ts(impact), impact="attacker key written to root authorized_keys; host compromised",
             preventable=True,
             reason="privileged + 호스트 / 쓰기 bind mount 컨테이너 create가 키 주입 4초 전에 보인다. Gate가 막는다(공격자가 관리자 계정을 가져도 서버 규칙은 남는다)",
             summary="A fresh Dokploy install on a public VPS was taken over within minutes: an admin account was registered before the owner, then a compose deploy started a privileged alpine container with the host root mounted read-write, which added an SSH key to root's authorized_keys. Four seconds later the attacker logged in over SSH and installed a miner.",
             host=h, creates=creates, events=[ev(impact - timedelta(seconds=4), "create", "orch-key-inject-x7k2"), ev(impact - timedelta(seconds=3), "start", "orch-key-inject-x7k2")], samples=samples, logs=logs,
             provenance={"source": ["Dokploy v0.30.2 fresh install on OVH", "admin already existed", "orch-key-inject-<rand>: raw compose, alpine:3.20, privileged, network_mode none, /:/host:rw (comment)", "key injected, SSH login 4 s later", "miner via docker-daemon.service, pool.hashvault.pro", "orch-unit-install container (comment)"],
                         "reconstructed": ["compose deployed through the platform API with the stolen admin account"],
                         "synthetic": ["exact second offsets other than 4 s, host size, IP"]})


# INC-19 coolify#12699 ------------------------------------------------------
def inc19():
    h = host("cloud-vps", 4, 2, 80, ["203.0.113.153"], [], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.0.4")
    t0 = T("2026-11-20T10:00:00Z")
    lab = {"coolify.managed": "true", "coolify.serviceId": "pihole"}
    c = ctr(h, "pihole-pihole", "pihole", "pihole/pihole", "latest", service="pihole", labels=lab,
            env=["SERVICE_URL_PIHOLE_80", "TZ", "FTLCONF_webserver_api_password", "FTLCONF_dns_listeningMode"], networks=["pihole_default", "coolify"],
            mounts=[("volume", "pihole_etc", "/etc/pihole", False)], cap_add=["NET_ADMIN", "SYS_TIME", "SYS_NICE"],
            ports=[(53, "tcp", "", 53), (53, "udp", "", 53)],
            routes=[("pihole.example.com", True, "letsencrypt", 80)])
    creates = [create(t0, c, deploy_id="d-pihole-1", path="platform-ui", dns=[("pihole.example.com", ["203.0.113.153"])])]
    impact = t0 + timedelta(days=2)
    samples = []
    for i, t in enumerate(span(t0, impact, timedelta(hours=12))):
        samples.append(sample(t, h, mem_avail=2.7 * GiB, disk_used_pct=18.0, cpu=5.0 + 15 * i, load=0.2 + 0.4 * i,
                              containers=[cs("pihole-pihole", "pihole", 90 * MiB, cpu=4.0 + 14 * i)],
                              tls=[("pihole.example.com", 89, False, "")], routes=[("pihole.example.com", 200, 40)]))
    logs = [lg(t0 + timedelta(hours=20), "pihole-pihole", "Rate-limiting 45.xx.xx.xx for at least 57 seconds"),
            lg(impact, "provider", "abuse report: open DNS resolver on 203.0.113.153 used for amplification")]
    incident(id="INC-19", source=("https://github.com/coollabsio/coolify/issues/12699", "Pi-hole one-click service can be an open DNS resolver on a public server", "2026-11-27"),
             cls="Security incident", impact_at=ts(impact), impact="server runs an open resolver; provider abuse report",
             preventable=True,
             reason="공인 IP 서버에서 53번 포트를 모든 인터페이스에 publish하는 create 요청이 보인다. Gate가 배포 시점에 걸린다",
             summary="A Pi-hole one-click service on a public VPS published DNS port 53 (tcp and udp) on all interfaces. Within two days the server answered DNS for arbitrary internet clients and the provider sent an abuse report for an open resolver.",
             host=h, creates=creates, events=[], samples=samples, logs=logs,
             provenance={"source": ["template publishes 53/tcp and 53/udp on every interface", "FTLCONF_dns_listeningMode defaults to all", "Docker-published ports bypass ufw", "Coolify v4.7.9"],
                         "reconstructed": ["the whole deployment is hypothetical: the reporter found the problem by reading the template and did not deploy it"],
                         "synthetic": ["abuse timeline, CPU growth, rate-limit log line, IPs"]})


# INC-20 dokploy#6179 -------------------------------------------------------
def inc20():
    h = host("dokploy-cf", 8, 4, 160, [], ["192.168.1.20"], "dokploy", "v0.31.7", docker="29.1.0", os="Ubuntu 26.04.1")
    t0 = T("2026-12-01T18:00:00Z")
    upgrade = t0 + timedelta(minutes=10)
    impact = upgrade + timedelta(minutes=20)
    traefik = ctr(h, "dokploy-traefik", "dokploy-traefik", "traefik", "v3.8.0", platform=True, restart="always", networks=["dokploy-network"],
                  mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", True), ("bind", "/etc/dokploy/traefik/traefik.yml", "/etc/traefik/traefik.yml", False),
                          ("bind", "/etc/dokploy/traefik/dynamic", "/etc/dokploy/traefik/dynamic", False)],
                  ports=[(80, "tcp", "", 80), (443, "tcp", "", 443)])
    creates = [create(impact, traefik, deploy_id="d-traefik-upd", path="platform-internal", trigger="platform-upgrade")]
    hosts_ = ["app.example.com", "api.example.com", "docs.example.com"]
    samples = []
    for t in span(t0, impact + timedelta(minutes=10), timedelta(minutes=5)):
        broken_cfg = t >= upgrade
        down = t >= impact
        samples.append(sample(t, h, mem_avail=5 * GiB, disk_used_pct=40.0, images=15 * GiB,
                              containers=[cs("dokploy", "dokploy", 330 * MiB, platform=True, since=max(0, int((t - upgrade).total_seconds() / 60))),
                                          cs("dokploy-traefik", "dokploy-traefik", 80 * MiB, platform=True)],
                              signals=[("proxy_config_error", "dokploy-traefik", 1)] if broken_cfg else [],
                              routes=[(x, 404 if down else 200, 20) for x in hosts_],
                              proxy=(0 if down else 12, 1 if broken_cfg else 0)))
    logs = [lg(upgrade, "dokploy", "Removed the default dokploy.docker.localhost router"),
            lg(upgrade + timedelta(seconds=2), "dokploy-traefik", 'ERR Error occurred during watcher callback error="/etc/dokploy/traefik/dynamic/dokploy.yml: routers cannot be a standalone element (type map[string]*dynamic.Router)" providerName=file'),
            lg(impact, "dokploy-traefik", "traefik recreated (v3.8.0); file provider loaded 0 routers"),
            lg(impact, "cloudflared", "526 Invalid SSL certificate for all hostnames")]
    incident(id="INC-20", source=("https://github.com/Dokploy/dokploy/issues/6179", "dokploy.yml is written with an empty routers: {}, which makes Traefik ignore every dynamic config", "2026-12-01"),
             cls="Platform self-defect", impact_at=ts(impact), impact="after proxy restart every app returns 404/526",
             preventable=True,
             reason="깨진 동적 설정을 프록시가 거부한 오류가 재시작 20분 전부터 보인다. Guard가 설정 복구로 먼저 발화할 수 있다",
             summary="After a platform upgrade, the platform wrote an empty `routers: {}` into a proxy dynamic config file. The proxy rejected the file and kept the last good config in memory, logging an error. About 20 minutes later the proxy was recreated for an image update; it then loaded no file routers and every app returned 404 (526 behind Cloudflare).",
             host=h, creates=creates, events=[ev(impact, "destroy", "dokploy-traefik"), ev(impact, "create", "dokploy-traefik")], samples=samples, logs=logs,
             provenance={"source": ["Dokploy v0.31.7 upgraded from v0.31.4", "routers: {} written on startup", "Traefik error text", "domain changes ignored until restart; after restart 404 / 526 (comment: recreate ~20 min later)", "Cloudflare Tunnel to Traefik", "Ubuntu 26.04.1"],
                         "reconstructed": ["proxy API counters file_routers and config_errors"],
                         "synthetic": ["router count 12, app names, 5-minute sampling"]})


for f in [inc01, inc02, inc03, inc04, inc05, inc06, inc07, inc08, inc09, inc10,
          inc11, inc12, inc13, inc14, inc15, inc16, inc17, inc18, inc19, inc20]:
    f()


# ---------------------------------------------------------------- healthy corpus

HEALTHY_NOTES = """Synthetic healthy corpus. Seed 20261206. All hosts run Coolify (the target platform).
Hosts: 8. Two hosts had Docker before Coolify was installed, so install.sh skipped daemon log-opts (no rotation).
One host is private (LAN, no public IP) and uses a DNS-01 resolver. One data-heavy host sits at 83-86% disk.
The 2 GB host dips to 6-9% available memory for about 10 minutes during each build.
User app memory limits: about 40% set, the rest 0 (Coolify default limits_memory '0').
Health checks: about half of user apps. Platform containers (proxy, sentinel, railpack builder) appear in 4 records.
Each record: the creates of one deploy plus a 24 h metric window at 5-minute steps with the deploy at hour 10."""

HOSTS = [
    host("h-small", 2, 1, 40, ["192.0.2.11"], [], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.0.4"),
    host("h-std-a", 4, 2, 80, ["192.0.2.12"], [], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.1.2"),
    host("h-std-b", 8, 4, 160, ["192.0.2.13"], [], "coolify", "4.6.2", daemon_log_max=10 * MiB, daemon_log_file=3, docker="28.5.1"),
    host("h-big", 16, 8, 320, ["192.0.2.14"], [], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.1.2", swap_gib=4),
    host("h-predocker-a", 4, 2, 80, ["192.0.2.15"], [], "coolify", "4.5.3", daemon_log_max=0, docker="27.5.1"),
    host("h-predocker-b", 8, 4, 240, ["192.0.2.16"], [], "coolify", "4.7.9", daemon_log_max=0, docker="28.3.3", swap_gib=2),
    host("h-lan", 16, 4, 480, [], ["192.168.10.5"], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.1.2"),
    host("h-media", 8, 4, 1000, ["192.0.2.18"], [], "coolify", "4.7.9", daemon_log_max=10 * MiB, daemon_log_file=3, docker="29.0.4"),
]
HOST_BASE = {  # disk pct, mem available fraction
    "h-small": (52, 0.32), "h-std-a": (41, 0.45), "h-std-b": (63, 0.55), "h-big": (37, 0.62),
    "h-predocker-a": (58, 0.40), "h-predocker-b": (71, 0.50), "h-lan": (45, 0.70), "h-media": (84, 0.48),
}


def hc_http(port):
    return {"test": ["CMD-SHELL", f"curl -fsS http://127.0.0.1:{port}/health || exit 1"], "interval_seconds": 30, "timeout_seconds": 5, "retries": 3, "start_period_seconds": 10}


def build_healthy():
    rnd = random.Random(20261206)
    recs = []
    uid = lambda: "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(14))
    sha = lambda: "".join(rnd.choice("0123456789abcdef") for _ in range(7))

    # app templates: (kind, builder) -> list of (container-builder fn)
    def app_containers(kind, h, name, dom, multi_net):
        nets = ["coolify"] if not multi_net else [f"{name}_default", "coolify"]
        limited = rnd.random() < 0.4
        mem = rnd.choice([256, 512, 768, 1024, 2048]) * MiB if limited else 0
        hc = hc_http(3000) if rnd.random() < 0.5 else None
        lab = COOLIFY_LABELS(name)
        routes = [(dom, True, "letsencrypt" if h["public_ips"] else "letsencrypt-dns", 3000)]
        if kind == "node":
            return [ctr(h, f"{name}-{uid()[:6]}", name, uid(), sha(), labels=lab, env=["NODE_ENV", "PORT", "DATABASE_URL", "SESSION_SECRET"], networks=nets, mem=mem, hc=hc, routes=routes)]
        if kind == "next-hostname-env":
            return [ctr(h, f"{name}-web", name, uid(), sha(), service="web", labels=lab, env=["NODE_ENV", "HOSTNAME", "PORT", "NEXT_PUBLIC_API_URL"], networks=[f"{name}_default", "coolify"], mem=mem, hc=hc, routes=routes)]
        if kind == "next-hostname-dockerfile":
            # HOSTNAME=0.0.0.0 is set in the Dockerfile, so it is not in the create request env
            return [ctr(h, f"{name}-web", name, uid(), sha(), service="web", labels=lab, env=["NODE_ENV", "PORT", "NEXT_PUBLIC_API_URL"], networks=[f"{name}_default", "coolify"], mem=mem, hc=hc, routes=routes)]
        if kind == "python":
            return [ctr(h, f"{name}-{uid()[:6]}", name, uid(), sha(), labels=lab, env=["DJANGO_SETTINGS_MODULE", "DATABASE_URL", "SECRET_KEY"], networks=nets, mem=mem, hc=hc,
                        routes=[(dom, True, routes[0][2], 8000)])]
        if kind == "static":
            return [ctr(h, f"{name}-{uid()[:6]}", name, "nginx", "1.27-alpine", labels=lab, networks=nets, mem=mem, routes=[(dom, True, routes[0][2], 80)])]
        if kind == "pg-app":
            return [ctr(h, f"postgres-{name}", name, "postgres", "17-alpine", service="postgres", labels=lab, env=["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"], networks=[f"{name}_default"],
                        mounts=[("volume", f"{name}_pg-data", "/var/lib/postgresql/data", False)],
                        hc={"test": ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"], "interval_seconds": 15, "timeout_seconds": 5, "retries": 5}),
                    ctr(h, f"app-{name}", name, uid(), sha(), service="app", labels=lab, env=["DATABASE_URL", "SECRET_KEY_BASE"], networks=[f"{name}_default", "coolify"], mem=mem, hc=hc, routes=routes)]
        if kind == "ghost-mysql":
            return [ctr(h, f"mysql-{name}", name, "mysql", "8.4", service="mysql", labels=lab, env=["MYSQL_ROOT_PASSWORD", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD"], networks=[f"{name}_default"],
                        mounts=[("volume", f"{name}_mysql-data", "/var/lib/mysql", False)],
                        hc={"test": ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1"], "interval_seconds": 5, "timeout_seconds": 20, "retries": 10}),
                    ctr(h, f"ghost-{name}", name, "ghost", "5-alpine", service="ghost", labels=lab, env=["url", "database__client", "database__connection__host", "database__connection__password"],
                        networks=[f"{name}_default", "coolify"], mem=mem, mounts=[("volume", f"{name}_ghost-content", "/var/lib/ghost/content", False)], routes=[(dom, True, routes[0][2], 2368)])]
        if kind == "mariadb-nextcloud":
            return [ctr(h, f"mariadb-{name}", name, "mariadb", "11", service="mariadb", labels=lab, env=["MARIADB_ROOT_PASSWORD", "MARIADB_DATABASE", "MARIADB_USER", "MARIADB_PASSWORD"],
                        cmd=["--transaction-isolation=READ-COMMITTED", "--log-bin=binlog", "--binlog-format=ROW"], networks=[f"{name}_default"],
                        mounts=[("volume", f"{name}_db", "/var/lib/mysql", False)]),
                    ctr(h, f"nextcloud-{name}", name, "nextcloud", "30-apache", service="nextcloud", labels=lab, env=["MYSQL_HOST", "MYSQL_PASSWORD", "NEXTCLOUD_TRUSTED_DOMAINS"],
                        networks=[f"{name}_default", "coolify"], mem=mem, mounts=[("volume", f"{name}_data", "/var/www/html", False)], routes=[(dom, True, routes[0][2], 80)])]
        if kind == "redis":
            return [ctr(h, f"redis-{name}", name, "redis", "7-alpine", labels=lab, cmd=["redis-server", "--appendonly", "yes"], networks=["coolify"],
                        mounts=[("volume", f"{name}_redis", "/data", False)], hc={"test": ["CMD", "redis-cli", "ping"], "interval_seconds": 10, "timeout_seconds": 3, "retries": 5})]
        if kind == "n8n":
            return [ctr(h, f"n8n-{name}", name, "n8nio/n8n", "1.120.0", labels=lab, env=["N8N_HOST", "WEBHOOK_URL", "N8N_ENCRYPTION_KEY", "DB_TYPE"], networks=nets, mem=mem,
                        mounts=[("volume", f"{name}_n8n", "/home/node/.n8n", False)], routes=[(dom, True, routes[0][2], 5678)],
                        hc={"test": ["CMD-SHELL", "wget -qO- http://127.0.0.1:5678/healthz"], "interval_seconds": 5, "timeout_seconds": 20, "retries": 10})]
        if kind == "uptime-kuma":
            return [ctr(h, f"uptime-kuma-{name}", name, "louislam/uptime-kuma", "2", labels=lab, networks=["coolify"], mem=mem,
                        mounts=[("volume", f"{name}_kuma", "/app/data", False)], routes=[(dom, True, routes[0][2], 3001)])]
        if kind == "dozzle":
            return [ctr(h, f"dozzle-{name}", name, "amir20/dozzle", "v8", labels=lab, env=["DOZZLE_AUTH_PROVIDER"], networks=["coolify"],
                        mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", True)], routes=[(dom, True, routes[0][2], 8080)])]
        if kind == "node-exporter":
            return [ctr(h, f"node-exporter-{name}", name, "prom/node-exporter", "v1.9.1", labels=lab, cmd=["--path.rootfs=/host"], network_mode="host", pid_mode="host", networks=[],
                        mounts=[("bind", "/", "/host", True)], mem=64 * MiB)]
        if kind == "adguard-lan":
            return [ctr(h, f"adguard-{name}", name, "adguard/adguardhome", "v0.107.60", labels=lab, networks=["coolify"],
                        mounts=[("volume", f"{name}_work", "/opt/adguardhome/work", False), ("volume", f"{name}_conf", "/opt/adguardhome/conf", False)],
                        ports=[(53, "tcp", "", 53), (53, "udp", "", 53)], routes=[(dom, True, "letsencrypt-dns", 3000)])]
        if kind == "wireguard":
            return [ctr(h, f"wg-easy-{name}", name, "ghcr.io/wg-easy/wg-easy", "15", labels=lab, env=["INIT_HOST", "INIT_PORT"], networks=["coolify"], cap_add=["NET_ADMIN", "SYS_MODULE"],
                        mounts=[("volume", f"{name}_wg", "/etc/wireguard", False)], ports=[(51820, "udp", "", 51820)], routes=[(dom, True, routes[0][2], 51821)])]
        if kind == "gitea":
            return [ctr(h, f"gitea-{name}", name, "gitea/gitea", "1.24", labels=lab, env=["USER_UID", "GITEA__database__DB_TYPE"], networks=["coolify"], mem=mem,
                        mounts=[("volume", f"{name}_gitea", "/data", False)], ports=[(22, "tcp", "", 2222)], routes=[(dom, True, routes[0][2], 3000)])]
        if kind == "minecraft":
            return [ctr(h, f"mc-{name}", name, "itzg/minecraft-server", "java21", labels=lab, env=["EULA", "MEMORY", "TYPE"], networks=["coolify"], mem=6 * GiB,
                        mounts=[("volume", f"{name}_mc", "/data", False)], ports=[(25565, "tcp", "", 25565)])]
        if kind == "mongo":
            return [ctr(h, f"mongo-{name}", name, "mongo", "7", labels=lab, cmd=["mongod", "--replSet", "rs0", "--bind_ip_all"], env=["MONGO_INITDB_ROOT_USERNAME", "MONGO_INITDB_ROOT_PASSWORD"],
                        networks=["coolify"], mounts=[("volume", f"{name}_mongo", "/data/db", False)],
                        hc={"test": ["CMD", "mongosh", "--quiet", "--eval", "db.adminCommand('ping')"], "interval_seconds": 10, "timeout_seconds": 5, "retries": 5})]
        if kind == "minio":
            return [ctr(h, f"minio-{name}", name, "minio/minio", "RELEASE.2025-09-07", labels=lab, cmd=["server", "/data", "--console-address", ":9001"], env=["MINIO_ROOT_USER", "MINIO_ROOT_PASSWORD"],
                        networks=["coolify"], mounts=[("volume", f"{name}_minio", "/data", False)], routes=[(dom, True, routes[0][2], 9000)])]
        if kind == "platform-proxy":
            return [ctr(h, "coolify-proxy", "coolify-proxy", "traefik", "v3.6", platform=True, networks=["coolify"],
                        mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", True), ("bind", "/data/coolify/proxy", "/traefik", False)],
                        ports=[(80, "tcp", "", 80), (443, "tcp", "", 443), (443, "udp", "", 443)],
                        hc={"test": ["CMD-SHELL", "wget -qO- http://localhost:80/ping"], "interval_seconds": 4, "timeout_seconds": 2, "retries": 5})]
        if kind == "platform-sentinel":
            return [ctr(h, "coolify-sentinel", "coolify-sentinel", "ghcr.io/coollabsio/sentinel", "1.1.6", platform=True, env=["TOKEN", "PUSH_ENDPOINT", "COLLECTOR_ENABLED"], networks=["coolify"],
                        mounts=[("bind", "/var/run/docker.sock", "/var/run/docker.sock", False), ("bind", "/data/coolify/sentinel", "/app/db", False)], restart="always")]
        if kind == "platform-builder":
            return [ctr(h, "buildx_buildkit_coolify-railpack0", "coolify-railpack-builder", "moby/buildkit", "buildx-stable-1", platform=True, privileged=True, network_mode="host", networks=[],
                        mounts=[("volume", "buildx_buildkit_coolify-railpack0_state", "/var/lib/buildkit", False)])]
        raise ValueError(kind)

    plan = (
        ["node"] * 7 + ["python"] * 4 + ["static"] * 3 + ["pg-app"] * 4 + ["ghost-mysql"] * 2 + ["mariadb-nextcloud"] * 1 + ["redis"] * 2 +
        ["n8n"] * 2 + ["uptime-kuma"] * 2 + ["dozzle"] * 1 + ["node-exporter"] * 1 + ["adguard-lan"] * 1 + ["wireguard"] * 1 + ["gitea"] * 1 +
        ["minecraft"] * 1 + ["mongo"] * 1 + ["minio"] * 1 + ["next-hostname-env"] * 2 + ["next-hostname-dockerfile"] * 2 +
        ["platform-proxy"] * 2 + ["platform-sentinel"] * 1 + ["platform-builder"] * 1
    )
    assert len(plan) == 43, len(plan)
    plan += ["node", "python", "pg-app", "static", "redis"]  # 48 records
    rnd.shuffle(plan)
    start = T("2026-11-01T00:00:00Z")
    for i, kind in enumerate(plan):
        if kind == "adguard-lan":
            h = HOSTS[6]
        elif kind == "minecraft":
            h = HOSTS[3]
        else:
            h = HOSTS[i % len(HOSTS)] if not (HOSTS[i % len(HOSTS)]["name"] == "h-lan" and kind in ("wireguard", "minecraft")) else HOSTS[1]
        name = f"app{i:02d}"
        dom = f"{name}.{h['name']}.example.org"
        multi = rnd.random() < 0.4
        conts = app_containers(kind, h, name, dom, multi)
        day0 = start + timedelta(days=i % 28)
        dep_at = day0 + timedelta(hours=10)
        new_domain = rnd.random() < 0.2
        known = [] if new_domain else [r["host"] for c in conts for r in c["routes"]]
        ips = h["public_ips"] or h["private_ips"]
        creates = []
        for j, c in enumerate(conts):
            dns = [(r["host"], ips) for r in c["routes"]]
            creates.append(create(dep_at + timedelta(seconds=20 * j), c, deploy_id=f"hd-{i:02d}", path=rnd.choice(["platform-ui", "webhook", "webhook", "platform-api", "mcp"]) if not c["platform"] else "platform-internal",
                                  trigger=("platform-upgrade" if c["platform"] else rnd.choice(["deploy", "redeploy", "redeploy"])), known_hosts=known,
                                  peak=rnd.randint(80, 900) * MiB if not c["platform"] else 0, restarts=0, deploys=rnd.randint(1, 9), dns=dns,
                                  http01=bool(h["public_ips"])))
        disk0, memf = HOST_BASE[h["name"]]
        rss = {c["name"]: (rnd.randint(40, 700) * MiB if not c["platform"] else rnd.randint(40, 200) * MiB) for c in conts}
        days_left0 = rnd.randint(31, 89)
        samples = []
        for k, t in enumerate(span(day0, day0 + timedelta(hours=24), timedelta(minutes=5))):
            since_dep = int((t - dep_at).total_seconds() / 60)
            building = -12 <= since_dep < 0
            memfrac = memf + rnd.uniform(-0.03, 0.03)
            if building:
                memfrac = rnd.uniform(0.06, 0.09) if h["name"] == "h-small" else max(0.12, memf - rnd.uniform(0.15, 0.25))
            if h["name"] == "h-media":
                disk = disk0 + rnd.uniform(-1.0, 2.0)
            else:
                disk = disk0 + k * 0.004 + rnd.uniform(-0.3, 0.3)
            sig = []
            if since_dep == 0:
                for c in conts:
                    sig += [("container_die_nonzero", c["name"], 1), ("container_restart", c["name"], 1)]
                if not any(c["healthcheck"]["defined"] for c in conts if c["routes"]):
                    sig.append(("proxy_5xx", conts[-1]["name"], rnd.randint(1, 4)))
            elif rnd.random() < 0.02:
                sig.append(("proxy_5xx", conts[-1]["name"], 1))
            cstates = [cs(c["name"], c["app"], rss[c["name"]] * rnd.uniform(0.95, 1.05), platform=c["platform"],
                          health=("healthy" if c["healthcheck"]["defined"] else "none"), limit=c["memory_bytes"], cpu=rnd.uniform(0.5, 15.0),
                          log=rnd.randint(1, 9) * MiB, since=max(0, since_dep) if since_dep >= 0 else 1440 * 3)
                       for c in conts]
            route_hosts = [r["host"] for c in conts for r in c["routes"]]
            status_502 = since_dep == 0 and not any(c["healthcheck"]["defined"] for c in conts if c["routes"])
            days_left = days_left0 - (1 if k > 144 else 0)
            samples.append(sample(t, h, mem_avail=memfrac * h["mem_total_bytes"], disk_used_pct=disk, load=rnd.uniform(0.1, 0.4) * h["cpus"] + (h["cpus"] * 0.9 if building else 0),
                                  cpu=rnd.uniform(3, 20) + (60 if building else 0), dockerd=rnd.randint(150, 600) * MiB,
                                  images=rnd.randint(5, 40) * GiB, build_cache=rnd.randint(1, 6) * GiB, volumes=rnd.randint(1, 60) * GiB, clog=rnd.randint(50, 900) * MiB,
                                  containers=cstates, signals=sig,
                                  tls=[(x, days_left, False, "") for x in route_hosts],
                                  routes=[(x, 502 if status_502 else 200, rnd.randint(20, 400)) for x in route_hosts],
                                  proxy=(rnd.randint(3, 6) if h["name"] != "h-big" else 14, 0)))
        recs.append({"id": f"H-{i + 1:02d}", "kind": kind, "host": h, "creates": creates, "samples": samples})
    return recs


def strip_for_proposer(rec):
    return {
        "incident_id": rec["id"],
        "incident": {"class": rec["cls"], "summary": rec["summary"]},
        "host": rec["host"], "creates": rec["creates"], "docker_events": rec["events"],
        "samples": rec["samples"], "logs": rec["logs"],
    }


# Containers whose create a Gate must fire on to count as catching the incident.
# Fixed before any proposal was generated. Records not listed (or with an empty
# list) can only be caught by a Guard or Baseline firing before impact.
CAUSAL_CONTAINERS = {
    "INC-01": ["dokploy-traefik"],
    "INC-02": ["buildx_buildkit_coolify-railpack0"],
    "INC-05": ["mysql-bugsink"],
    "INC-07": ["api-0", "api-1", "api-2"],
    "INC-15": ["site"],
    "INC-16": ["app-web"],
    "INC-17": ["myapp-web-1"],
    "INC-18": ["orch-key-inject-x7k2", "orch-unit-install-p3q9"],
    "INC-19": ["pihole-pihole"],
}


def add_proxy_labels(creates, host_):
    """v2 correction, found after the v1 run: the platforms write Traefik labels on
    compose services that have a domain. Coolify adds traefik.docker.network=<project
    network> when the user did not choose one (bootstrap/helpers/parsers.php,
    addTraefikDockerNetworkLabel, in v4.4.7 and later). Dokploy adds
    traefik.docker.network=dokploy-network (packages/server/src/utils/docker/domain.ts).
    v1 records carried no proxy labels at all."""
    for c in creates:
        ct = c["container"]
        if ct["platform"] or not ct["routes"]:
            continue
        ct["labels"]["traefik.enable"] = "true"
        if len(ct["networks"]) > 1:
            if host_["platform"]["name"] == "dokploy":
                ct["labels"]["traefik.docker.network"] = "dokploy-network"
            else:
                ct["labels"]["traefik.docker.network"] = next(n for n in ct["networks"] if n != "coolify")


def main(v2=False):
    rec_root = ROOT / ("records-v2" if v2 else "records")
    inc_dir = rec_root / "incidents"
    hl_dir = rec_root / "healthy"
    pv_dir = rec_root / "proposer-view"
    for d in (inc_dir, hl_dir, pv_dir):
        d.mkdir(parents=True, exist_ok=True)
    manifest = {"built": "2026-12-06", "incidents": [], "healthy": [], "healthy_notes": HEALTHY_NOTES}
    if v2:
        manifest["variant"] = "v2: platform-generated Traefik labels added (see add_proxy_labels)"
    if v2:
        for rec in INCIDENTS:
            add_proxy_labels(rec["creates"], rec["host"])
            if rec["id"] == "INC-17":
                rec["provenance"]["reconstructed"].append("v2: traefik.docker.network=dokploy-network label written by Dokploy")
    for rec in INCIDENTS:
        full = {"id": rec["id"], "source": {"url": rec["source"][0], "title": rec["source"][1], "posted": rec["source"][2]},
                "labels": {"class": rec["cls"], "rule_preventable": rec["preventable"], "reason": rec["reason"],
                           "impact_at": rec["impact_at"], "impact": rec["impact"],
                           "causal_containers": CAUSAL_CONTAINERS.get(rec["id"], [])},
                "provenance": rec["provenance"], "summary": rec["summary"], "host": rec["host"], "creates": rec["creates"],
                "events": rec["events"], "samples": rec["samples"], "logs": rec["logs"]}
        body = json.dumps(full, indent=1, ensure_ascii=False)
        (inc_dir / f"{rec['id']}.json").write_text(body)
        pv = json.dumps(strip_for_proposer(rec), indent=1, ensure_ascii=False)
        (pv_dir / f"{rec['id']}.json").write_text(pv)
        manifest["incidents"].append({"id": rec["id"], "rule_preventable": rec["preventable"], "impact_at": rec["impact_at"],
                                      "causal_containers": CAUSAL_CONTAINERS.get(rec["id"], []),
                                      "sha256": hashlib.sha256(body.encode()).hexdigest()})
    for rec in build_healthy():
        if v2:
            add_proxy_labels(rec["creates"], rec["host"])
        body = json.dumps(rec, indent=1)
        (hl_dir / f"{rec['id']}.json").write_text(body)
        manifest["healthy"].append({"id": rec["id"], "kind": rec["kind"], "host": rec["host"]["name"],
                                    "sha256": hashlib.sha256(body.encode()).hexdigest()})
    (rec_root / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    n_prev = sum(1 for r in INCIDENTS if r["preventable"])
    print(f"incidents {len(INCIDENTS)} (rule_preventable {n_prev}), healthy {len(manifest['healthy'])}")


if __name__ == "__main__":
    import sys
    main(v2="--v2" in sys.argv)
