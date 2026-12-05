---
scope: 나만무 아이디어 조사 3차 Q9 — 한 사용자의 사고에서 나온 규칙을 모든 사용자가 공유하는 shared rule sets의 선례
role: 커뮤니티 공유 rule/policy 생태계 20여 개를 확인해 "shared rule sets" 확장이 성립하는지 판단하고 rule 형식, 공개 경로, 기본값, 익명화, 나쁜 rule 방어, 소규모 network effect의 설계 교훈을 정한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q9: Shared rule sets

## Summary

- **판정: 공유 rule set은 검증된 형태다. 다만 성립하는 모델은 CrowdSec식 통계 network effect가 아니라 "maintainer가 큐레이션하는 git 저장소 + 성숙도 단계 + audit 모드"다.** Sigma(규칙 약 3,800개), Nuclei(템플릿 YAML 약 14,600개), Semgrep(약 2,000개), Kyverno(정책 211개), Falco(96개), CrowdSec Hub(scenario 796개)가 모두 같은 경로를 쓴다: PR → CI 테스트 → maintainer 리뷰 → 버전 붙은 묶음으로 배포 [4][15][21][27][31][34]. CrowdSec의 통계적 합의는 Security Engine 30만 대, scenario당 50대 이상, 6개월 이상 기여 이력을 전제로 한다 [26]. 설치 수십–수백 대 규모에서는 이 방식이 성립하지 않는다 `[INFERENCE]`. 장기 OSS·후원 각도로는 유효하지만 5주 데모의 핵심 차별점은 아니다. 5주 안에는 Nice로 둔다.
- **나쁜 rule을 막는 장치는 세 가지가 반복된다.** (1) 성숙도: Falco는 `maturity_stable`만 기본 배포에 넣고 새 rule은 stable로 시작할 수 없다 [21]. Sigma의 `test` 상태는 "반년 이상 지났고 false positive 보고가 없다"는 뜻이다 [34]. (2) 실행 모드: Kyverno `Audit`/`Warn`/`Deny`, Gatekeeper `dryrun`/`warn`/`deny` [15][18]. CrowdSec도 새 판정 rule을 shadow mode로 먼저 돌린다 [26]. (3) 버전 고정: falcoctl은 `falco-rules:0`처럼 major 버전을 따라간다 [22].
- **행동하는 rule이 가장 위험하다.** Nuclei는 탐지 템플릿은 서명 없이도 돌리지만, 호스트에서 코드를 실행하는 `code` 템플릿은 ProjectDiscovery나 본인이 서명한 것만 실행한다 [29]. 그 서명 검증도 우회 취약점(CVE-2024-43405)이 있었다 [30]. 사고 기반 rule이 정리(cleanup) 같은 행동을 하려면 rule은 임의 명령이 아니라 플랫폼 action catalog([07](07-ops-harness-design.md) Layer 1)의 항목만 참조해야 한다 `[INFERENCE]`.
- **배포 채널이 공급망 공격 경로다.** 2026-03-19 Trivy는 탈취된 자격증명으로 `trivy-action` 태그 77개 중 76개가 악성 커밋으로 바뀌었다 [11]. 2025-07 `eslint-config-prettier` npm 패키지도 탈취됐다 [3]. 서버에서 강제되는 rule을 자동 갱신하면 같은 위험을 진다. 서명, major 고정, 새 rule은 audit부터가 필요하다.
- **익명화의 선례가 있다.** CrowdSec은 scenario 이름·hash·버전, 시각, machine_id, 공격 IP만 보낸다. 로그와 payload는 보내지 않는다 [25][26]. awesome-prometheus-alerts는 2026-12-02에 `share` CLI를 추가했다. 비밀값이 든 파일 형식은 건너뛰고, 상대 경로만 보내고, `--dry-run`을 제공하고, 그래도 내부 이름이 남을 수 있다고 경고한다 [36]. Nuclei는 실제 대상 대신 docker-compose 재현 환경을 요구한다 [31]. 따라서 공유되는 것은 사고 보고서가 아니라 **일반화된 rule + 합성 fixture**여야 한다.
- **AI 시대에는 기여 창구 자체가 공격받는다.** Coolify는 저품질 PR spam 때문에 외부 서비스 템플릿 기여를 ETA 없이 중단했고, 원 저장소 stars 1,000개 이상만 받는다 [40]. CrowdSec Hub는 AI 사용 표시를 요구하고 테스트 없는 AI 생성 PR은 닫는다 [27]. 사고 기반 rule PR은 "실패해야 하는 fixture + 통과해야 하는 정상 corpus"를 필수로 해야 한다 `[INFERENCE]`.
- **rule 내용만으로는 돈이 되지 않는다.** 지속되는 생태계는 대부분 회사가 받친다: CrowdSec(VC + 유료 Premium blocklist) [24][28], Semgrep(VC + 제한적 rules license → Opengrep fork) [5][6][7], Kyverno(Nirmata 엔터프라이즈 배포판) [17], Falco(CNCF graduated) [23]. 후원만으로 유지되는 ESLint는 Open Collective 연 예산이 약 13.7만 달러, hadolint는 약 2,500달러다 [2][9]. rule set은 후원을 끄는 고리이지 수익원은 아니다 `[INFERENCE]`.
- **기본 rule set의 정적 부분은 이미 있다.** KICS에는 Docker Compose query 21개가 있다(docker socket mount, healthcheck 없음, 메모리 한도 없음, privileged 등) [13]. Netdata는 디스크 80/90% 경고를 포함한 stock alert 약 1,185개를 기본으로 켠다 [38]. 비어 있는 자리는 **사고에서 나온 rule을 서버가 모든 배포 경로에 강제**하는 부분과 **엔진 결함(Coolify, Dokploy 버전별)을 막는 rule pack**이다 `[INFERENCE]`.

## 1. Precedents

숫자는 2026-12-06 GitHub REST API와 저장소 파일 수로 셌다 [45]. 파일 수는 대략값이다(라이브러리나 테스트가 섞일 수 있다).

### 1.1 Code and config lint registries

| Ecosystem | Rules | Repo stars / last push | Who writes | Review | Versioning and distribution | Adoption | License | Funding |
|---|---|---|---|---|---|---|---|---|
| ESLint shareable configs [1] | 중앙 목록 없음. npm 패키지 | eslint 27.7k / 2026-12-05 | 누구나 npm에 공개 | 없음. npm 게시만 | npm semver, `peerDependencies`로 ESLint 버전 | 사용자가 `extends`로 opt-in, 뒤에서 덮어쓴다 | 패키지마다 | Open Collective 연 예산 약 $136.6k, 최근 12개월 수입 약 $127.2k [2] |
| Semgrep Registry [4][5] | `semgrep-rules` YAML 약 2,000개 + 비공개 Pro rules | semgrep-rules 1.3k, semgrep 18.2k / 2026-12-05 | Semgrep 팀 + 커뮤니티 PR | PR + CLA | registry에서 ruleset 단위로 받음 | 사용자가 ruleset 선택 | **Semgrep Rules License v1.0**: 내부 사용만, 재배포와 서비스 제공 금지 | VC. 2025-02 Series D $100M [7] |
| Opengrep [6] | Semgrep CE fork. `opengrep-rules`는 "연구·테스트용" | 3.4k / 2026-12-04 | 보안 회사 컨소시엄 | — | — | — | LGPL-2.1 | Aikido, Endor Labs, Orca 등 컨소시엄이 자금이나 엔지니어를 낸다 |
| hadolint [8] | 내장 DL rule 72개 + ShellCheck rule 34개 | 12.6k / 2026-10-19 | 프로젝트 | 내장만. 공유 pack 개념 없음 | 바이너리와 함께 | 기본 전부 켬. `ignored`, `override`, `failure-threshold`, `trustedRegistries`로 조정 | GPL-3.0 | Open Collective 연 약 $2.5k [9] |
| Trivy checks [10] | Rego 파일 약 560개(테스트 제외) | trivy-checks 85, trivy 40.0k | Aqua Security | PR | OPA bundle을 GHCR에 올리고 Trivy가 24시간마다 갱신. 바이너리에 내장 fallback | 기본 전부 | MIT / Apache-2.0 | Aqua Security(상용) |
| Checkov [12] | 내장 정책 1,000개 이상 | 9.2k / 2026-12-02 | Bridgecrew(Prisma Cloud) | PR | pip 릴리스 | 기본 전부. inline suppression과 skip | Apache-2.0 | 상용 회사 |
| KICS [13] | query 1,812개. 그중 Docker Compose 21개, Dockerfile 48개 | 2.8k / 2026-12-04 | Checkmarx + 커뮤니티 | PR | 릴리스 | 기본 전부 | Apache-2.0 | Checkmarx(상용) |
| Kubescape regolibrary [14] | control 295개, framework 20개 | regolibrary 135, kubescape 12.0k | 프로젝트 | PR | 릴리스 | framework 단위 선택(NSA, MITRE 등) | Apache-2.0 | CNCF 프로젝트 |
| Polaris [14] | 내장 check 44개 | 3.4k / 2026-12-03 | Fairwinds | PR | 릴리스 | 기본 켬, 심각도 조정 | Apache-2.0 | Fairwinds(상용) |
| Kyverno policies [15] | 정책 211개(Artifact Hub 메타데이터 기준) | policies 506, kyverno 8.4k / 2026-11-27 | 누구나. DCO sign-off | PR + CLI 테스트 + Chainsaw 통합 테스트 | Artifact Hub, kyverno.io/policies | 샘플을 복사해 적용. 정책마다 `validationActions`(`Audit`/`Deny`/`Warn`) | Apache-2.0 | Nirmata(창업 회사) 엔터프라이즈 배포판 [17]. CNCF graduated 2026-03 [16] |
| Gatekeeper library [19] | ConstraintTemplate 207개 | 703 / 2026-12-01 | "community-owned" | PR + `gator verify` 테스트 | kustomize로 commit SHA 고정 가능 | template 설치 후 constraint를 따로 만든다. `enforcementAction` 기본 `deny`, `dryrun`·`warn` 가능 [18] | Apache-2.0 | CNCF(OPA) |
| Conftest [20] | 공식 라이브러리 없음. 정책 공유 메커니즘만 | 3.3k / 2026-12-04 | 사용자 | — | `conftest pull`: HTTPS, git, OCI. OPA bundle 형식 | opt-in | Apache-2.0 | CNCF(OPA) |

### 1.2 Runtime and security community rules

| Ecosystem | Rules | Repo stars / last push | Who writes | Review | Versioning and distribution | Adoption | License | Funding |
|---|---|---|---|---|---|---|---|---|
| Falco rules [21][22] | stable 25, incubating 32, sandbox 39 | rules 198, falco 9.7k / 2026-11-09 | 커뮤니티 | maintainer가 수용과 초기 성숙도를 정한다. 문법, 이름 일관성, 테스트, 때로 실제 서버 배포 | 파일별 semver git tag(`falco-rules-3.x`), OCI artifact로 falcoctl이 설치·follow(예: 6시간마다). `required_engine_version` | **stable만 기본 배포**, 나머지는 명시적 설치 | Apache-2.0 | Sysdig가 만들었고 CNCF graduated(2024-02-29) [23] |
| CrowdSec Hub + Community Blocklist [24]–[27] | scenario 796, parser 177, collection 182, AppSec rule 246(YAML 파일) | hub 273, crowdsec 15.9k / 2026-12-05 | 누구나 PR | `cscli hubtest` 필수, CI, maintainer 리뷰. AI 사용 표시 필수 | Hub 항목은 content hash로 식별. 수정한 항목은 "tainted" | collection 설치. blocklist는 기여 여부로 등급이 다르다 | MIT | VC: 2021 $5M, 2022 Series A €14M [28]. 유료 Premium blocklist |
| Nuclei templates [29][31] | YAML 약 14,600개 | 13.5k / 2026-12-05 | 800명 이상의 보안 연구자 | PR, 완전한 PoC 요구. 재현 환경(docker-compose) 권장 | 저장소 merge 시 서명 workflow가 `# digest:` 재생성 | 기본 전부. `code` 템플릿은 서명 필수 | MIT | ProjectDiscovery, 2023 Series A $25M [32] |
| Sigma [33][34] | 약 3,800개: stable 103, test 3,327, experimental 349 | 11.7k / 2026-12-05 | 커뮤니티 탐지 엔지니어 | PR + regression data + "Goodlog" 정상 로그 테스트 | 날짜 버전 릴리스(`r2026-07-01`). Core / Core+ / Core++ / Emerging Threats / All 패키지 | **Core(테스트·stable, high·critical)부터 권장** | Detection Rule License 1.1 | 확인 못 함(Unverified) |
| Suricata ET Open [35] | 활성 `alert` 약 53,000줄 + 주석 처리(기본 꺼짐) 약 19,500줄 | suricata 7.0k | Proofpoint Emerging Threats | 벤더 내부 | 매일 갱신 tarball | 기본 켜진 rule과 꺼진 rule이 파일에 함께 있다 | ET rule은 BSD, 일부 GPLv2 | Proofpoint(ET Pro 상용판) |

### 1.3 Monitoring rule collections

| Ecosystem | Rules | Repo stars / last push | Who writes | Review | Distribution | Adoption | License | Funding |
|---|---|---|---|---|---|---|---|---|
| awesome-prometheus-alerts [36] | alert rule 1,272개 | 8.3k / 2026-12-03 | 커뮤니티. issue에 붙여 넣어도 받는다. 2026-12-02부터 `npx awesome-prometheus-alerts share` | 1인 maintainer 리뷰 | 단일 `_data/rules.yml` + 사이트 | 복사해서 쓴다 | rule은 CC BY 4.0, 사이트는 MIT | 개인 maintainer |
| Monitoring mixins [37] | mixin 106개 목록 | website 285, kubernetes-mixin 2.5k | 각 프로젝트 | 각 저장소 | jsonnet 패키지 | opt-in | Apache-2.0 | 각 프로젝트 |
| Netdata stock alerts [38] | `health.d` 파일 143개, alert 정의 약 1,185개 | netdata 81.8k / 2026-12-05 | Netdata | 내부 | agent와 함께 배포, 업데이트 시 교체 | **기본 전부 켬.** 같은 이름으로 덮어쓰기. `enabled alarms`를 `*` 없이 allow-list로 쓰면 새 stock alert가 꺼진 채로 온다 | GPL-3.0 | Netdata(상용) |
| Grafana dashboards [39] | grafana.com의 공식 + 커뮤니티 대시보드 | — | 누구나 업로드 | 확인 못 함 | ID나 URL로 import | opt-in. 강제하지 않는다 | 대시보드마다 | Grafana Labs |

Uptime Kuma는 monitor 정의를 공유하는 rule 생태계를 찾지 못해 표에서 뺐다(Unverified).

### 1.4 Self-hosted PaaS template ecosystems

| Ecosystem | Templates | Contribution | Review and gate | Distribution | Bad template handling |
|---|---|---|---|---|---|
| Coolify service templates [40][41] | `templates/compose/` 404개 | PR → `release/v4.x` 브랜치, docs PR 동시 제출 | **외부 기여 일시 중단**(저품질 PR spam, ETA 없음). 원 저장소 stars 1,000개 이상. 이미지 태그 고정, `latest` 금지 | 인스턴스가 `cdn.coollabs.io`의 `service-templates-latest.json`을 받는다 | Pi-hole 템플릿이 공개 서버에서 open DNS resolver가 되는 문제가 2026-11-27 보고됐고, 다음 날 DNS 포트를 localhost에 묶는 commit으로 고쳤다 [41] |
| Dokploy templates [43] | `blueprints/` 701개 | fork → PR. `docker-compose.yml` + `template.toml` + `meta.json` | PR마다 preview 자동 배포. 테스트 안 한 PR은 닫는다. 포트 노출, `container_name`, 커스텀 network 금지 | 사이트 빌드, Base URL로 다른 저장소 지정 가능 | 중복·구식 템플릿을 maintainer가 정리 PR로 제거. 열린 PR 48개 |
| CapRover one-click apps [44] | `public/v5/apps/` 368개 | PR. 대시보드에 YAML을 붙여 직접 테스트 | `npm run validate_apps`. `isOfficial`은 공식 이미지일 때만 | 정적 사이트. **3rd party 저장소 URL을 사용자가 추가** | 확인 못 함 |

세 PaaS 모두 템플릿은 "설치할 앱"이지 "강제할 규칙"이 아니다. 배포를 막는 공유 rule pack은 없다. 다만 Coolify v4.7(2026-11-06)은 이미지 스캔 결과로 배포를 막는 `SecurityGate`(Off / On / Strict)를 코어에 넣었다 [42]. 서버 측 배포 gate 자체는 이미 Coolify에 들어오기 시작했다.

## 2. Trust and safety mechanisms

| Mechanism | 쓰는 곳 | 막는 것 | 이 프로젝트에 옮길 때 |
|---|---|---|---|
| 성숙도 단계 | Falco stable/incubating/sandbox/deprecated, 새 rule은 stable 시작 불가 [21]. Sigma stable/test/experimental, test = 반년 + FP 보고 없음 [33][34] | 검증 안 된 rule이 모든 사용자에게 기본으로 켜짐 | 공유 rule은 `sandbox`로 들어오고 기본 pack은 `stable`만 |
| 패키지 등급 | Sigma Core / Core+ / Core++ [34]. CrowdSec blocklist Lite / Community / Premium [24] | 초보 사용자가 소음이 큰 rule을 받음 | `default` pack과 `extended` pack을 나눈다 |
| Audit, warn, dry-run | Kyverno `validationActions` [15], Gatekeeper `enforcementAction` [18] | 잘못된 rule이 정상 배포를 막음 | 받아 온 rule은 `audit`으로 시작. 사용자가 `enforce`로 올린다 |
| Shadow mode, replay | CrowdSec expert system의 새 rule은 shadow mode로 평가하고 다른 ruleset으로 replay [26] | 판정 rule 변경이 전체를 오염 | 배포 기록과 사고 이력에 새 rule을 replay해 "과거 배포 중 몇 건을 막았을지"를 보여 준다 |
| 정상 corpus 테스트 | Sigma Goodlog [34], CrowdSec `hubtest` [27], Gatekeeper `gator verify` [19], Kyverno Chainsaw [15] | false positive | 정상 Compose 묶음(예: 공개 템플릿 수백 개)에 돌려 막히는 것이 없어야 merge |
| 원본 hash로 신뢰 판정 | CrowdSec은 수정 안 한 Hub scenario의 신호만 합의에 넣는다 [24] | 변조된 rule에서 나온 신호 | 공유 통계를 모으면 rule hash가 같은 설치본만 센다 |
| 서명 | Nuclei `code` 템플릿 서명 필수, 재서명 금지 [29]. falcoctl 이미지 cosign 서명 [22] | 악성 rule이 호스트에서 코드를 실행 | rule pack 릴리스 서명. 행동(remediation) rule은 서명된 pack에서만 |
| 엔진 버전 범위 | Falco `required_engine_version` [21], Kyverno `policies.kyverno.io/minversion` [15] | 엔진이 바뀌어 rule이 깨짐 | `applies_to`에 엔진(Coolify, Dokploy)과 Docker 버전 범위 |
| major 버전 follow | falcoctl `falco-rules:0` [22] | 호환이 깨지는 변경의 자동 적용 | 자동 갱신은 같은 major 안에서만 |
| 덮어쓰기 우선순위 | Netdata 사용자 정의가 stock보다 먼저 [38], ESLint 뒤 설정이 앞을 덮음 [1] | 업데이트가 사용자 조정을 지움 | 로컬 override 파일은 pack 업데이트로 바뀌지 않는다 |
| 새 rule 기본값 선택 | Netdata: `*` 예외 목록이면 새 alert 켜짐, allow-list면 꺼짐 [38] | 업그레이드로 예상 못 한 rule이 켜짐 | 새 rule 도착 시 기본은 `audit`. enforce는 사용자 선택 |
| 기여 창구 gate | Coolify stars 1,000 + 외부 기여 중단 [40], CrowdSec AI 표시 + 테스트 필수 [27], Dokploy 미테스트 PR 닫음 [43] | 저품질·AI 생성 PR 홍수 | fixture 없는 PR 자동 거부 |

## 3. Signal sharing: CrowdSec in detail

CrowdSec은 "다른 사용자의 신호가 나를 지킨다"를 실제로 운영하는 거의 유일한 오픈소스 사례다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 규모 | 활성 Security Engine 30만 대 이상, 190개국, 하루 신호 6천만 건 이상(2026-11 기준) | [26] |
| 보내는 것 | scenario 이름, scenario hash와 버전, 시각, machine_id, 공격 IP(+ 위치). 켜진 scenario 목록은 로그인 때 보낸다. 로그와 payload는 보내지 않는다 | [25][26] |
| opt-out | Central API 연결 끄기 가능. custom·tainted scenario 알림은 기본으로 보내지만 끌 수 있다 | [25] |
| 합의에 넣는 신호 | **Hub의 공식 scenario를 수정 없이 쓴 경우만.** hash로 확인한다. custom이나 tainted scenario는 로컬에서는 동작하지만 합의에서 빠진다 | [24] |
| Scenario trust | spoofability(IP 위조 가능성), confidence 0–3(0이면 신호 버림, 1이면 25%, 2면 50%, 3이면 100% 반영) | [26] |
| User trust | 지속 기간(longevity), 보고 일관성, honeypot 겹침. 빌린 봇넷이나 침해된 서버로 오염시키는 것을 막으려고 비용이 드는 지속 참여에 점수를 준다 | [26] |
| 합의 기준 | 6개월 이상 정확히 기여한 engine만. scenario에 따라 50대에서 그 이상, 여러 네트워크와 AS에 걸쳐야 한다. DNS resolver, CDN 같은 안전 IP는 제외. 보고가 멈추면 자동 해제 | [26] |
| 사람 검토 | "Human In the Loop" 정기 회의에서 expert system 결과를 사람이 점검 | [26] |
| 기여 유인 | 기여하면 Community blocklist(약 15,000 IP), 기여 안 하면 Lite(3,000 IP 상한), 유료면 Premium(최대 60,000 IP) | [24] |

이 프로젝트에 주는 교훈:

| CrowdSec 장치 | 소규모에서 가능한가 | 이유 |
|---|---|---|
| 원본 hash 일치 신호만 집계 | 가능 | 계산이 싸다 |
| 메타데이터만 전송 | 가능 | 설계 원칙이다 |
| 기여 여부로 혜택 차등 | 가능하지만 부작용 | 설치 수가 적을 때 차등은 참여를 줄인다 `[INFERENCE]` |
| 통계적 합의(50대 이상, 6개월) | **불가** | 기준 자체가 설치 수십–수백 대 규모를 넘는다 `[INFERENCE]` |
| honeypot으로 진실 확인 | 불가 | 4명 팀이 운영할 수 없다 |
| shadow mode, replay | 가능 | 각 서버의 배포 기록에 대해 로컬로 돌릴 수 있다 |

결론: 이 프로젝트의 공유 대상은 IP 같은 "관측값"이 아니라 rule 자체다. 관측값은 다수결이 필요하지만 rule은 리뷰와 테스트로 검증된다. 그래서 소규모에서 맞는 모델은 CrowdSec Hub(리뷰된 rule 저장소)이고, CrowdSec Community Blocklist(통계적 합의)는 아니다 `[INFERENCE]`.

## 4. Failure cases

| Case | 일어난 일 | 교훈 |
|---|---|---|
| Trivy 공급망 침해 [11] | 2026-03-19 탈취된 자격증명으로 악성 v0.69.4 릴리스, `trivy-action` 태그 77개 중 76개 force-push, `setup-trivy` 태그 7개 전부 교체. 3월 22일에는 Docker Hub 이미지 v0.69.5, v0.69.6 | rule이나 검사 도구를 자동 갱신하는 채널은 그 자체로 공격 대상이다. 태그가 아니라 digest 고정 |
| eslint-config-prettier [3] | 2025-07 피싱으로 탈취된 maintainer 계정으로 여러 악성 버전 게시(eslint-plugin-prettier, synckit 등 함께) | 공유 config를 실행 코드 패키지로 배포하면 패키지 매니저의 위험을 그대로 받는다. rule은 데이터(YAML)로 두는 편이 낫다 |
| Nuclei 서명 우회 [30] | CVE-2024-43405. 서명 검증 로직의 불일치로 서명된 템플릿에 악성 코드를 끼울 수 있었다(3.3.2에서 수정) | 서명은 필요하지만 검증기 구현도 공격면이다. 행동 rule의 표현력을 처음부터 action catalog로 제한하는 편이 근본 방어다 `[INFERENCE]` |
| Kyverno 형식 이전 [15] | CEL 기반 `policies.kyverno.io/v1`로 옮기며 legacy 샘플 462개를 지웠다. 그중 168개는 대체 정책이 없다(`missing`), 122개는 부분 대체 | rule 형식을 바꾸면 커뮤니티 자산이 한꺼번에 사라진다. 처음부터 schema 버전 필드와 변환기를 둔다 |
| Coolify 기여 중단 [40] | 저품질 PR spam으로 외부 템플릿 기여 중단 | AI 생성 PR이 늘면 리뷰가 병목이다. 기계적 gate(fixture, 테스트)로 리뷰 앞단을 거른다 |
| Coolify Pi-hole 템플릿 [41] | 기본값이 공개 서버를 open resolver로 만들었다. 보고 다음 날 수정 | 공유 템플릿 하나의 나쁜 기본값이 모든 설치에 퍼진다. 중앙 CDN 갱신이 있어 수정도 빨리 퍼진다 |
| Semgrep license 변경 [5][6] | rules는 Semgrep Rules License(재배포·서비스 금지)로, 일부 기능은 상용으로. 보안 회사 컨소시엄이 Opengrep으로 fork | rule 라이선스를 제한하면 생태계가 갈라진다. 이 프로젝트는 rule을 허용적 라이선스(Apache-2.0이나 CC BY 4.0)로 둔다 |

## 5. Sustainability

| Project | 모델 | 근거 |
|---|---|---|
| CrowdSec | VC(2021 $5M, 2022 Series A €14M). 엔진은 MIT, 수익은 Premium blocklist와 콘솔. 무료 사용자는 신호 기여로 대가를 낸다 | [24][28] |
| Falco | Sysdig가 만들어 CNCF에 기증. 2024-02-29 graduated | [23] |
| Semgrep | VC(2025-02 Series D $100M). 커뮤니티 rules는 제한 라이선스, Pro rules는 상용 | [5][7] |
| Opengrep | 보안 회사 컨소시엄이 자금이나 엔지니어를 낸다 | [6] |
| Kyverno | Nirmata(창업 회사)가 엔터프라이즈 배포판, 24/7 지원을 판다. 2025-02 투자 유치. CNCF graduated 2026-03 | [16][17] |
| Nuclei | ProjectDiscovery 2023 Series A $25M, 클라우드 플랫폼 판매 | [32] |
| ET Open | Proofpoint가 ET Pro를 팔고 Open을 무료로 둔다 | [35] |
| ESLint | 후원만. Open Collective 연 예산 약 $136.6k | [2] |
| hadolint | 후원만. Open Collective 연 예산 약 $2.5k | [9] |
| awesome-prometheus-alerts | 개인 maintainer, 후원 경로 확인 못 함 | [36] |

읽는 법 `[INFERENCE]`:

- 수만 stars의 도구도 후원만으로는 상근 인력 1명을 겨우 유지한다(ESLint). 1만 stars급은 연 수천 달러다(hadolint).
- rule 저장소는 대개 회사 제품의 무료 층이다. 유료 층은 "더 많은 rule"(Semgrep Pro, ET Pro), "더 큰 공유 데이터"(CrowdSec Premium), "운영 보증"(Nirmata)이다.
- 학생 팀 OSS에서 현실적인 경로는 GitHub Sponsors 수준의 후원이다. rule set은 사용자를 저장소로 다시 오게 하는 고리(새 rule 릴리스, "이 rule이 막은 사고" 기록) 역할을 한다.

## 6. Design lessons for this project

### 6.1 Two kinds of rules

사고 기반 rule은 두 경로로 갈라진다.

| | Local rule | Shared rule |
|---|---|---|
| 생기는 곳 | 내 서버의 사고 → LLM 제안 → 내가 승인 | local rule을 일반화해 공개 저장소에 PR |
| 근거 | 내가 본 사고 | 여러 사용자의 사고 또는 엔진 결함 issue |
| 기본 모드 | 승인 즉시 `enforce` 가능(사용자가 사고를 직접 봤다) | 받는 쪽에서는 `audit`으로 시작 |
| 성숙도 | 없음 | `sandbox` → `incubating` → `stable` → `deprecated` |
| 신뢰 근거 | 사용자 승인 | CI fixture + 정상 corpus 테스트 + maintainer 리뷰 + 서명 릴리스 |

5주 범위의 ratchet은 Local rule만으로 데모가 된다. Shared rule은 그 위에 얹는 확장이다 `[INFERENCE]`.

### 6.2 Rule format

선례에서 모은 필드를 합친 초안이다 `[INFERENCE]`.

```yaml
schema: ratchet.rule/v1           # Kyverno 형식 이전 사고를 피하려고 처음부터 버전을 둔다
id: compose.log-size-cap
title: Cap container log size
maturity: sandbox                 # sandbox | incubating | stable | deprecated (Falco)
phase: pre-deploy                 # pre-deploy | runtime | remediation
applies_to:                       # Falco required_engine_version, Kyverno minversion
  engine: { coolify: ">=4.5 <5" }
  docker: ">=24"
match:                            # 선언형 조건만. 임의 shell 금지
  cel: "service.logging.options['max-size'] == null"
on_violation:
  default_mode: audit             # audit | warn | enforce (Kyverno, Gatekeeper)
  fix: set_log_max_size           # action catalog id만 참조 (07 Layer 1)
  params: { max_size: "10m", max_file: 3 }
origin:
  incident_class: disk-full/logs  # 06 taxonomy 이름
  references:
    - https://github.com/Dokploy/dokploy/issues/5112
tests:
  must_fail: [fixtures/no-log-limit.compose.yaml]   # Nuclei의 재현 환경
  must_pass: [corpus/public-templates/**]           # Sigma Goodlog
```

| 결정 | 이유 |
|---|---|
| YAML 데이터, 실행 코드 아님 | `eslint-config-prettier`처럼 패키지 코드로 배포하면 공급망 위험을 그대로 받는다 [3]. Falco, Sigma, CrowdSec, Nuclei가 모두 YAML이다 |
| 조건식은 기존 언어 재사용 | CEL(Kyverno [15]) 또는 Rego(OPA, Trivy, KICS, Conftest [10][13][20]). 자체 DSL을 만들지 않는다 |
| 행동은 action catalog 참조만 | Nuclei가 `code` 템플릿에만 서명을 강제하는 이유와 같다 [29]. 정리 같은 행동은 플랫폼이 정의한 안전한 함수만 부른다 |
| `phase` 구분 | pre-deploy gate는 배포만 막는다. runtime과 remediation은 돌고 있는 앱에 닿으므로 위험 등급이 다르다 |
| `applies_to` 버전 범위 | 엔진 결함 rule(예: Dokploy의 빈 `routers: {}` [06](06-incident-taxonomy.md))은 특정 버전에서만 의미가 있다. 상류에서 고쳐지면 `deprecated`로 내린다. Sigma Emerging Threats가 시간이 지나면 가치가 떨어지는 것과 같다 [34] |

### 6.3 Publication path

| 단계 | 방식 | 선례 |
|---|---|---|
| 1. 제출 | 플랫폼 UI의 "share this rule" → 익명화(6.5) → 미리보기 → 사용자가 GitHub PR 생성 | awesome-prometheus-alerts `share --dry-run` [36] |
| 2. 기계 검사 | schema 검증, `must_fail` fixture에서 실패, 정상 corpus에서 통과, 중복 검사 | CrowdSec `hubtest` [27], Gatekeeper `gator verify` [19] |
| 3. 사람 리뷰 | maintainer가 성숙도를 정한다. 새 rule은 `sandbox` | Falco [21] |
| 4. 릴리스 | git tag + semver + 서명된 bundle(GitHub Release 또는 OCI) | Falco `falco-rules-x.y.z` [21], Trivy OPA bundle [10] |
| 5. 승격 | 일정 기간 + 보고된 false positive 0 → `incubating` → `stable` | Sigma test 기준 [34] |

### 6.4 Default vs opt-in

| Pack | 기본 상태 | 내용 |
|---|---|---|
| `default` | 설치 시 켬. 대부분 `enforce` | day one 안정 구조. 07 Layer 1–2 기본값(로그 한도, 리소스 한도, socket·privileged 금지, health gate). KICS Docker Compose query 21개 중 겹치는 것 [13] |
| `engine-<name>-<major>` | 엔진 감지 시 켬, `audit` | 알려진 엔진 결함 방어 rule. 06 S2 표의 플랫폼 결함 유형 |
| `extended` | opt-in | `incubating`, `sandbox` rule |
| `local` | 사용자 소유. pack 업데이트로 바뀌지 않는다 | 내 사고에서 나온 rule과 override(Netdata 우선순위 [38]) |

새 버전 pack에 rule이 추가되면 `stable`이어도 처음에는 `audit`으로 들어오고, 일정 기간 뒤나 사용자 승인으로 `enforce`가 된다. Netdata처럼 업그레이드로 새 rule이 바로 켜지는 방식 [38]은 경고에는 괜찮지만 배포를 막는 rule에는 위험하다 `[INFERENCE]`.

### 6.5 Anonymization of an incident-derived rule

| 남기는 것 | 지우는 것 | 근거 |
|---|---|---|
| rule 조건과 action id | 호스트 이름, 도메인, IP, 앱 이름, 이미지 레지스트리 경로 | CrowdSec은 로그를 보내지 않는다 [26] |
| 사고 유형(06 taxonomy 이름), 엔진·Docker 버전 | env 값, 비밀값, 로그 원문 | awesome-prometheus-alerts는 비밀값이 흔한 파일 형식을 건너뛴다 [36] |
| 합성 fixture(최소 Compose) | 실제 Compose 파일 | Nuclei는 실제 대상 대신 재현 환경을 요구한다 [31] |
| 공개 issue 링크 | 사고 보고서 | |

절차 `[INFERENCE]`:

1. 결정적 redaction이 먼저 돈다. Compose를 schema로 다시 쓰고 값 위치(env, labels, domains)를 placeholder로 바꾼다.
2. LLM은 rule을 일반화하는 데만 쓴다. LLM 출력은 다시 redaction과 schema 검증을 거친다. 앱 로그는 LLM 입력으로 신뢰하지 않는다는 07 원칙과 같다.
3. 사용자에게 보낼 내용을 그대로 보여 주고(`--dry-run`) 승인받는다. awesome-prometheus-alerts도 "rule 파일에도 내부 이름이 남을 수 있다"고 경고한다 [36].
4. 전송은 사용자 계정의 GitHub PR이다. 플랫폼이 중앙 서버로 몰래 보내는 telemetry를 만들지 않는다.

### 6.6 Keeping a bad shared rule from breaking everyone

| 층 | 장치 |
|---|---|
| 들어오기 전 | fixture + 정상 corpus 테스트, maintainer 리뷰, `sandbox` 시작 |
| 배포 채널 | 서명된 릴리스, tag가 아니라 digest 고정, 같은 major만 자동 follow [11][22] |
| 설치 시 | 새 rule은 `audit`. replay로 "최근 배포 N건 중 몇 건을 막았을지"를 보여 준 뒤 사용자가 `enforce`로 올림 [26] |
| 동작 중 | rule 하나가 배포를 막으면 막은 rule id와 pack 버전을 deploy record에 남기고, 사용자는 그 rule만 끌 수 있다(Checkov skip, hadolint `ignored` [8][12]) |
| 행동 rule | remediation은 `stable` + 서명 pack + action catalog 함수만. 데이터에 닿는 action은 07처럼 항상 승인 |
| 되돌리기 | pack을 이전 버전으로 되돌리는 명령. 로컬 override는 유지 |

### 6.7 Is a network effect plausible at small scale?

| 형태 | 필요한 규모 | 이 프로젝트에서 `[INFERENCE]` |
|---|---|---|
| 관측값 합의(CrowdSec blocklist) | 수천–수십만 설치, 6개월 이력 [26] | 불가 |
| rule 저장소(CrowdSec Hub, Sigma, Falco) | 기여자 수십 명이면 시작 가능. 가치는 리뷰 품질에서 나온다 | 가능. 같은 엔진(Coolify, Dokploy)을 쓰는 사람은 같은 결함을 겪는다 |
| audit hit 집계("이 rule이 몇 설치에서 몇 번 발동, FP 몇 건") | 수백 설치 이상이어야 숫자가 의미 있다 | 처음에는 GitHub issue로 FP를 받는다(Sigma 방식 [34]). opt-in 집계는 나중 |

소규모에서 실제로 작동하는 "network effect"는 **엔진 결함 rule**이다. 06에서 Coolify와 Dokploy의 최근 issue 300건 중 돌던 앱에 영향을 준 50건이 거의 모두 플랫폼 결함이었다. 한 사람이 겪은 엔진 결함은 같은 버전을 쓰는 모든 사람에게 해당한다. 그래서 "한 사용자의 사고 → rule → 같은 엔진 버전 사용자 전체 보호"는 통계 없이도 성립한다 `[INFERENCE]`.

### 6.8 Five-week scope

| 항목 | 5주 | 대략 노력 `[INFERENCE]` |
|---|---|---|
| rule schema v1 + CEL 평가기(pre-deploy phase) | Must(ratchet 본체) | 1–1.5 pw |
| `audit`/`warn`/`enforce` 모드 + deploy record에 rule id 기록 | Must | 0.5 pw |
| `default` pack을 git 저장소로, fixture CI | Must | 0.5–1 pw |
| pack 설치(git tag + checksum 고정) | Nice | 0.5 pw |
| "share this rule" → redaction → PR 생성 | Nice(데모 마지막 장면용) | 1 pw |
| replay(과거 배포에 새 rule 적용) | Nice | 0.5–1 pw |
| 서명, OCI 배포, 성숙도 자동 승격, telemetry | Skip | — |

## Interpretation

### Cost

Shared rule sets의 핵심 부품(schema, 평가기, 모드, git 저장소 + CI)은 ratchet 본체와 같다. 공유를 위해 더해지는 것은 redaction과 PR 생성 정도라 약 1–2 pw다. 서명, 배포 인프라, telemetry, 성숙도 운영은 5주 뒤의 일이다. 운영 비용의 대부분은 코드가 아니라 리뷰 시간이다. Coolify가 기여를 멈춘 이유가 그것이다 [40] `[INFERENCE]`.

### Depth

팀이 설명할 수 있는 주제가 분명하다: policy engine 설계(CEL/Rego), audit-then-enforce 롤아웃, 공급망 보안(서명, digest 고정, Trivy 사고), 익명화, 성숙도 모델. 모두 실제 사고와 선례로 근거를 댈 수 있다.

### Differentiation

| 질문 | 답 |
|---|---|
| 사용자의 코딩 에이전트(Claude Code)가 혼자 할 수 있는가 | rule 초안 작성과 PR 생성은 **할 수 있다.** 공유 저장소에 AGENTS.md 문장을 모으는 것도 할 수 있다. **할 수 없는 것**은 (1) 받은 rule을 모든 배포 경로에서 서버가 강제하는 것, (2) 새 rule을 audit 모드로 돌려 과거 배포에 replay하는 것, (3) 엔진 버전을 보고 해당 pack만 켜는 것이다. 이 셋은 서버에 상주해야 한다 |
| 기존 제품이 이미 하는가 | 정적 공유 rule은 있다. KICS Docker Compose query [13], Kyverno·Gatekeeper library(Kubernetes) [15][19], Netdata stock alert [38]. **셀프호스팅 PaaS용, 사고에서 나온, 서버가 강제하는 공유 rule pack은 찾지 못했다.** Coolify는 이미지 스캔 배포 gate를 코어에 넣었지만 공유 rule 형식은 아니다 [42] |
| 차별점 등급 | 5주 데모: 중간 이하. ratchet(local rule)이 데모 중심이고 공유는 마지막 장면 하나다. 장기 OSS: 중간–높음. 특히 엔진 결함 rule pack은 Coolify·Dokploy 사용자가 엔진을 바꾸지 않고도 얻는 가치라 채택 경로가 짧다 `[INFERENCE]` |

## Unverified

- Sigma 프로젝트의 자금 구조. README에 Nextron Systems 제품이 언급되지만 후원 관계는 확인하지 않았다.
- awesome-prometheus-alerts `share` 업로드 서버가 받은 파일을 얼마나 보관하는지. 문서는 IP를 저장하지 않는다고만 밝힌다 [36].
- Coolify 인스턴스가 `service-templates-latest.json`을 얼마나 자주 다시 받는지. 상수만 확인했다 [41].
- Grafana 대시보드 라이브러리의 업로드 검토 절차.
- Uptime Kuma에 monitor 정의를 공유하는 공식 생태계가 있는지. 조사하지 않았다.
- CapRover가 나쁜 one-click app을 처리한 사례.
- CrowdSec 누적 투자액. 1차 자료로는 2021 $5M과 2022 €14M만 확인했다. 합계 약 $20.6M은 Tracxn과 PitchBook(2차 자료)의 숫자다.
- 파일 수로 센 rule 수(semgrep-rules, Trivy, CrowdSec Hub, Nuclei)는 테스트나 라이브러리가 섞인 대략값이다.
- eslint-config-prettier 악성 버전 목록은 CVE 레코드 기준이고 JFrog는 10.1.6이 안전하다고 정정했다 [3]. 정확한 버전 목록은 이 문서 결론에 영향이 없어 더 확인하지 않았다.
- 6.8의 노력 수치는 모두 추정이다.

## Sources

1. ESLint, "Share Configurations" — https://eslint.org/docs/latest/extend/shareable-configs
2. ESLint Open Collective, GraphQL API `stats.yearlyBudget`, `totalAmountReceived(12 months)` (2026-12-06 조회) — https://opencollective.com/eslint
3. GitHub Advisory GHSA-f29h-pxvx-f335 / CVE-2025-54313 (eslint-config-prettier 등) — https://github.com/advisories/GHSA-f29h-pxvx-f335 ; JFrog 정정 — https://research.jfrog.com/post/eslint-config-prettier-hijack-10-1-6-safe
4. semgrep/semgrep-rules README, CONTRIBUTING — https://github.com/semgrep/semgrep-rules
5. Semgrep Rules License v1.0 — https://semgrep.dev/legal/rules-license
6. Opengrep 사이트와 README — https://www.opengrep.dev/ , https://github.com/opengrep/opengrep , https://github.com/opengrep/opengrep-rules
7. Semgrep, "Series D announcement" (2025-02) — https://semgrep.dev/blog/2025/series-d-announcement
8. hadolint README — https://github.com/hadolint/hadolint
9. hadolint Open Collective, GraphQL API `stats.yearlyBudget` — https://opencollective.com/hadolint
10. Trivy, "Built-in Checks" — https://trivy.dev/docs/latest/scanner/misconfiguration/check/builtin/ ; https://github.com/aquasecurity/trivy-checks
11. GitHub Advisory GHSA-69fq-xp46-6x23 / CVE-2026-33634, "Trivy ecosystem supply chain was briefly compromised" — https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23
12. Checkov README — https://github.com/bridgecrewio/checkov
13. KICS repository, `assets/queries/` (dockerCompose 21, dockerfile 48) — https://github.com/Checkmarx/kics
14. kubescape/regolibrary — https://github.com/kubescape/regolibrary ; FairwindsOps/polaris `pkg/config/checks` — https://github.com/FairwindsOps/polaris
15. kyverno/policies README, `.github/legacy-policy-migration.json`, `pod-security-vpol/` 샘플 — https://github.com/kyverno/policies
16. CNCF, "Cloud Native Computing Foundation Announces Kyverno's Graduation" (2026-03-24) — https://www.cncf.io/announcements/2026/03/24/cloud-native-computing-foundation-announces-kyvernos-graduation/
17. Nirmata Enterprise for Kyverno — https://nirmata.com/nirmata-enterprise-for-kyverno ; Nirmata funding (2025-02-10) — https://nirmata.com/2025/02/10/nirmata-announces-funding
18. Gatekeeper docs, "Handling Constraint Violations" (`enforcementAction`) — https://github.com/open-policy-agent/gatekeeper/blob/master/website/docs/violations.md
19. open-policy-agent/gatekeeper-library README — https://github.com/open-policy-agent/gatekeeper-library
20. Conftest, "Sharing policies" — https://github.com/open-policy-agent/conftest/blob/master/docs/sharing.md
21. falcosecurity/rules README, CONTRIBUTING(Rules Maturity Framework), `rules/*.yaml` — https://github.com/falcosecurity/rules
22. falcosecurity/falcoctl README — https://github.com/falcosecurity/falcoctl
23. CNCF, "Cloud Native Computing Foundation Announces Falco Graduation" (2024-02-29) — https://www.cncf.io/announcements/2024/02/29/cloud-native-computing-foundation-announces-falco-graduation
24. CrowdSec docs, "Community Blocklist" — https://docs.crowdsec.net/docs/next/central_api/community_blocklist
25. CrowdSec docs, "Central API (CAPI): introduction" — https://docs.crowdsec.net/docs/next/central_api/intro
26. CrowdSec, "The CrowdSec Data" (수치는 2026-11 기준) — https://www.crowdsec.net/our-data
27. CrowdSec docs, "Contributing to the Hub" — https://docs.crowdsec.net/docs/next/contributing/hub/intro/ ; https://github.com/crowdsecurity/hub
28. CrowdSec, "CrowdSec announces €14M in Series A funding" (2022-10-06) — https://www.crowdsec.net/blog/crowdsec-announces-series-a-funding ; "CrowdSec raises $5M" (2021-05-05) — https://www.crowdsec.net/blog/fundraiser-announcement
29. ProjectDiscovery docs, "Template Signing" — https://docs.projectdiscovery.io/templates/reference/template-signing
30. GitHub Advisory GHSA-7h5p-mmpp-hgmm / CVE-2024-43405 — https://github.com/projectdiscovery/nuclei/security/advisories/GHSA-7h5p-mmpp-hgmm
31. nuclei-templates CONTRIBUTING — https://github.com/projectdiscovery/nuclei-templates/blob/main/CONTRIBUTING.md
32. ProjectDiscovery, "$25 Million Series A" — https://projectdiscovery.io/blog/announcing-projectdiscovery-cloud-platform-25-million-series-a-2
33. Sigma rules specification, `status` — https://github.com/SigmaHQ/sigma-specification
34. SigmaHQ/sigma `Releases.md`, LICENSE(DRL 1.1), 릴리스 r2026-07-01, `rules*/` status 집계 — https://github.com/SigmaHQ/sigma
35. Proofpoint Emerging Threats Rules 목록과 ET Open `suricata-7.0.3` tarball의 LICENSE — https://rules.emergingthreats.net/
36. samber/awesome-prometheus-alerts CONTRIBUTING, `cli/README.md`, LICENSE, `_data/rules.yml`, commit "share your own alerting rules" (2026-12-02) — https://github.com/samber/awesome-prometheus-alerts
37. monitoring-mixins/website `mixins.json` — https://github.com/monitoring-mixins/website
38. Netdata `src/health/health.d/`, `src/health/REFERENCE.md`, `src/health/overriding-stock-alerts.md` — https://github.com/netdata/netdata/tree/master/src/health
39. Grafana docs, "Import dashboards" — https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/import-dashboards/
40. Coolify docs, "Add a new service template to Coolify" — https://coolify.io/docs/contribute/service
41. Coolify `config/constants.php`(service templates CDN), issue #12699 와 fix commit a6dc4ca87 (2026-11-28) — https://github.com/coollabsio/coolify/issues/12699 , https://github.com/coollabsio/coolify/commit/a6dc4ca87
42. Coolify `app/Services/ImageScan/SecurityGate.php` (v4.7, #12478, 2026-11-06) — https://github.com/coollabsio/coolify/blob/main/app/Services/ImageScan/SecurityGate.php
43. Dokploy/templates README, CONTRIBUTING — https://github.com/Dokploy/templates
44. caprover/one-click-apps README — https://github.com/caprover/one-click-apps
45. GitHub REST API `repos/{owner}/{repo}`와 `git/trees` (stars, forks, pushed_at, license, 파일 수; 2026-12-06 수집)
