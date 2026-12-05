---
scope: 나만무 아이디어 조사 2차 — 상시 운영 에이전트 후보
role: Q6. 소형 셀프호스팅 서버에서 무엇이 자주 깨지는가, 운영 에이전트가 설계 문서 없이 얼마나 처리할 수 있는가
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q6: Incident taxonomy for a small self-hosted server

## Summary

- **판정: 설계 문서가 없어서 막히는 장애는 적다. 막히는 이유는 대부분 다른 곳에 있다.** 손으로 분류한 운영 중 장애 23건 중 에이전트가 혼자 끝낼 수 있는 것(A)이 8건(35%), 롤백이나 재시작으로 복구하고 넘길 수 있는 것(B)이 6건(26%), 보고만 할 수 있는 것(C)이 9건(39%)이다. C의 원인은 주로 외부 권한(DNS, 도메인, CDN), 데이터 파괴 위험(DB 정리, 침해된 호스트), 원인 불명이다. 앱의 설계 의도가 없어서 C가 된 사례는 없다. 표본이 작고 편향이 크다(아래 Method).
- **소형 셀프호스팅에서 가장 흔한 문제는 야간 크래시가 아니라 배포 시점 실패다.** 4개 PaaS의 Q&A 480건 중 장애 보고는 129건이다. 그중 배포·첫 기동 실패가 90건, 이미 돌던 서비스의 장애가 28건이다(약 3:1). 배포 실패 원인은 사용자 설정(env, 포트, Dockerfile, 도메인)이 약 56%다.
- **운영 중 장애 중 가장 흔한 유형은 프록시 502/라우팅, 인증서(ACME), 디스크다.** 이슈 제목 키워드 수(11,755건)에서도 인증서(293)와 프록시 오류(129)가 디스크(25)나 OOM(23)보다 훨씬 많다.
- **플랫폼 자신이 큰 장애 원인이다.** 최근 이슈 300건(Coolify, Dokploy) 중 이미 돌던 앱에 영향을 준 50건은 거의 모두 플랫폼 결함이다. 예: Traefik 설정에 빈 `routers: {}`를 써서 모든 앱 라우팅이 멈춘다, 이미지 pull 실패 후 서비스가 내려간 채로 남는다, 백업이 빈 파일인데 성공으로 기록된다. Q&A 운영 장애 23건 중에도 8건이 플랫폼 기인이다. 이 영역은 플랫폼이 trust pyramid의 layer 1이므로 운영 에이전트가 가장 강한 자리다 `[INFERENCE]`.
- **앱 코드가 분명한 원인인 운영 장애는 표본에서 23건 중 최대 3건이다.** 다만 앱 버그는 PaaS 포럼이 아니라 프레임워크 커뮤니티로 가므로 과소 집계된다. 대규모 서비스 기준선으로 Microsoft Teams 고심각도 장애 152건 연구는 원인의 27%가 코드 버그이고, **80% 가까이를 코드나 설정 수정 없이 완화했다**고 보고한다 [1].
- **A 유형의 자동 조치는 대부분 LLM 없이 규칙으로 된다.** Coolify는 디스크 사용률 임계값 기반 Docker cleanup을 이미 돌린다 [15]. 헬스체크 기반 롤링 업데이트도 있다 [14]. 따라서 LLM 운영 에이전트의 차별점은 A가 아니라 B(배포 이력과 diff를 근거로 한 롤백 판단 + 재현 정보가 담긴 인수인계)와 C(원인 범주를 빨리 좁힌 진단 보고)에 있다 `[INFERENCE]`.
- **자동 조치의 최대 위험은 데이터 상태다.** 롤백은 DB 스키마나 외부 상태를 되돌리지 않는다 [12][14]. `docker system prune --volumes`는 볼륨을 지운다 [5]. 이 두 경계를 넘는 행동은 승인 대상으로 둬야 한다.

## Method

| Sample | 내용 | 크기 | 분류 방법 |
|---|---|---|---|
| S1 | Coolify, Dokploy, CapRover, Dokku의 GitHub Discussions **Q&A** 카테고리 최신 글 각 120건 [18] | 480 | LLM 분류기(claude-haiku, eval `judge_batch`)로 종류·유형·원인 위치를 붙였다. "운영 중 장애"로 분류된 28건은 본문과 채택 답변을 직접 읽고 다시 분류했다. 5건은 장애가 아니거나(패널 느림, 설정 질문) 플랫폼 관리 화면 문제라 제외했다 → **n=23** |
| S2 | Coolify, Dokploy GitHub Issues 최신 각 150건(PR 제외) [19] | 300 | LLM 분류기로 "이미 돌던 워크로드에 영향" 여부와 유형을 붙였다. 해당 50건은 제목을 직접 확인했다 |
| S3 | 4개 저장소 전체 이슈의 제목 키워드 검색 건수(GitHub search API) [19] | 11,755 | 키워드 일치만. 기능 요청도 섞인다 |
| Baseline | Ghosh et al., SoCC 2022. Microsoft Teams 고심각도 장애 152건, 12개월, 두 연구자가 open coding, Cohen's kappa 0.88–0.98 [1] | 152 | 논문 분류 그대로 |

S1 기간: Coolify 2025-06-09 ~ 2026-10-27, Dokploy 2025-10-01 ~ 2026-10-27, CapRover 2022-05-15 ~ 2026-09-09, Dokku 2022-10-20 ~ 2026-05-03. S2 기간: Coolify 2026-10-30 ~ 2026-12-05, Dokploy 2026-10-23 ~ 2026-12-05.

### Bias

| Bias | 방향 |
|---|---|
| PaaS 포럼 선택 편향 | 사용자는 플랫폼이 원인일 것 같을 때 PaaS 포럼에 묻는다. 앱 로직 버그, 느린 쿼리, 외부 API 장애는 과소 집계된다 |
| 이슈 트래커는 정의상 플랫폼 결함 모음 | S2의 "플랫폼 기인 비율"은 실제 장애 분포가 아니라 "플랫폼이 장애를 만드는 방식의 목록"으로만 읽는다 |
| 자가 해결된 장애는 안 보인다 | 디스크 정리, 재시작처럼 사용자가 혼자 고친 장애는 글로 남지 않는다. 쉬운 A 유형이 과소 집계될 수 있다 |
| LLM 분류 잡음 | S1 배포 실패 90건 표본 확인에서 오분류가 보였다(예: 백업 실패를 build_failure로, 개발 환경 질문을 배포 실패로). 배포 실패 분포는 대략값으로만 쓴다 |
| 수작업 분류자 1인 | A/B/C 판정은 이 문서 작성자 혼자 했다. 교차 검증이 없다 |
| 규모 차이 | Baseline은 대규모 서비스다. 단일 VPS와 장애 구성이 다르다(트래픽 failover, 파트너 팀 같은 범주가 VPS에는 없다) |

## What breaks most often

### S1: Q&A 480건의 종류

| Kind | Coolify | Dokploy | CapRover | Dokku | Total |
|---|---|---|---|---|---|
| How-to / 기능 질문 | 83 | 87 | 97 | 84 | 351 (73%) |
| 배포·첫 기동 실패 | 24 | 24 | 14 | 28 | 90 (19%) |
| 운영 중 장애 | 8 | 7 | 8 | 5 | 28 (6%) |
| 플랫폼 설치·업그레이드 실패 | 5 | 2 | 1 | 3 | 11 (2%) |

배포 실패 90건의 유형(자동 분류): env/secret/설정 23, 빌드 실패 21, 프록시 라우팅 18, DNS·도메인·네트워크 6, 인증서 6, 성능 4, 외부 의존성 3, DB 연결 3, 크래시 루프 2, 포트 충돌 2, DB 마이그레이션 1, 앱 로직 1. 원인 위치: 사용자 설정 50, 플랫폼 13, 호스트 자원 10, 불명 9, 외부 7, 앱 코드 1.

### S3: 이슈 제목 키워드 건수 (전체 기간)

| Keyword group | Coolify | Dokploy | CapRover | Dokku | Sum |
|---|---|---|---|---|---|
| disk (`disk space`, `no space left`, …) | 11 | 6 | 3 | 5 | 25 |
| memory (`OOM`, `out of memory`, `memory leak`, …) | 7 | 10 | 3 | 3 | 23 |
| crash loop (`restarting`, `restart loop`, …) | 27 | 6 | 11 | 11 | 55 |
| DB connection (`connection refused`, `too many connections`, …) | 10 | 6 | 10 | 9 | 35 |
| migration | 18 | 18 | 8 | 18 | 62 |
| certificate / SSL / ACME | 85 | 54 | 81 | 73 | 293 |
| proxy (`502`, `bad gateway`, `504`, `404 page not found`) | 41 | 24 | 37 | 27 | 129 |
| port conflict | 3 | 2 | 2 | 3 | 10 |
| performance (`slow`, `high cpu`, `timeout`, …) | 67 | 16 | n/a | 16 | 99+ |
| security (`malware`, `hacked`, `miner`, …) | 5 | 3 | n/a | 1 | 9+ |
| build failed | 54 | 16 | 23 | 44 | 137 |
| Total issues | 4,409 | 2,481 | 1,879 | 2,986 | 11,755 |

n/a는 검색 API rate limit으로 값을 얻지 못했다. migration에는 플랫폼 자체 DB 마이그레이션도 섞인다. env(381), DNS/domain(594), backup(408) 키워드는 기능 요청 비중이 너무 커서 표에서 뺐다.

### S2: 이미 돌던 워크로드에 영향을 준 플랫폼 결함 (최근 300건 중 50건)

| Subsystem | 예 |
|---|---|
| 프록시 설정 생성 | Dokploy가 빈 `routers: {}`를 쓰면 Traefik이 모든 동적 설정을 무시한다 [dokploy#6179](https://github.com/Dokploy/dokploy/issues/6179), [dokploy#6222](https://github.com/Dokploy/dokploy/issues/6222). YAML 들여쓰기 오류 [dokploy#6197](https://github.com/Dokploy/dokploy/issues/6197). Traefik이 재부팅 후 안 뜨고 아무것도 복구하지 않는다 [dokploy#5960](https://github.com/Dokploy/dokploy/issues/5960) |
| 재시작·pull 경로 | 이미지 pull 실패 시 서비스가 내려간 채 남는다 [coolify#12485](https://github.com/coollabsio/coolify/issues/12485), [coolify#12567](https://github.com/coollabsio/coolify/issues/12567) |
| 백업 무결성 | tar 실패에도 exit 0이라 빈 아카이브를 정상 백업으로 센다 [dokploy#6238](https://github.com/Dokploy/dokploy/issues/6238). 보존 정책이 이름 접두사가 겹치는 다른 볼륨의 백업을 지운다 [dokploy#6237](https://github.com/Dokploy/dokploy/issues/6237) |
| 호스트 자원 | 모니터링 에이전트(Sentinel)가 dockerd를 OOM까지 키워 컨테이너 DNS가 깨진다(27시간에 OOM kill 7회) [coolify#12518](https://github.com/coollabsio/coolify/issues/12518). 로그 읽기 timeout이 고아 프로세스를 남겨 dockerd CPU 200% [dokploy#5872](https://github.com/Dokploy/dokploy/issues/5872) |
| 설정 변형 | 4.5.x 업그레이드 후 기존 변수의 백슬래시가 두 배가 된다 [coolify#12408](https://github.com/coollabsio/coolify/issues/12408) |
| 보안 노출 | Pi-hole 원클릭 템플릿이 공개 서버에서 open resolver가 된다 [coolify#12699](https://github.com/coollabsio/coolify/issues/12699) |

이 표의 결함 대부분은 "설정 파일이 유효한가", "백업 파일이 비어 있지 않은가", "pull 실패 시 이전 컨테이너가 살아 있는가" 같은 **플랫폼 자신의 불변식 검사**로 잡힌다. 앱 코드를 볼 필요가 없다 `[INFERENCE]`.

## Taxonomy

분류 기준:

- **A** 에이전트가 혼자 서비스를 복구하고 원인까지 해소한다. 앱 코드 변경이나 설계 판단이 필요 없다.
- **B** 에이전트가 롤백, 재시작, 격리로 서비스를 복구한다. 근본 수정은 사용자(또는 사용자의 코딩 에이전트)에게 재현 정보와 함께 넘긴다.
- **C** 에이전트는 탐지와 진단 보고만 한다. 조치에 외부 권한, 비밀값, 데이터 파괴 판단, 또는 아직 모르는 원인이 걸려 있다.

| Incident type | Example evidence | Detection signal | Diagnosis needs code? | Needs design intent? | Auto remediation | Risk of auto-action | Frequency signal | Class |
|---|---|---|---|---|---|---|---|---|
| Disk full: 로그 | Traefik 재시도 루프 로그가 디스크를 채운다 [dokploy#5112](https://github.com/Dokploy/dokploy/issues/5112). Docker `json-file` 기본값은 회전 없음(`max-size` -1) [3][4] | 디스크 사용률 추세, `/var/lib/docker/containers/*-json.log` 크기 | 아니오 | 아니오 | 로그 회전 설정, 큰 로그 truncate, 로그 폭주 원인 컨테이너 표시 | 낮음. 증거 로그를 지우기 전에 사본이나 요약을 남겨야 한다 | S3 disk 25. S1 운영 장애 3/23 | A |
| Disk full: 이미지·빌드 캐시 | Railpack buildx 상태 볼륨 55GB [coolify#10766](https://github.com/coollabsio/coolify/discussions/10766). containerd snapshot 40GB [coolify#7270](https://github.com/coollabsio/coolify/issues/7270). 배포할수록 디스크가 차서 env 파일 쓰기 실패 [dokku#6882](https://github.com/dokku/dokku/discussions/6882) | 디스크 임계값, `docker system df` | 아니오 | 아니오 | dangling 이미지·빌드 캐시 prune. Coolify는 임계값 기반 자동 cleanup을 이미 한다 [15] | 낮음. 롤백용 직전 이미지는 남겨야 한다 | 위와 같음 | A |
| Disk full: 볼륨·DB 데이터 | MySQL binlog 60개 × 1.1GB로 디스크가 찬다 [coolify#10626](https://github.com/coollabsio/coolify/issues/10626). Supabase Postgres 745GB bloat [coolify#6910](https://github.com/coollabsio/coolify/discussions/6910) | 볼륨별 사용량 추세, DB 로그 `No space left on device` | 일부(어떤 데이터가 버려도 되는지) | **예**. 데이터 보존 정책은 사용자 결정이다 | 없음. binlog 보존 기간 설정 같은 제안만 | **높음**. `prune --volumes`는 익명 볼륨을 지운다 [5]. `VACUUM FULL`은 잠금을 건다 | S1 1/23 | C |
| OOM: 빌드 | Next.js 재빌드가 3.6GB를 써 서버 전체가 응답 불가 [coolify#6656](https://github.com/coollabsio/coolify/issues/6656). 빌드가 같은 서버의 다른 사이트를 느리게 만든다 [caprover#2080](https://github.com/caprover/caprover/discussions/2080) | 배포 시각과 겹치는 메모리·load 급증, 커널 OOM 로그 | 아니오 | 아니오 | 빌드 직렬화, 빌드 컨테이너 메모리 제한, 원격 빌드로 이동 | 낮음 | S1 1/23(A로 분류). S3 memory 23 | A |
| OOM: 앱 메모리 누수·폭주 | 헬스체크 실험 중 컨테이너가 메모리를 다 먹어 SSH도 겨우 된다 [dokploy#3492](https://github.com/Dokploy/dokploy/discussions/3492). Laravel 앱이 몇 시간 뒤 timeout, 재시작하면 회복 [dokku#5552](https://github.com/dokku/dokku/discussions/5552) | 컨테이너 RSS 추세, `OOMKilled` 상태, 재시작 횟수 | 근본 원인은 예 | 수정에는 예 | 재시작, 메모리 상한 설정, 직전 배포와 상관이 있으면 롤백 | 중간. Docker는 컨테이너 OOM 우선순위를 조정하지 않아 어떤 컨테이너든 죽을 수 있다 [6] | S1 2/23 | B |
| Crash loop after deploy | umami 원클릭 서비스가 DB가 없어 계속 재시작 [coolify#12412](https://github.com/coollabsio/coolify/issues/12412). MongoDB 시작 스크립트가 exit 0으로 끝나 재시작 루프 [dokploy#6051](https://github.com/Dokploy/dokploy/issues/6051) | 재시작 횟수, exit code, 헬스체크, 배포 시각과의 상관 | 수정에는 예 | 수정에는 예. 롤백에는 아니오 | 직전 정상 이미지로 롤백. Coolify는 헬스체크가 있으면 배포 중에 이미 막는다 [14] | 중간–높음. 롤백은 DB 스키마·외부 상태를 되돌리지 않는다 [12][14] | S1 배포 실패 2/90, 운영 0/23. S3 55 | B |
| Bad env / secret | 업그레이드 후 변수의 백슬래시가 두 배 [coolify#12408](https://github.com/coollabsio/coolify/issues/12408). Build secret이 런타임 값을 덮는다 [coolify#12409](https://github.com/coollabsio/coolify/issues/12409) | 기동 로그의 `missing`/`undefined` 오류, 릴리스 간 env diff | 대개 아니오(로그가 변수 이름을 말한다) | 값을 정하는 데는 예 | 직전 릴리스의 env로 되돌리기 | 중간. 비밀값을 에이전트가 만들어 낼 수 없다 | S1 배포 실패 23/90(최다) | B |
| DB connection / exhaustion | DB 헬스체크가 I/O 정체 중 연결을 쌓아 `max_connections` 100을 8분 만에 소진, 서버 전체 잠김 [coolify#9939](https://github.com/coollabsio/coolify/issues/9939) | `too many clients` 로그, 연결 수, 앱의 `ECONNREFUSED` | 풀 설정 원인이면 예 | 아니오 | 앱 재시작으로 연결 해제, 유휴 연결 종료, 헬스체크 주기 완화 | 중간. 진행 중 트랜잭션을 끊을 수 있다 | S1 배포 3/90. S3 35 | B |
| DB migration failure | 대표 사례는 표본에 거의 없다(S1 1건). Heroku는 release 단계 실패 시 새 릴리스를 배포하지 않는다 [13] | release/predeploy 명령 exit code | 예 | **예** | 배포 전 단계에서 실패를 잡고 배포를 막는 것만 가능. 적용 후 실패는 조치 없음 | **매우 높음**. 신·구 버전이 같은 스키마로 함께 돌아야 한다 [14]. 백업 경로 오류가 데이터 손실로 이어진 사례 [17] | S1 1/90. S3 62(플랫폼 자체 마이그레이션 포함) | 배포 전 gate, 그 뒤는 C |
| Cert expiry / ACME failure | 사설 VPS라 80번 포트가 닫혀 HTTP-01 갱신이 조용히 실패, 3개월 뒤 만료 [dokploy#3023](https://github.com/Dokploy/dokploy/discussions/3023). DNS를 고친 뒤에도 Traefik이 ACME를 다시 시도하지 않아 프록시 재시작이 필요 [dokploy#3724](https://github.com/Dokploy/dokploy/issues/3724) | 인증서 남은 일수 probe, ACME 오류 로그 | 아니오 | 아니오 | 재시도·프록시 재시작은 A. DNS 레코드나 DNS-01 자격 증명은 사용자 몫 | 낮음. 단 실패 재시도는 시간당 식별자별 5회 제한이 있다 [11] | S3 293(2위). S1 운영 3/23, 배포 6/90 | A(재시도) / C(DNS·포트) |
| Proxy 502 / routing | 배포 후 간헐 504, 프록시 재시작으로만 회복 [coolify#11257](https://github.com/coollabsio/coolify/discussions/11257). env 변경 후 500, Traefik 재시작으로 회복 [dokploy#3547](https://github.com/Dokploy/dokploy/discussions/3547). Next.js가 두 네트워크 중 하나에만 bind해 무작위 502 [dokploy#5074](https://github.com/Dokploy/dokploy/issues/5074). 응답 헤더가 nginx 버퍼보다 커서 502 [caprover#1597](https://github.com/caprover/caprover/discussions/1597) | 외부 synthetic probe, 프록시 access log의 5xx와 컨테이너 상태 비교 | 대개 아니오. 앱이 잘못된 주소에 bind하면 앱 설정 | 아니오 | 프록시 reload·재시작, 플랫폼이 생성한 라우팅 설정 재생성, 버퍼 상향 | 낮음 | S1 운영 최다(자동 분류 8/28), 배포 18/90. S3 129 | A (앱 bind 문제는 B) |
| Port conflict | 업그레이드 뒤 이전 세대 컨테이너가 남아 `port is already allocated` [coolify#12124](https://github.com/coollabsio/coolify/issues/12124) | 기동 오류 메시지 | 아니오 | 아니오 | 플랫폼 label이 붙은 고아 컨테이너 제거 | 낮음–중간. 플랫폼 소유가 아닌 컨테이너는 건드리면 안 된다 | S3 10. S1 배포 2/90 | A |
| Dependency / external outage | 루트 도메인 만료 [caprover#1465](https://github.com/caprover/caprover/discussions/1465). CDN 뒤로 옮긴 뒤 패널 로그·셸 접속 불가 [dokploy#2789](https://github.com/Dokploy/dokploy/discussions/2789). dockerd 비대로 컨테이너 DNS `EAI_AGAIN` [coolify#12518](https://github.com/coollabsio/coolify/issues/12518) | 외부 호출 오류율, DNS 오류, 도메인·인증서 만료일 | 아니오 | 아니오 | 없음. 사전 경고(도메인 만료일)만 | 중간. 원인을 배포로 오인해 불필요한 롤백을 할 수 있다 | Baseline 16.4% [1]. 표본에서는 과소 집계 | C |
| Slow queries / perf regression | Next.js 컨테이너가 부하 변화 없이 가끔 응답을 멈춘다 [coolify#6284](https://github.com/coollabsio/coolify/discussions/6284). 정적 파일도 1초 이상, 간헐 502 [dokku#6549](https://github.com/dokku/dokku/discussions/6549) | p95 지연, CPU, 배포 시각과의 상관 | 예 | 예 | 배포와 상관이 있으면 롤백, 없으면 없음 | 중간 | S3 99+. S1 운영 5/28(자동 분류, 일부는 패널 성능) | B(배포 상관) / C |
| App logic bug | 표본에 거의 없다(S1 1/90). Baseline에서 코드 버그는 원인 27%이고 탐지가 가장 늦다 [1] | 5xx·예외 로그가 있을 때만. 200 OK로 틀린 값을 내면 안 보인다 | 예 | **예** | 크래시나 5xx 급증이 배포와 겹치면 롤백 | 중간 | 표본에서 과소 집계 | B(탐지되면) / C |
| Security incident | 새 Dokploy 설치가 노출된 3000번 포트로 수 분 안에 관리자 계정을 빼앗기고 root 키 주입·채굴기 설치 [dokploy#5156](https://github.com/Dokploy/dokploy/issues/5156). Docker가 publish한 포트는 ufw 규칙을 우회한다 [8] | 새 관리자 계정, `authorized_keys` 변경, 모르는 컨테이너, CPU 급증, 채굴 풀로의 외부 연결 | 아니오 | 아니오 | 격리·알림까지. 침해된 호스트는 재구축이 정답이라 자동 복구 불가 | **높음**. 에이전트 자신이 Docker socket(= 호스트 root)을 쥔다 | S3 9+. 1건이 여러 보고(댓글 다수)로 이어진다 | C (예방은 layer 1) |
| Platform self-defect | S2 표 전체. Traefik 설정 오류, pull 실패 후 다운, 빈 백업 | 플랫폼 불변식 검사(설정 유효성, 백업 크기, 컨테이너 수) | 아니오 | 아니오 | 플랫폼 설정 재생성, 이전 컨테이너 복구, 백업 재시도 | 낮음–중간 | S2 50/300이 워크로드 영향. S1 운영 8/23 | A |
| Host / runtime drift | `apt upgrade`로 Docker가 올라가 CapRover가 API 버전 오류로 재시작 루프 [caprover#2357](https://github.com/caprover/caprover/discussions/2357). Docker의 `--link` 동작 변경으로 ambassador가 계속 재시작 [dokku#8185](https://github.com/dokku/dokku/discussions/8185) | 플랫폼 로그의 API 버전 오류, 패키지 변경 이력 | 아니오 | 아니오 | 패키지 고정, 이전 버전으로 되돌리기, 플랫폼 업그레이드 제안 | 중간. 호스트 패키지 변경은 다른 서비스에 영향 | S1 2/23 | B |

## Hand-labeled running incidents (S1, n=23)

| ID | 유형 | 원인 위치 | 에이전트가 할 수 있는 일 | Class |
|---|---|---|---|---|
| [coolify#10766](https://github.com/coollabsio/coolify/discussions/10766) | 디스크: 빌드 캐시 | 플랫폼 | `buildx prune` | A |
| [coolify#11257](https://github.com/coollabsio/coolify/discussions/11257) | 프록시 504 | 플랫폼 | 프록시 재시작, 플랫폼 버그 보고 | A |
| [coolify#7316](https://github.com/coollabsio/coolify/discussions/7316) | 예약 작업이 정확히 5분에 실패 | 플랫폼 기본값 변경 | 실패 시각 패턴으로 timeout 진단, 값 상향 제안 | A |
| [dokploy#3547](https://github.com/Dokploy/dokploy/discussions/3547) | env 변경 후 500 | 플랫폼(Traefik 갱신) | Traefik 재시작 | A |
| [caprover#2080](https://github.com/caprover/caprover/discussions/2080) | 빌드가 다른 사이트를 느리게 함 | 플랫폼 구조 | 빌드 자원 제한, 원격 빌드 | A |
| [caprover#1653](https://github.com/caprover/caprover/discussions/1653) | 도메인 강제 변경 후 전 사이트 다운 | 사용자 설정 변경 | 플랫폼 설정 롤백 | A |
| [caprover#1597](https://github.com/caprover/caprover/discussions/1597) | 502, `upstream sent too big header` | 프록시 기본값 | `proxy_buffer_size` 상향 | A |
| [dokku#6882](https://github.com/dokku/dokku/discussions/6882) | 배포마다 디스크가 참, env 유실 | 플랫폼·호스트 | 이미지·캐시 정리 | A |
| [coolify#7160](https://github.com/coollabsio/coolify/discussions/7160) | 1–2일마다 서비스 실패, 재부팅으로 회복 | 불명 | 재시작, 증거 수집 | B |
| [coolify#6284](https://github.com/coollabsio/coolify/discussions/6284) | 컨테이너가 가끔 응답 중지 | 불명(앱 추정) | 재시작, 인수인계 | B |
| [dokploy#3492](https://github.com/Dokploy/dokploy/discussions/3492) | 폭주 컨테이너 OOM | 사용자 설정 | 해당 컨테이너 중지·메모리 상한 | B |
| [caprover#2357](https://github.com/caprover/caprover/discussions/2357) | Docker 업그레이드 후 플랫폼 재시작 루프 | 호스트 변경 | Docker 버전 되돌리기(승인) | B |
| [dokku#8185](https://github.com/dokku/dokku/discussions/8185) | ambassador 재시작 루프 | 호스트·플랫폼 | 알려진 우회책 적용 | B |
| [dokku#5552](https://github.com/dokku/dokku/discussions/5552) | Laravel이 몇 시간 뒤 timeout | 앱 추정 | 재시작, 인수인계 | B |
| [coolify#6910](https://github.com/coollabsio/coolify/discussions/6910) | Postgres 745GB bloat | 데이터 | 진단 보고 | C |
| [dokploy#3023](https://github.com/Dokploy/dokploy/discussions/3023) | 인증서 만료(HTTP-01 불가) | 사용자 환경 | 만료 전 경고, DNS-01 전환 안내 | C |
| [dokploy#2760](https://github.com/Dokploy/dokploy/discussions/2760) | 10초간 502 폭발 | 불명 | access log와 배포 이력 대조 보고 | C |
| [dokploy#2789](https://github.com/Dokploy/dokploy/discussions/2789) | CDN 뒤에서 로그·셸 불가 | 외부 | 원인 설명 | C |
| [caprover#2224](https://github.com/caprover/caprover/discussions/2224) | 모든 컨테이너가 주기적으로 재생성 | 불명 | 이벤트 로그 수집 보고 | C |
| [caprover#2135](https://github.com/caprover/caprover/discussions/2135) | 인증서 갱신 실패 → 재부팅 후 플랫폼 기동 실패 | 플랫폼 | 플랫폼이 죽으면 플랫폼 안의 에이전트도 죽는다 | C |
| [caprover#1465](https://github.com/caprover/caprover/discussions/1465) | 루트 도메인 만료 | 외부 | 사전 경고만 | C |
| [dokku#6549](https://github.com/dokku/dokku/discussions/6549) | 느린 응답, 간헐 502 | 불명 | 진단 보고 | C |
| [dokku#6499](https://github.com/dokku/dokku/discussions/6499) | 구버전이라 인증서 갱신 불가 | 플랫폼 구버전 | 업그레이드 제안 | C |

원인 위치 합계: 플랫폼 8, 불명 4, 사용자 설정 변경 3, 앱·데이터 3, 호스트 변경 2, 외부 2, 프록시 기본값 대 앱 1.

## Baseline: large-scale service (Ghosh et al. 2022)

| Root cause [1] | Share | Mitigation [1] | Share |
|---|---|---|---|
| Code bug | 27.0% | Rollback | 22.4% |
| Dependency failure | 16.4% | Infra change (failover, scale, reboot) | 21.1% |
| Infrastructure | 15.8% | External fix | 15.8% |
| Deployment error | 13.2% | Config fix | 13.2% |
| Config bug | 12.5% | Ad-hoc fix | 11.8% |
| Database / network | 10.5% | Code fix | 7.9% |
| Auth failure | 4.6% | Transient | 7.9% |

같은 논문의 관련 결과:

- 원인의 40%가 코드·설정 버그였지만 80% 가까이는 코드나 설정 수정 없이 완화했다 [1].
- 배포 오류의 55%가 인증서 관리였다 [1].
- 설정 버그와 인증서 만료는 **원인 범주만 정해지면** 롤백이나 설정 갱신으로 빨리 완화된다. 저자들은 거친 원인 범주를 빨리 찾는 도구를 제안한다 [1].
- 코드 버그와 의존성 장애는 탐지가 가장 늦다 [1].
- 원인을 찾은 뒤에도 30%가 문서·절차 부족과 수동 배포 단계 때문에 완화가 늦었다 [1].

Google SRE도 장애의 약 70%가 운영 중인 시스템의 변경에서 온다고 하고, 점진 배포, 빠른 탐지, 안전한 롤백을 처방한다 [2]. 배포 이력을 쥔 플랫폼이 "무엇이 바뀌었나"를 먼저 묻는 것이 맞는 출발점이라는 근거다.

## What existing platforms already automate

| 기능 | 현재 상태 | 의미 |
|---|---|---|
| 디스크 cleanup | Coolify는 디스크 사용률이 `docker_cleanup_threshold` 이상이면 cleanup을 돌리고 전후 사용률을 기록한다 [15]. Dokploy는 임계값 트리거를 요청받은 상태다 [dokploy#6200](https://github.com/Dokploy/dokploy/issues/6200) | A 유형 일부는 규칙으로 이미 해결됐다 |
| 배포 중 헬스체크 게이트 | Coolify는 새 컨테이너가 unhealthy면 제거하고 기존 컨테이너를 유지한다. 헬스체크가 없으면 "시작됨"을 "준비됨"으로 본다 [14] | 배포 직후 크래시 루프는 헬스체크가 있을 때만 막힌다. 배포 몇 시간 뒤의 장애는 대상이 아니다 |
| 재시작 정책 | Docker restart policy는 10초 이상 떠 있던 컨테이너에만 적용된다 [7] | 무한 재시작은 막지만 원인을 알려 주지는 않는다 |
| Swarm 자동 롤백 | Dokploy는 Swarm 헬스체크 기반 자동 롤백을 문서화한다 ([01](01-self-hosted-paas.md)) | 배포 업데이트 중에만 작동한다 |

## Interpretation

### A/B/C share

| Sample | A | B | C | 비고 |
|---|---|---|---|---|
| S1 운영 장애, 수작업 (n=23) | 8 (35%) | 6 (26%) | 9 (39%) | PaaS 포럼 편향. 앱 버그 과소 |
| Baseline 완화 방식 (n=152) [1] | 운영 조치(롤백 + 인프라 변경 + transient) 51.4% | | 코드 수정 7.9%, 외부 팀 15.8% | 분류 체계가 달라 직접 대응은 아니다 `[INFERENCE]` |

정리하면, **서비스 복구까지는 약 60%(A+B)를 설계 문서 없이 할 수 있고, 근본 원인 해소까지 혼자 끝내는 것은 약 1/3**이다 `[INFERENCE]`. 표본 크기 23은 비율을 말하기에 작다. 위 숫자는 ±10%p 이상 흔들릴 수 있는 방향 신호로만 쓴다.

### Answer to "can it work without the codebase or design docs?"

- **필요한 맥락은 대부분 플랫폼이 이미 가진 것이다.** 운영 장애 진단에 쓰인 증거는 디스크·메모리 추세, 컨테이너 상태와 exit code, 프록시 access log, 배포 시각, env diff, ACME 로그였다. 모두 플랫폼이 만들거나 관찰하는 데이터다.
- **git 저장소는 "어디가 바뀌었나"까지 준다.** 마지막 정상 배포와 문제 배포 사이의 commit diff로 범위를 좁힐 수 있다. 하지만 "어떻게 고쳐야 맞는가"는 주지 않는다. 그래서 경계는 "앱 코드를 바꾸는 행동"이 아니라 **"앱의 동작이나 데이터를 바꾸는 행동"**에 그어야 한다 `[INFERENCE]`.
- **설계 의도가 필요한 지점은 좁고 명확하다.** 데이터 보존 정책(볼륨·DB 정리), 스키마 마이그레이션 이후의 롤백, 비밀값의 실제 값, 앱 로직의 옳고 그름이다. 이 네 곳에서 에이전트는 멈추고 넘겨야 한다.
- **실제로 C를 만드는 것은 설계 문서 부족이 아니라 권한과 위험이다.** 표본의 C 9건은 외부 권한 3건(ACME 검증 경로·CDN·도메인 등록), 데이터 1건, 플랫폼 다운·구버전 2건, 원인 불명 3건이다. 원인 불명 3건은 더 오래, 더 촘촘하게 관찰하면 B로 올라갈 수 있다 `[INFERENCE]`.
- **사용자의 코딩 에이전트와는 보완 관계다.** 코딩 에이전트는 코드와 의도를 갖고 있지만 런타임 증거가 없다. 플랫폼 에이전트는 런타임 증거를 갖고 있지만 의도가 없다. B 유형의 인수인계 묶음(재현 조건, 로그, 배포 diff, 롤백 여부)이 둘을 잇는 계약이 된다 `[INFERENCE]`.

### Claude Code alone test

| 일 | Claude Code 혼자 가능한가 | 차별점인가 |
|---|---|---|
| 새벽에 장애를 탐지 | 아니오. 사용자가 열 때만 돈다 | 예. 상시 실행이 전제다 |
| A 유형 조치(cleanup, 프록시 재시작) | 열려 있으면 SSH로 가능 | 약함. 규칙 기반 자동화로도 되고 Coolify가 일부를 이미 한다 [15] |
| 배포 이력·메트릭 추세와의 상관 분석 | 플랫폼이 이력을 저장해 두지 않으면 불가 | 예. 이력은 플랫폼만 쌓는다 |
| B 유형 롤백 판단 + 인수인계 묶음 | 사후에 사용자가 요청하면 일부 가능. 롤백 시점은 이미 지났다 | 예 |
| 플랫폼 불변식 검사(설정 유효성, 백업 무결성) | 매번 사용자가 시켜야 한다 | 예. layer 1–2 강제다 |
| 앱 버그 수정 | 예. 코드와 의도가 있다 | 아니오. 이 일은 넘긴다 |

### Cost / Depth / Differentiation

| Axis | 평가 |
|---|---|
| Cost | A 유형 규칙(디스크, 프록시 재시작, 인증서 probe)은 작다. B 유형은 배포 이력 저장, 상태 머신, 롤백 안전 조건(마이그레이션 여부 확인)이 필요해 중간이다. 보안 탐지는 5주 범위 밖으로 두는 편이 맞다 `[INFERENCE]` |
| Depth | 장애 분류, 탐지 신호 설계, 롤백의 한계(상태는 안 돌아간다), Docker 로그·디스크·OOM 동작, ACME 실패 모드를 설명할 수 있게 된다 |
| Differentiation | A는 낮다. 기존 플랫폼과 규칙 자동화가 이미 한다. **B(배포 상관 롤백 + 증거 묶음 인수인계)와 플랫폼 불변식 검사가 중간–높음**이다. "원인 범주를 빨리 좁힌다"는 대규모 연구가 지목한 빈자리와도 맞는다 [1] `[INFERENCE]` |

### Implications for the demo loop

- 후보 데모 "배포 → 야간 크래시 루프 → 롤백 → 보고 → 이슈 인수인계"는 표본에서 흔한 유형은 아니다(운영 장애 0/23, 배포 실패 2/90). 헬스체크가 있는 Coolify는 배포 중 크래시를 이미 막는다 [14]. 데모를 지키려면 "배포는 통과했지만 몇 시간 뒤 메모리 누수나 특정 요청으로 죽는" 지연형 장애로 잡아야 한다 `[INFERENCE]`.
- 표본에서 더 흔하고 데모하기 쉬운 대안은 둘이다. (1) **인증서 갱신이 조용히 실패하는 상황을 만료 전에 잡는다.** Let's Encrypt는 2025-06-04에 만료 알림 메일을 끝냈다 [9]. 2027-02-10부터 기본 수명이 64일로 줄어 갱신 빈도가 늘어난다 [10]. (2) **디스크가 차오르는 추세를 보고 빌드 캐시와 로그를 정리한다.**
- 롤백 전에 "이 배포가 마이그레이션을 실행했는가"를 확인하는 단계가 안전 장치의 핵심이다. 실행했다면 자동 롤백 대신 승인을 요청한다 [12][13][14] `[INFERENCE]`.
- 에이전트를 플랫폼 제어 평면과 같은 프로세스에 두면 플랫폼 다운(caprover#2135, dokploy#5960) 때 같이 죽는다. 최소한의 watchdog은 분리해야 한다 `[INFERENCE]`.

## Unverified

- A/B/C 판정은 1인 수작업이고 n=23이다. 다른 분류자가 하면 A와 B의 경계(예: 플랫폼 설정 변경을 A로 볼지)가 달라질 수 있다.
- S1 배포 실패 90건과 S2 50건의 유형·원인 분포는 LLM 자동 분류이며 일부 오분류를 확인했다. 전수 검증하지 않았다.
- S3 키워드 수에서 CapRover의 performance·security 값은 rate limit으로 얻지 못했다.
- 앱 로직 버그, 느린 쿼리, 외부 API 장애, DB 마이그레이션 실패의 소형 셀프호스팅 빈도는 표본으로 측정하지 못했다. PaaS 포럼 밖(프레임워크 포럼, Reddit r/selfhosted, Discord) 표본이 필요하다.
- Coolify와 Dokploy의 주 지원 채널은 Discord다. Discord 대화는 조사하지 않았다. 운영 장애 비율이 GitHub Q&A와 다를 수 있다.
- 방법론을 밝힌 VPS·셀프호스팅 장애 설문은 찾지 못했다. selfh.st 2025 설문(4,081명)은 장애를 묻지 않는다. 관련 항목은 업데이트 방식뿐이며 수동 1,855, 경우에 따라 1,658, 자동 600으로 응답자가 깨지는 변경을 우려해 자동 업데이트를 피한다고 요약한다 [16].
- Dokploy 신규 설치 탈취 사례 [dokploy#5156](https://github.com/Dokploy/dokploy/issues/5156)의 침입 경로(초기 관리자 등록 경쟁으로 추정)는 보고자들의 분석이며 Dokploy의 공식 확인은 보지 못했다.

## Sources

1. Ghosh, Shetty, Bansal, Nath. "How to Fight Production Incidents? An Empirical Study on a Large-scale Cloud Service." SoCC 2022. https://www.microsoft.com/en-us/research/wp-content/uploads/2022/09/3542929.3563482.pdf
2. Google SRE Book, Chapter 1 Introduction ("roughly 70% of outages are due to changes in a live system"). https://sre.google/sre-book/introduction/
3. Docker docs, Configure logging drivers (json-file 기본 회전 없음, `local` 권장). https://github.com/docker/docs/blob/main/content/manuals/engine/logging/configure.md
4. Docker docs, JSON File logging driver (`max-size` 기본 -1). https://github.com/docker/docs/blob/main/content/manuals/engine/logging/drivers/json-file.md
5. Docker docs, Prune unused Docker objects (볼륨은 기본 prune 대상 아님, `--volumes`). https://github.com/docker/docs/blob/main/content/manuals/engine/manage-resources/pruning.md
6. Docker docs, Resource constraints (OOM 우선순위). https://github.com/docker/docs/blob/main/content/manuals/engine/containers/resource_constraints.md
7. Docker docs, Start containers automatically (restart policy 10초 조건). https://github.com/docker/docs/blob/main/content/manuals/engine/containers/start-containers-automatically.md
8. Docker docs, Packet filtering and firewalls (Docker and ufw). https://github.com/docker/docs/blob/main/content/manuals/engine/network/packet-filtering-firewalls.md
9. Let's Encrypt, "Ending Support for Expiration Notification Emails" (2025-01-22, 종료일 2025-06-04). https://letsencrypt.org/2025/01/22/ending-expiration-emails/
10. Let's Encrypt, "64-Day Certificate Lifetimes Coming Feb 2027" (2026-10-07). https://letsencrypt.org/2026/10/07/64-day-certs
11. Let's Encrypt, Rate Limits (Authorization Failures per Identifier per Account). https://letsencrypt.org/docs/rate-limits/
12. Heroku Dev Center, Releases — Rollback ("doesn't roll back ... Any state stored in add-ons or externally"). https://devcenter.heroku.com/articles/releases
13. Heroku Dev Center, Release Phase (release 명령 실패 시 새 릴리스 미배포). https://devcenter.heroku.com/articles/release-phase
14. Coolify docs, Rolling updates (헬스체크 게이트, "Keep releases compatible"). https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/deployments/rolling-updates.mdx
15. Coolify source, `app/Jobs/DockerCleanupJob.php` (`docker_cleanup_threshold`). https://github.com/coollabsio/coolify/blob/main/app/Jobs/DockerCleanupJob.php
16. selfh.st, 2025 Self-Host User Survey Results (데이터 JSON). https://selfh.st/survey/2025-results , https://raw.githubusercontent.com/selfhst/cdn/main/assets/surveys/annual/2025-results.json
17. GitLab, "Postmortem of database outage of January 31" (2017). https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/
18. GitHub Discussions Q&A, GraphQL API로 2026-12-06 수집: https://github.com/coollabsio/coolify/discussions , https://github.com/Dokploy/dokploy/discussions , https://github.com/caprover/caprover/discussions , https://github.com/dokku/dokku/discussions
19. GitHub Issues, REST·search API로 2026-12-06 수집: https://github.com/coollabsio/coolify/issues , https://github.com/Dokploy/dokploy/issues , https://github.com/caprover/caprover/issues , https://github.com/dokku/dokku/issues
