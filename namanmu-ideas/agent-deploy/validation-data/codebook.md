---
scope: 나만무 아이디어 검증 — H-problem (11-validation-criteria.md)
role: 사고 글 표본의 분류 규칙. 표본을 분류하기 전에 썼다. 두 번째 분류자는 이 문서와 problem-sample.jsonl만 보고 분류한다
updated: 2026-12-06
---

# Codebook: incident posts, recurrence, workarounds

## Summary

이 문서는 세 가지를 정한다. (1) 어떤 글이 표본에 들어가는 "사고 글"인가. (2) 각 글의 `incident_type`, `recurrence`, `repeat_in_post`, `workaround` 값을 어떻게 정하는가. (3) 지표 W에 들어가는 우회책 사례와 지표 T에 들어가는 도구를 어떻게 고르는가. 사고 유형은 06-incident-taxonomy.md의 Taxonomy 표를 그대로 쓰되, 한 글이 정확히 한 유형을 갖도록 우선순위 규칙을 더했다.

분류자는 글의 URL을 열어 원문(제목, 본문, 그리고 같은 스레드에서 작성자 본인이 쓴 후속 댓글)을 읽는다. 스레드에서 원인이 확정됐으면(작성자나 유지보수자가 원인을 밝히고 작성자가 해결을 확인함) 확정 원인을 쓴다. 확정되지 않았으면 작성자가 보고한 증상만 쓴다. 분류자의 추측으로 원인을 채우지 않는다.

## 1. Inclusion: what counts as an incident post

다음을 모두 만족하면 사고 글이다.

1. 작성자가 1인칭으로 보고한다. 자신이 운영하는 서버나 자신이 배포한 서비스에서 일어난 일이다.
2. 계획하지 않은 실패나 성능 저하다.
3. 이미 동작하던 것이 깨졌다. 돌던 서비스, 돌던 예약 작업(백업, cron), 또는 전에 성공하던 앱의 재배포가 실패했다.

다음은 사고 글이 아니다.

| Exclude | Example |
|---|---|
| 처음 설치·처음 배포가 안 되는 문제 | "Coolify를 새 VPS에 설치하는데 실패한다", "첫 Next.js 배포가 build에서 실패한다" |
| How-to, 설정 질문, 추천 요청 | "Traefik에 wildcard 인증서 어떻게 붙이나요" |

표본을 고르는 도중에 경계 사례 세 가지가 나와 규칙을 더했다(2026-12-06, 분류 전).

| Case | Rule |
|---|---|
| 기능 요청 글이 작성자 자신의 구체적인 사고를 서술한다("디스크가 차서 스택 전체가 내려갔다") | 사고 글이다. 구체적 발생(무엇이, 언제 깨졌나)이 없는 일반 요청은 사고 글이 아니다 |
| 상태 모니터 봇이 작성자 계정으로 자동으로 연 issue(예: Upptime의 "🛑 X is down") | 사고 글이 아니다. 사람이 쓴 보고가 아니다. 다만 작성자가 모니터링을 운영한다는 근거로 `notes`에 적을 수 있다 |
| 스레드에서 사고가 아니었다고 확인된 글(예: 침해를 의심했지만 정상 스캔으로 밝혀짐) | 사고 글이 아니다 |
| 기능 요청, 의견, 일반 토론 | "자동 롤백이 있으면 좋겠다" |
| 서비스 영향이 없는 관리 화면 UI 버그 | "버튼을 눌러도 모달이 안 닫힌다" |
| 다른 사람의 사고를 전하는 글, 가정 상황 | "누가 이런 일을 겪으면 어떻게 하나요" |

## 2. `incident_type`

### 2.1 Codes

06의 행을 코드로 옮겼다. 06의 세 디스크 행(로그, 이미지·빌드 캐시, 볼륨·DB 데이터)은 `disk_full` 하나로 합친다. 하위 유형은 `notes`에 적는다. 06의 "Platform self-defect"는 증상 기준 규칙(2.2)을 적용하고 남는 경우에만 쓴다.

| Code | 06 row | 정의 | Example |
|---|---|---|---|
| `security` | Security incident | 침해, 무단 접근, 악성 코드·채굴기, 의도치 않은 공개 노출로 피해가 난 경우 | dokploy#5156 노출된 3000번 포트로 관리자 계정 탈취, 채굴기 설치 |
| `disk_full` | Disk full: 로그 / 이미지·빌드 캐시 / 볼륨·DB 데이터 | 디스크나 inode가 가득 찼거나 `No space left on device`가 나온 경우. 그 결과로 빌드·DB·앱이 실패해도 이 코드다 | dokku#6882 배포할수록 디스크가 차서 env 파일 쓰기 실패. coolify#10766 buildx 상태 볼륨 55GB |
| `oom_build` | OOM: 빌드 | 빌드·배포 단계에서 메모리가 부족해 빌드가 죽거나 서버 전체가 멈춘 경우 | coolify#6656 Next.js 재빌드가 3.6GB를 써 서버 응답 불가 |
| `oom_runtime` | OOM: 앱 메모리 누수·폭주 | 실행 중인 컨테이너·서비스가 메모리를 소진해 OOM kill, 스왑 폭주, 호스트 무응답이 난 경우 | dokploy#3492 컨테이너가 메모리를 다 먹어 SSH도 겨우 된다 |
| `cert_acme` | Cert expiry / ACME failure | TLS 인증서가 만료·무효·기본(self-signed) 인증서로 바뀌었거나 ACME 발급·갱신이 실패한 경우 | dokploy#3023 80번 포트가 닫혀 갱신이 조용히 실패하고 만료 |
| `port_conflict` | Port conflict | `port is already allocated`, `address already in use`로 기동 실패 | coolify#12124 업그레이드 뒤 이전 컨테이너가 포트를 쥔다 |
| `db_migration` | DB migration failure | 앱이나 플랫폼의 스키마 마이그레이션 실패로 서비스가 깨진 경우 | — |
| `db_connection` | DB connection / exhaustion | DB 연결 거부, 연결 수 소진(`too many clients`), DB에 닿지 못해 앱이 실패한 경우 | coolify#9939 `max_connections` 소진으로 서버 전체 잠김 |
| `host_runtime_drift` | Host / runtime drift | 확정 원인이 호스트 OS 패키지, Docker Engine, 커널의 변경(업그레이드 포함)인 경우 | caprover#2357 `apt upgrade`로 Docker가 올라가 플랫폼 재시작 루프 |
| `external_dependency` | Dependency / external outage | 확정 원인이 서버 밖에 있는 경우. DNS 제공자, 도메인 만료, CDN, 외부 registry, 클라우드 제공자 장애 | caprover#1465 루트 도메인 만료 |
| `config_env` | Bad env / secret | 확정 원인이 환경 변수, 비밀값, 앱·플랫폼 설정 값의 변경이나 오류인 경우(프록시 설정 제외) | coolify#12408 업그레이드 후 변수의 백슬래시가 두 배 |
| `proxy_routing` | Proxy 502 / routing | 컨테이너는 떠 있는데 프록시가 502/503/504/404를 내거나 라우팅·도메인 연결이 깨진 경우. 프록시 설정 오류 포함 | dokploy#3547 env 변경 후 500, Traefik 재시작으로 회복 |
| `crash_loop` | Crash loop after deploy | 컨테이너·서비스가 계속 종료·재시작하거나 떠 있지 못하는 경우(배포, 업데이트, 재부팅 후 포함) | dokploy#6051 MongoDB 시작 스크립트가 exit 0으로 끝나 재시작 루프 |
| `performance` | Slow queries / perf regression | 실패는 아니지만 느려지거나 멈추거나 CPU가 치솟는 경우(OOM이 아닌 경우) | dokku#6549 정적 파일도 1초 이상 |
| `platform_self_defect` | Platform self-defect | PaaS 자신의 기능(관리 화면·API, 예약 작업, 백업, 모니터링 에이전트)이 실패하거나 쓸 수 없게 된 경우 | dokploy#6238 tar 실패에도 빈 백업을 성공으로 기록 |
| `app_logic_bug` | App logic bug | 확정 원인이 사용자의 앱 코드 버그인 경우 | — |
| `other` | — | 위에 없는 사고 | 하드웨어 고장, 전원 |

### 2.2 Decision rule: one code per post

위 표의 순서대로 내려가며 처음 맞는 코드를 고른다. 순서는 표의 행 순서와 같다.

1. `security`
2. `disk_full` → `oom_build` → `oom_runtime`. 자원 고갈이 원인이나 오류 메시지로 나타나면 다른 증상보다 앞선다.
3. `cert_acme` → `port_conflict` → `db_migration` → `db_connection`. 오류 메시지가 직접 가리키는 유형이다.
4. `host_runtime_drift` → `external_dependency` → `config_env`. **확정 원인**일 때만 쓴다. 의심만 있으면 건너뛴다.
5. `proxy_routing` → `crash_loop` → `performance`. 증상 기준 유형이다.
6. `platform_self_defect` → `app_logic_bug` → `other`.

| 상황 | 결과 | 이유 |
|---|---|---|
| 빌드가 `No space left on device`로 실패 | `disk_full` | 자원 고갈이 증상보다 앞선다 |
| Coolify 업그레이드 뒤 모든 앱이 Traefik 404 | `proxy_routing` | 원인이 플랫폼 업그레이드여도 플랫폼 결함은 증상으로 분류한다 |
| Docker 29로 올린 뒤 플랫폼이 재시작 루프, 원인이 API 버전으로 확정 | `host_runtime_drift` | 확정 원인이 호스트 변경이다 |
| 컨테이너가 재시작 루프. 작성자는 env 때문일 것 같다고만 말함 | `crash_loop` | 원인이 확정되지 않았다 |
| 인증서가 self-signed로 바뀌고 사이트가 열리지 않음 | `cert_acme` | 인증서 유형이 프록시보다 앞선다 |
| 서버가 몇 시간마다 멈추고 재부팅하면 회복, 메모리 정보 없음 | `performance` | OOM 근거가 없으면 증상 기준 |
| 서버가 몇 시간마다 멈추고 dmesg에 OOM killer | `oom_runtime` | 자원 고갈 근거가 있다 |
| 백업 작업이 실패하거나 빈 파일을 만든다 | `platform_self_defect` | PaaS의 예약 작업 실패 |
| 관리 화면이 안 열리지만 앱은 정상 | `platform_self_defect` | 서비스 영향은 없어도 플랫폼 자신의 기능 장애는 포함한다 |

## 3. `recurrence`

### 3.1 Same type

두 사고는 `incident_type` 코드가 같으면 같은 유형이다. 하위 유형(예: 디스크의 로그와 빌드 캐시)은 따지지 않는다.

### 3.2 Values

| Value | Rule |
|---|---|
| `yes` | 작성자 이력을 확인했고, 표본 글 외에 **같은 플랫폼에서 같은 작성자가 쓴 별도의 사고 글**이 있으며, 그 글의 유형이 표본 글과 같고, 다른 발생(다른 날짜 또는 다른 서버·앱)을 보고한다 |
| `no` | 작성자 이력을 확인했고 위 조건을 만족하는 글이 없다 |
| `unknown` | 작성자 이력을 확인하지 못했다(`author_history_checked` = false). 예: 삭제된 계정, 검색이 막힌 플랫폼 |

- 같은 발생을 다른 저장소나 subreddit에 다시 올린 글(cross-post), 같은 발생의 후속 글은 별도 발생이 아니다.
- 별도 글에는 1절의 사고 글 기준을 그대로 적용한다. 기능 요청은 사고 글이 아니다.
- 이력 범위(같은 플랫폼): GitHub는 작성자가 연 모든 저장소의 issue와 discussion. Reddit은 작성자가 올린 모든 subreddit의 게시물(submission). Hacker News는 작성자의 story와 comment. **다른 사람 글에 단 댓글**(GitHub, Reddit)은 범위 밖이다.
- `problem-sample.jsonl`의 `author_other_incident_urls`에는 작성자가 쓴 다른 사고 글을 **유형과 무관하게** 적었다. 분류자는 각 URL을 열어 유형을 정하고, 표본 글과 같은 유형이 하나라도 있으면 `yes`다.
- `other`는 나머지 범주라서 `other`끼리는 같은 유형으로 보지 않는다(예: 원인 불명의 하드웨어 고장 두 건도 `no`). 이 규칙은 R을 낮추는 쪽이다.

### 3.3 `repeat_in_post` (sensitivity only)

표본 글 자체가 같은 유형의 **이전 발생**을 명시하면 `yes`, 아니면 `no`다. 이전 발생은 한 번 복구(재시작, 정리, 재배포 포함)된 뒤 다시 일어난 것이어야 한다.

| 문장 | `repeat_in_post` |
|---|---|
| "This is the second time this month my disk filled up" | `yes` |
| "Every 2–3 days the containers stop and I have to reboot" | `yes`. 재부팅으로 복구된 뒤 반복된다 |
| "It happened again after I redeployed" | `yes` |
| "It has been down since yesterday" | `no`. 한 번의 지속 장애다 |
| "Same issue as #1234" (다른 사람 글을 가리킴) | `no` |

11의 R은 "같은 유형의 사고를 2회 이상 **보고**한 작성자 비율"이다. 이 codebook은 보고를 별도의 글로 본다. 따라서 판정에 쓰는 R은 `recurrence`만 쓴다. `repeat_in_post`는 R의 민감도 분석용이다.

## 4. `workaround` (per sampled post)

작성자가 같은 유형의 재발을 **막거나 미리 잡으려고 직접 만들거나 직접 설정한 장치**를 표본 글(또는 같은 스레드의 본인 후속 댓글)에서 말하면 `true`다. 장치는 사고 뒤에도 남아 반복 동작하거나 반복해서 적용되는 것이어야 한다.

| `true` | `false` |
|---|---|
| prune·정리 스크립트를 cron이나 systemd timer로 돌린다 | 한 번 `docker system prune`을 실행했다 |
| daemon.json에 로그 회전 기본값을 넣었다 | 로그 파일 하나를 지웠다 |
| 모든 서비스에 메모리 상한을 걸었다, 재발 방지로 swap을 추가했다 | 컨테이너를 재시작했다, 서버를 재부팅했다 |
| 인증서 만료·디스크 사용률 알림을 모니터링 도구에 걸었다 | 다른 사람이 제안한 방법을 작성자가 적용했다는 말이 없다 |
| 장애 시 점검 체크리스트를 만들었다 | 기능 요청으로 해결책을 요구한다 |

## 5. Metric W: workaround cases

W는 11의 정의대로 ratchet이 겨냥하는 사고 유형을 막으려고 사람들이 직접 만든 우회책의 **독립 사례 수**다. `workarounds.jsonl`의 한 줄이 한 사례다.

- 대상 유형: `disk_full`, `oom_build`, `oom_runtime`(메모리 상한 포함), `cert_acme`, `proxy_routing`, `crash_loop`과 배포 후 장애(자동 롤백, 배포 후 헬스 확인), `port_conflict`.
- 형태: 스크립트, cron·timer, 모니터링·알림 설정, 체크리스트·runbook, 그런 장치를 설명한 블로그 글이나 Reddit·HN 글, gist, 저장소.
- 공개되어 있고 작성자를 식별할 수 있어야 한다.
- **독립**: 작성자 한 명당 한 사례만 센다. 같은 사람의 블로그와 gist는 1건이다.
- 제외: 제품 공식 문서, 기업의 제품 홍보 글, T에 들어가는 도구 자체(도구의 README). 도구를 "설정해서" 쓴 개인의 글은 포함한다.
- 각 사례에 `motivated_by_incident`를 단다. 작성자가 자신이 겪은 사고를 계기로 들면 `true`다. W는 전체 수로 판정하고, `true`인 수는 함께 보고한다.

## 6. Metric T: tools

T는 같은 문제를 일부라도 푸는 기존 도구 중 GitHub stars ≥ 1,000이고 최근 12개월(2025-12-06 이후) 안에 release나 기본 브랜치 commit이 있는 도구 수다. `tools.jsonl`의 한 줄이 한 도구다.

- "같은 문제를 일부라도 푼다": 위 W 대상 유형 중 하나 이상을 탐지하거나 자동으로 완화하거나 배포 전에 막는다.
- stars와 날짜는 `gh api repos/<owner>/<repo>`의 `stargazers_count`, `pushed_at`과 `releases/latest`, 기본 브랜치의 최근 commit 날짜로 확인한다.
- GitHub 밖에서 개발되는 도구는 stars 조건을 확인할 수 없으므로 T에서 빼고 따로 적는다.
