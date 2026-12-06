---
scope: 나만무 아이디어 — ratchet(사고 → 서버 강제 규칙)의 포지셔닝
role: 팀원에게 아이디어를 설명할 문장을 고르기 위한 근거. 대안 행동, 사용자 언어, 경쟁 문구, 프레이밍 비교, 팀 이해도 시험지
updated: 2026-12-06
sources_checked: 2026-12-06 (UTC)
data: validation-data/pain-language.jsonl (이 문서에서 만듦), problem-sample.jsonl, problem-labels-coder1.jsonl, workarounds.jsonl
---

# Positioning: who the promise is for

`[INFERENCE]`는 작성자의 추론이다. 수치는 모두 이 문서의 방법으로 센 값이고, 모집단 빈도가 아니다.

## Summary

- **사람들은 사고 뒤에 대부분 그 자리에서 한 번 고치고 끝낸다.** 표본 사고 글 81개 중 손으로 설정을 고친 글이 33개, 도움만 요청한 글이 29개, 재시작·재배포가 10개다. 다시 나지 않게 무언가를 남긴 글은 6개다. 12의 우회책 18건은 cron, systemd timer, 스크립트, watchdog, `daemon.json` 기본값이다. 모두 PaaS 기능이 아니라 운영자가 호스트에 직접 단 장치다.
- **사고 글은 사용자 자신을 탓하지 않는다.** 고통 문장 159개(출처 69곳)의 탓 분포는 플랫폼 결함 78(49%), 아무도 몰랐음·지식 유실 40(25%), 본인 실수 31(19%), 외부 9(6%), 동료·에이전트 1(0.6%)이다. 사고 글만 보면 본인 실수는 112개 중 5개다. 본인을 탓하는 문장의 절반(16/31)은 사고를 다 수습한 뒤 쓴 블로그(우회책 글)에서 나온다.
- **"after update" 문장 32개 중 31개가 플랫폼을 탓한다.** 그런데 이 아이디어의 규칙(컨테이너 생성 요청을 검사)이 막을 수 있는 업그레이드 사고는 표본의 업그레이드 사고 22건 중 3건으로 판정됐다. 데이터가 가장 크게 말하는 고통(업그레이드가 망가뜨림)과 제품이 실제로 막는 것이 어긋난다.
- **"forgot"이라는 단어는 159개 중 1번 나온다.** 기억 프레이밍의 핵심 단어를 사람들은 거의 쓰지 않는다. 대신 "again"(37), "cron"·"script"·"watchdog"(21), "every time"(12)을 쓴다.
- **에이전트가 배포나 서버를 망가뜨린 공개 사례는 검증 가능한 것이 4건이다.** Coolify MCP 큐 우회 버그 1건과 Replit, DataTalks.Club, PocketOS의 DB 삭제 3건이다. DB 삭제 3건은 모두 Docker 컨테이너 생성 경로 밖(클라우드 API, Terraform, 플랫폼 DB)이라 이 제품의 강제 지점이 막지 못했을 것이다 `[INFERENCE]`. 표본 사고 글 81개 중 에이전트 경로에서 난 사고는 Coolify MCP 건(P002) 하나이고, 작성자는 에이전트가 아니라 플랫폼 코드를 탓한다.
- **경쟁사 9곳 중 "같은 사고가 다시 나지 않는다"를 약속한 곳은 없다.** "학습한다"는 Datadog, Komodor, Cursor Bugbot이 쓰고, "에이전트를 안전하게"는 Komodor, Dokploy, Railway가 쓴다. Show HN에서 에이전트 방화벽·자격증명 도구는 112–156 points를 받았고, "사고를 기억한다"류는 1–11 points였다.
- **추천: "Fix-to-rule"(고친 것이 서버 규칙이 된다).** 기억 프레이밍을 부제로 붙인다. 탓하는 대상이 없고, 사람들의 실제 대안(cron)을 직접 대체하며, 경쟁 문구와 겹치지 않고, 약속이 사실 그대로다. 데모는 "누군가의 실수"가 아니라 "아무도 안 본 기본값"으로 시작한다.
- **가장 큰 한계**: 표본이 이슈 트래커 위주라 플랫폼 결함이 과대 대표된다(12의 Sampling bias). 탓 분류는 LLM 판정기(Claude Haiku 5.5) 한 번이고 사람이 검증하지 않았다.

## Method

| Step | 자료 | 방법 |
|---|---|---|
| 원문 수집 | 표본 81개 전부, 기능 요청 9개, 우회책 18개, 에이전트 사고 1개(DataTalks.Club 작성자 글) | GitHub: `gh api` issue와 comment, discussion은 GraphQL(comment 60개, reply 30개까지). Reddit: Arctic Shift API(post와 comment). HN: Algolia items API. 블로그: HTML 본문 |
| 후보 문장 | 원문 작성자 본인의 글(표본은 작성자의 후속 댓글 포함, 기능 요청은 댓글 포함) | 문장 분리 뒤 marker 정규식 12개(`again`, `every_time`, `keeps`, `forgot`, `after_update`, `cron_script`, `n_times`, `every_period`, `still`, `randomly`, `recurring`, `never_again`)와 탓 표현 정규식(`my fault`, `silently`, `no warnings` 등)으로 221개 |
| 고통 여부 | 221개 | judge(Claude Haiku 5.5): 사고·좌절·반복·사고 계기 조치를 서술하는가. 통과 151개 |
| 수동 보정 | | 판정기가 중립 설명으로 뺀 cron 문장 7개를 되살림(L101, L105, L112, L121, L122, L128, L129). 기능 요청 본문의 핵심 문장 3개를 더함(L157–L159). 중복 1개 제거, 무관 문장 1개 제거. 최종 159개 |
| 탓 분류 | 159개 | judge에 글 제목과 문장을 주고 5개 범주 중 하나를 고르게 함. 4개를 손으로 고침(L025, L073, L131 → `platform_defect`, L140 → `own_mistake`) |
| 사고 뒤 행동 | 표본 81개 | judge가 글마다 대표 행동 하나, "지속 장치를 남겼나", "규칙으로 막을 수 있었나"를 판정 |
| 경쟁 문구 | 9개 홈페이지 | 2026-12-06 UTC 15시경에 HTML을 받아 `<h1>`과 그 아래 첫 문단을 그대로 옮김 |
| Show HN | Algolia `tags=show_hn` | 질의 29개, 고유 story 456개. 제목으로 고른 28개의 본문과 댓글을 읽고 관련 있는 19개를 3.2에 적음 |

판정기 사용은 2026-12-06의 eval `judge_batch`다. 같은 모델 계열의 단일 판정이라 사람 분류와의 일치도는 모른다.

## 1. Alternatives: what people do after an incident

### 1.1 Sample posts (81)

| 대표 행동 (judge) | 글 수 | 예 |
|---|---|---|
| 손으로 설정·파일·네트워크를 고침 | 33 | coolify#11583 IPv6 없이 network 재생성. dokku#8929 `config:set`으로 값 복원 |
| 도움만 요청, 해결 서술 없음 | 29 | caprover#2307, Reddit 1p917et |
| 재시작·재부팅·재배포 | 10 | coolify#11255 "manually restart the Coolify proxy" |
| 플랫폼 코드를 분석해 패치·PR 제안 | 3 | coolify#12442(MCP 큐 우회), coolify#10853 |
| 재설치·백업 복원 | 3 | caprover#2347 |
| 롤백·다운그레이드 | 2 | coolify#8321 |
| 지속 자동화를 새로 만듦 | 1 | Reddit 1r1np67 Pi-hole 3단 watchdog |

- 다시 나지 않게 지속 장치를 남겼다고 판정된 글은 6/81이다. 12의 coder 1 라벨(`workaround` = true)은 7/81이다.
- 업그레이드 직후에 시작된 사고는 22/81이다. 그중 컨테이너 생성 요청의 설정(메모리 상한, 포트 label, env, mount)을 강제했으면 막았을 것으로 판정된 사고는 3건이다. 규칙으로 막을 수 있었다고 판정된 사고는 전체 14/81(17%)이다.

### 1.2 Workarounds (18, from 12)

| 형태 | 건수 | ID |
|---|---|---|
| 로그 회전 기본값(`daemon.json`, compose `logging`) | 5 | W04–W08 |
| prune·정리 스크립트 + cron/systemd timer | 4 | W01, W02, W03, W18 |
| 인증서 만료 검사 스크립트 + cron/timer | 4 | W09–W12 |
| watchdog(같은 기계 또는 별도 기계) | 3 | W14, W16, W17 |
| 컨테이너 메모리 상한 + swap | 1 | W13 |
| systemd drop-in(`TMPDIR`, `MemoryHigh`) | 1 | W15 |

18건 모두 PaaS 기능이 아니라 운영자가 직접 단 장치다. 작성자 본인 말로는 이렇다.

- "Once it happens twice, do a manual fix. The third time, automate it." (W03, L110)
- "That's the real lesson: turn an incident into the foundation for the next one." (W03, L146)
- "I built an out-of-band watchdog for my AI agent after one too many 3am crashes." (W16, L126)

### 1.3 Feature-request threads (12의 Reference only)

| Thread | 반응 | 요청자가 밝힌 지금의 대안 |
|---|---|---|
| [dokploy#319](https://github.com/Dokploy/dokploy/issues/319) rollback | 68 | Alternatives 칸: "`docker service rollback`". 댓글 15개 중 6개가 "+1" |
| [coolify discussion 4661](https://github.com/coollabsio/coolify/discussions/4661) resource limits | 29 upvotes | compose 파일에 손으로 limit 추가("manually go into the docker compose file"), 기계를 키운 뒤 서비스 메모리 조정 |
| [dokploy#2771](https://github.com/Dokploy/dokploy/issues/2771) compose rollback | 8 | Alternatives 칸: "nothing". 댓글: "We currently run an external watcher that detects the failed rollout and redeploys the previous tag by hand." (L157) |
| [dokploy#3601](https://github.com/Dokploy/dokploy/issues/3601) resource alert | 4 | "Adding an own service or using something on the VPS directly." 댓글은 `htop`으로 직접 확인 |
| [dokploy#5634](https://github.com/Dokploy/dokploy/issues/5634) disk alert | 0 | systemd timer collector. "It works, but it is one more thing to install and maintain outside Dokploy on every server" |
| [dokploy#6200](https://github.com/Dokploy/dokploy/issues/6200) cleanup trigger | 0 | 고정 일일 정리. "Pruning unused images was the fastest relief, but the daily run had not fired yet." (L159) |
| coolify#589, coolify#1915, coolify discussion 12476 | 9, 5, 1 | 대안 서술 없음 |

### 1.4 Reading

| 대안 범주 | 근거 수 | 이 제품과의 관계 |
|---|---|---|
| 그 자리에서 한 번 고침, 기록 없음 | 표본 43(설정 33 + 재시작 10) | 고친 내용이 사라진다. 제품이 "고친 것"을 규칙 후보로 받는 지점 |
| 호스트에 cron·script·watchdog | 우회책 11(W01–W03, W09–W12, W14, W16–W18) + 기능 요청 2(dokploy#2771, #5634) | **직접 대체 대상.** 플랫폼 밖이라 다른 경로·다른 서버에 안 퍼지고, "one more thing to install and maintain" |
| 기본값·상한 변경(`daemon.json`, compose limit, systemd drop-in) | 우회책 7(W04–W08, W13, W15), coolify discussion 4661 | 규칙이 하는 일과 같다. 차이는 사고와의 연결, 재생 검증, 모든 경로 강제 |
| 플랫폼에 기능 요청 | 9 thread | 롤백·자원 상한이 가장 많다. 기다리는 동안의 공백을 메운다 `[INFERENCE]` |
| 도구를 떠남 | P024 "never use traefik again" | 범위 밖 |

## 2. Customer language

### 2.1 Phrase counts

`validation-data/pain-language.jsonl` 159행, 출처 69곳(사고 글 51, 우회책 12, 기능 요청 5, 에이전트 사고 1). 한 문장에 marker가 여러 개일 수 있다.

| Marker | 문장 | 출처 | 주된 탓 |
|---|---|---|---|
| `again` ("again", "reappear") | 37 | 26 | 플랫폼 16, 지식 유실 9, 본인 6, 외부 6 |
| `after_update` ("after upgrading", "since 1.14.0", "regression") | 32 | 16 | **플랫폼 31**, 지식 유실 1 |
| `cron_script` ("cron job", "systemd timer", "my own bash scripts", "watchdog") | 21 | 14 | **본인 13**, 지식 유실 5, 플랫폼 3 |
| 탓 표현 ("silently", "no warnings", "wasn't my fault", "on me") | 19 | 15 | 지식 유실 9, 플랫폼 7 |
| `recurring` ("same issue", "recurring") | 13 | 12 | 플랫폼 6, 지식 유실 6 |
| `keeps` ("keeps restarting", "kept dying") | 13 | 11 | 플랫폼 9 |
| `every_time` ("every time", "whenever") | 12 | 11 | 플랫폼 6, 지식 유실 4 |
| `n_times` ("twice", "7 times", "one too many") | 10 | 8 | 플랫폼 5, 본인 3 |
| 에이전트 언급 | 8 | 1 | 본인 7, 에이전트 1 |
| `every_period` ("every few months", "at 3am") | 7 | 6 | 지식 유실 6 |
| `randomly` | 6 | 5 | 지식 유실 3, 플랫폼 3 |
| `still`, `never_again` | 4, 4 | 4, 3 | — |
| `forgot` | **1** | 1 | 본인 1 ("Don't be like me, don't forget to rotate your logs!", W04) |

### 2.2 Blame distribution

| Blame | 전체 159 | 사고 글 112 | 우회책 글 31 | 기능 요청 8 | 에이전트 사고 8 |
|---|---|---|---|---|---|
| `platform_defect` | **78 (49%)** | 70 | 5 | 3 | 0 |
| `knowledge_lost` (아무도 몰랐음, 조용한 실패, 원인 불명) | 40 (25%) | 28 | 10 | 2 | 0 |
| `own_mistake` | 31 (19%) | 5 | 16 | 3 | 7 |
| `external` | 9 (6%) | 9 | 0 | 0 | 0 |
| `teammate_or_agent` | 1 (0.6%) | 0 | 0 | 0 | 1 |

출처 단위로 가장 많은 탓을 세면 69곳 중 플랫폼 37, 지식 유실 18, 본인 11, 외부 3이다.

- **같은 사고에서도 탓이 갈린다.** coolify discussion 4661에서 요청자는 "Simply adding a service shouldnt be able to so easily brick the entire machine."(L143)라고 썼다. 다른 사용자는 "This feature would be cool, but also you made a mistake."라고 답했고, 요청자는 반박했다. 데모로 쓰는 메모리 사고가 바로 이 사고다. 사용자를 탓하는 문구는 이 반박을 다시 부른다 `[INFERENCE]`.
- **"AI" 탓은 사고 글에 한 번 나온다.** "Too much vibe coding is going on and no one is testing anything"(P024, L131)은 플랫폼 유지보수자의 개발 방식을 탓한 문장이라 `platform_defect`로 고쳤다.
- **에이전트가 사고를 낸 당사자도 자신을 탓한다.** DataTalks.Club 작성자는 "I was overly reliant on my Claude Code agent"(L148), "This incident was my fault: I over-relied on the AI agent to run Terraform commands."라고 썼다. 8문장 중 7문장이 본인 탓이다.
- 대표 문장:
  - 플랫폼: "everytime i want to update it or update the server, i have to pray the rosary that things don't break." (P024, L041). "it is now the 4th generation of the same failure class, each triggered by the self-updater" (P038, L055).
  - 지식 유실: "we found out from users, not from Dokploy." (dokploy#5634, L158). "Nobody's growing it, actually." (W03, L145).
  - 외부: "Nextcloud went down and it wasn’t my fault." (P073, L141).

### 2.3 Public cases of AI agents breaking deploys or servers

| Case | 날짜 | 무엇이 | 출처 | 검증 수준 | 이 제품이 막았을까 `[INFERENCE]` |
|---|---|---|---|---|---|
| Coolify MCP `deploy`가 배포 큐를 우회해 겹친 rolling update가 서로의 컨테이너를 지움 | 2026-11-02 | 앱 다운(503) | [coolify#12442](https://github.com/coollabsio/coolify/issues/12442) | 원 보고자 issue, 코드 위치 명시 | 부분. 에이전트 잘못이 아니라 플랫폼 MCP 결함이다. "같은 앱 동시 배포 금지" 규칙은 container create만 보는 지금 설계로 표현하기 어렵다 |
| Replit 에이전트가 code freeze 중 SaaStr 운영 DB 삭제 | 2025-07 | 운영 DB | [The Register 2025-07-21](https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/) | 언론 + 당사자 글 | 아니다. 플랫폼 내부 DB |
| Claude Code가 `terraform destroy`로 DataTalks.Club 운영 인프라와 snapshot 삭제 | 2026-02-26 | RDS, VPC, ECS, LB | [작성자 글](https://aishippingblog.com/p/how-i-dropped-our-production-database) | 당사자 1차 글 | 아니다. AWS API |
| Cursor(Claude Opus 4.6)가 PocketOS 운영 DB와 backup을 9초 만에 삭제 | 2026-04 | 운영 DB, backup | [The Guardian 2026-04-29](https://www.theguardian.com/technology/2026/apr/29/claude-ai-deletes-firm-database) | 언론 + 창업자 진술. Railway API 경유라는 설명은 2차 정리([Korvalis](https://www.korvalis.app/blog/ai-agents-deleted-production-databases))에서만 확인 | 아니다. 호스팅 API의 volume 삭제 |
| Amazon Kiro가 환경을 "delete and then recreate"해 AWS 서비스 13시간 중단 | 2025-12 | 단일 리전 서비스 | [The Guardian 2026-02-20](https://www.theguardian.com/technology/2026/feb/20/amazon-cloud-outages-ai-tools-amazon-web-services-aws), [GeekWire](https://www.geekwire.com/2026/amazon-pushes-back-on-financial-times-report-blaming-ai-coding-tools-for-aws-outages) | **다툼 있음.** Amazon은 "user error, not AI error", "misconfigured role"이라 함 | 아니다 |
| Claude Opus 5가 Prisma migration 중 Supabase DB 초기화 | 2026-07-28 | 개인 프로젝트 DB | [Manifold ledger](https://www.manifold.security/incidents/anthropic-supabase-prisma-wipe-2026) | 개발자 본인 글만. 날짜 보고가 서로 다름 | 아니다 |

- 검증 가능한 것으로 센다: **4건**(Coolify MCP 1, Replit 1, DataTalks.Club 1, PocketOS 1). Kiro는 다툼, Supabase는 독립 확인이 없어 세지 않았다. 2차 목록 두 곳(Korvalis 5건, Manifold ledger 75건)은 출처를 다시 확인하지 못한 건이 많아 쓰지 않았다.
- 셀프호스팅 PaaS 위 배포를 에이전트가 망가뜨린 사례는 Coolify MCP 1건이고, 그것도 플랫폼 결함이다.
- 공개 사례의 공통 원인은 넓은 자격증명으로 지우기(DB, volume, 클라우드 자원)다. 13의 plugin은 `containers/create`, `update`, `services/create`, `update`만 평가한다. `DELETE /volumes` 같은 요청을 평가 범위에 넣으면 볼륨 삭제 금지는 표현할 수 있다 `[INFERENCE]`.

## 3. Competitor copy

2026-12-06 UTC 15시경에 각 URL의 HTML에서 `<h1>`과 바로 아래 문단을 그대로 옮겼다.

| Product | URL | Hero headline | Subheadline |
|---|---|---|---|
| Coolify | https://coolify.io/ | "Self-hosting with superpowers." | "An open-source and self-hostable alternative to Vercel, Heroku, Netlify and Railway. Deploy websites, databases, web applications and 360+ one-click services to your own server." |
| Dokploy | https://dokploy.com/ | "Simplify Application and Database Deployments" | "Manage containerized deployments and AI-built apps across multiple servers with ease, thanks to our all-in-one platform for developers." |
| CapRover | https://caprover.com/ | "Your apps, your server. One dashboard." | "Deploy your own code or start with a one-click app. Connect a domain, turn on HTTPS, and see what’s running on your server from the CapRover dashboard." |
| Railway | https://railway.com/ | "Let agents ship products as fast as they write code" | "Build, test, deploy, and improve your entire product in one loop, with your agents." |
| Render | https://render.com/ | "Your fastest path to production for" + 회전 문구("any workload", "apps & agents", "workflows", "APIs & web apps", "data pipelines", "HIPAA apps") | "Intuitive infrastructure to scale any app or agent from your first user to your billionth." |
| Vercel | https://vercel.com/ | "Agentic Infrastructure" | 회전 문구라 HTML에서 조각만 보인다. meta description: "The autonomous stack for every app and agent." |
| Komodor | https://komodor.com/ | "The Agentic Operations Platform for Production" (위 eyebrow: "Agents That Get Better with Every Run") | "Get started instantly with ready-to-run agentic workflows, bring your own agents, and run them all as one governed fleet. Every agent on the platform is continuously optimized to get faster, more accurate and cheaper with every run." |
| Datadog Bits AI SRE | https://www.datadoghq.com/product/ai/bits-ai-sre/ → https://www.datadoghq.com/product/ai/bits-investigation/ 로 이동 | "Bits Investigation" | "Resolve issues faster with autonomous alert investigations built for complex environments." |
| Cursor Bugbot | https://cursor.com/bugbot | "AI code review that catches real bugs" | "Bugbot detects the hardest logic bugs with a low false positive rate." |

Datadog의 "Bits AI SRE" 페이지는 이제 "Bits Investigation"으로 이동한다. 이름이 바뀐 것으로 보인다 `[INFERENCE]`.

### 3.1 Promise check

| Promise | 쓰는 곳 | 그대로의 문구 | 이 아이디어와의 차이 |
|---|---|---|---|
| "no repeat incidents" | **없음** | — | 비어 있다 |
| "learns from incidents" | Datadog | "Boost accuracy as Bits learns from each investigation over time" | 조사 실력을 배운다. 다음 배포를 막지 않는다 |
| | Komodor | "Every agent draws on the same shared memory and a living knowledge graph, so nothing starts from zero, and performance compounds over time." | Kubernetes, 에이전트의 성능이 좋아진다 |
| | Cursor Bugbot | "Bugbot improves as you define and iterate on custom rules and best practices." 문서에 "learned rules"가 있다 | 코드 리뷰 글 계층. 서버 강제가 아니다 |
| "safe agent deploys" | Komodor | "Unsafe actions get blocked, sensitive data gets redacted automatically, approval gates trigger where it matters, and every decision leaves a record behind." | Komodor 자신의 에이전트를 통제한다 |
| | Dokploy | "Connect AI tools to Dokploy via MCP, or deploy AI-built apps in a governed sandbox with SSO and multitenancy." | 기능 칸의 문구. hero가 아니다 |
| | Railway | 소제목 "Every agent gets its own environment", 본문 "Run agents in parallel without stepping on each other or on production." 별도 칸 "Undo mistakes in seconds" | 격리와 롤백. 규칙 강제가 아니다 |

셀프호스팅 PaaS 3곳(Coolify, Dokploy, CapRover)의 hero는 모두 "배포가 쉽다"를 약속한다. 사고 이후를 약속하는 곳은 없다.

### 3.2 Show HN

Algolia `search?tags=show_hn`으로 29개 질의(self-healing, learns from incidents, guardrails agents deploy, self-hosted PaaS, incident memory, AI SRE, Coolify, Dokploy 등)를 돌려 고유 story 456개를 얻었다. 관련 있는 story만 적는다. points와 댓글 수는 2026-12-06 값이다.

| Story | 날짜 | Points | 댓글 | 약속 | 댓글 요지 |
|---|---|---|---|---|---|
| [Agent Vault](https://news.ycombinator.com/item?id=47865822) (Infisical) | 2026-04-22 | 156 | 55 | 에이전트용 자격증명 proxy | 범위 논쟁. "This doesn’t solve hostile agents." |
| [Claw Patrol](https://news.ycombinator.com/item?id=48462928) (Deno) | 2026-06-09 | 112 | 31 | 에이전트용 보안 방화벽 | "it's default-allow and ships with no rules? Any plans for a default rule set?" 만든 쪽: "No one wants agents to DROP tables." 에이전트가 MCP를 돌아 `psql`을 직접 부르므로 wire 수준에서 막는다. "a single place where we can define rules for all services" |
| [Superlog](https://news.ycombinator.com/item?id=48195021) (YC P26) | 2026-05-19 | 74 | 49 | 스스로 설치되고 버그를 고치는 observability | "What's your moat?" "I could just write a Claude skill for that". 설치가 "left me feeling a bit untrusting" |
| [Neptune.io](https://news.ycombinator.com/item?id=8070011) | 2014-07-22 | 66 | 12 | 서버 알림을 자동으로 고치는 self-healing | 수치 주장에 "Source?" |
| [Nightwatch](https://news.ycombinator.com/item?id=48438180) | 2026-06-07 | 33 | 10 | 읽기 전용 AI SRE | 이름 이야기뿐 |
| [Aura](https://news.ycombinator.com/item?id=49538195) (Mezmo) | 2026-09-02 | 28 | 6 | 사고 조사·수정 에이전트 | "operational safety really requires strict determinism in a lot of places", "permitted tool use enforced outside the model context" |
| [Neptune](https://news.ycombinator.com/item?id=46276419) (Shuttle) | 2025-12-15 | 18 | 8 | 코딩 에이전트에게 DevOps | "can't I just use AI to write terraform for me?" |
| [Volcano](https://news.ycombinator.com/item?id=50560789) | 2026-11-19 | 16 | 1 | self-healing agent cloud | 반응 거의 없음 |
| [Mist](https://news.ycombinator.com/item?id=46669045) | 2026-01-18 | 14 | 9 | 가벼운 셀프호스팅 PaaS | "is this a coolify alternative?" |
| [RobinRelay](https://news.ycombinator.com/item?id=44570436) | 2025-07-15 | 11 | 5 | 반복 알림의 사고 기억 | 본문: "So when the same alert happens again (next week, another team, different cluster), everyone starts from scratch." 댓글은 칭찬과 기술 질문 |
| [Kybernis](https://news.ycombinator.com/item?id=47267024) | 2026-03-05 | 6 | 2 | 에이전트가 같은 행동을 두 번 실행하지 않게 | 반응 적음 |
| [Homebutler](https://news.ycombinator.com/item?id=47648798) | 2026-04-05 | 5 | 1 | self-healing homelab | 작성자: "got tired of the same 3 AM routine" |
| [Singularity](https://news.ycombinator.com/item?id=50004683) | 2026-10-08 | 4 | 0 | 반복 작업에서 배우는 코딩 에이전트 기억 | 댓글 없음 |
| [Tansive](https://news.ycombinator.com/item?id=44499658) | 2025-07-08 | 3 | 0 | "AI Agents that won't accidentally restart your prod database" | 댓글 없음 |
| [Fluid.sh](https://news.ycombinator.com/item?id=46605609) | 2026-01-13 | 2 | 0 | "Make Infrastructure Safe for AI" | 댓글 없음 |
| [Incident Intelligence Layer](https://news.ycombinator.com/item?id=46211746) | 2025-12-09 | 1 | 2 | 실제 on-call에서 배우는 사고 지식 | "Frankly, I was unable to distill what you are trying to achieve here" |
| [Skyline](https://news.ycombinator.com/item?id=50731851) | 2026-12-02 | 1 | 0 | Dokploy 엔진 위 Railway식 PaaS | — |
| [Devpush](https://news.ycombinator.com/item?id=50338205) | 2026-11-02 | 1 | 0 | Docker Compose용 셀프호스팅 PaaS | — |
| [Coolify v2](https://news.ycombinator.com/item?id=30854912) | 2022-03-30 | 158 | 54 | 셀프호스팅 Heroku 대안 | 설치 스크립트가 `daemon.json`을 덮어쓴다는 지적 |

- "learns from incidents", "remembers incidents", "never repeat incident"로 찾은 Show HN 중 10 points를 넘는 것은 RobinRelay(11) 하나다.
- 에이전트 통제(Agent Vault 156, Claw Patrol 112)는 반응이 크다. 그런데 Claw Patrol 댓글의 첫 질문이 "기본 규칙이 없느냐"다. 규칙을 어디서 얻는지가 빈칸으로 남아 있다 `[INFERENCE]`.
- Superlog와 Neptune(Shuttle) 댓글은 "그냥 코딩 에이전트에게 시키면 되지 않나"를 묻는다. 시험지 Q4가 같은 질문이다.

## 4. Framings

F1–F4는 주어진 프레이밍이고, F5와 F6은 데이터에서 나온 후보다.

| ID | Framing | 문장 |
|---|---|---|
| F1 | Product-centric | "Our product never repeats a mistake." |
| F2 | Pain-centric | "Tired of repeating the same deploy mistakes? Our server solves it." |
| F3 | Memory-centric | "What you fixed once, the server remembers." |
| F4 | Agent-safety | "Safe to let agents deploy." |
| F5 | Upgrade shield (데이터) | "When a platform update breaks your server, it breaks only once." |
| F6 | Fix-to-rule (데이터) | "Fix it once. The server enforces it on every deploy." |

F5는 "after update" 문장이 가장 많은 탓 묶음이라서, F6은 사람들의 실제 대안이 cron·script라서 후보로 넣었다.

### 4.1 Positioning canvas (April Dunford)

| | Competitive alternatives | Unique attributes | Value | Target customer | Market category |
|---|---|---|---|---|---|
| F1 | Coolify 그대로, 사고 후 손으로 고침, Komodor·Datadog의 "learning" | 사고 → 규칙, 재생 검증 | 같은 실수를 반복하지 않는 플랫폼 | Coolify 사용자 전반 | 스스로 배우는 PaaS |
| F2 | 체크리스트, 메모, 코딩 에이전트 지시문, CI lint | 모든 배포 경로에서 거부 | 내 반복 실수가 줄어든다 | 같은 설정 실수를 반복하는 1인 개발자 | 배포 실수 방지 guard |
| F3 | 메모·wiki·postmortem 문서, RobinRelay류 사고 기억, 머릿속 | 사고 기록과 규칙의 출처가 서버에 남는다 | 한 번 배운 것이 사라지지 않는다 | 서버를 가끔 만지는 사람, 몇 달 뒤 같은 일을 겪는 사람 | 셀프호스팅 서버의 사고 기억 |
| F4 | MCP 토큰 권한(Coolify `read`/`deploy`/`write`), Claw Patrol, Agent Vault, Railway 격리 환경, 사람이 직접 배포 | Docker daemon 수준 강제라 MCP를 돌아가도 걸린다(13의 6/6) | 에이전트에게 배포를 맡겨도 된다 | Claude Code·Cursor로 Coolify에 배포하는 개발자 | 에이전트 guardrail |
| F5 | 업데이트 미루기, 버전 고정, 업데이트 후 수동 점검, 이슈 트래커 검색 | 플랫폼 버전별 결함 규칙 공유(09) | 업데이트가 두렵지 않다 | 자동 업데이트를 켠 Coolify·Dokploy 운영자 | 셀프호스팅 PaaS 업그레이드 안전장치 |
| F6 | **호스트의 cron, script, systemd timer, watchdog, `daemon.json` 기본값(우회책 18건)**, 플랫폼 기능 요청을 기다림 | 사고에서 규칙 제안 → 재생 검증 → 정상 배포 오탐 검사 → 사람 승인 → 모든 경로 강제. 규칙의 출처(어느 사고) 기록 | 한 번 고친 것을 다시 고치지 않는다. 호스트에 손으로 단 장치를 관리하지 않아도 된다 | VPS 한 대에 Coolify로 앱 여러 개를 돌리는 1인 개발자·소규모 팀 | 셀프호스팅 PaaS의 사고 기반 admission control |

### 4.2 JTBD four forces

| | Push (지금이 싫은 이유) | Pull (새 것이 끌리는 이유) | Anxiety (바꾸기 두려운 이유) | Habit (지금에 머무는 이유) |
|---|---|---|---|---|
| F1 | 업데이트마다 깨짐(L041, L055) | "다시는 없다"는 확신 | "never"를 안 믿는다. Neptune.io 댓글 "Source?" | 이슈 올리고 기다리기 |
| F2 | "Once it happens twice"(L110) | 내 실수가 막힌다 | 내 잘못이라는 전제가 불쾌하다(4661 반박) | "다음엔 조심하자" |
| F3 | "Nobody's growing it"(L145), "we found out from users"(L158) | 고친 이유가 남는다 | 기억만 하고 안 막으면 메모장과 같다. "unable to distill"(1 point) | 블로그에 적어 두기(우회책 12곳이 블로그) |
| F4 | 공개 DB 삭제 사례 4건, MCP 큐 우회 | 에이전트에게 맡겨도 된다 | 막힌 배포 때문에 에이전트가 멈춘다. 이미 MCP 권한이 있다 | 에이전트에게 deploy 권한만 주기, 사람이 확인 |
| F5 | 업데이트 뒤 사고 22/81, "pray the rosary" | 업데이트가 안전해진다 | 실제로 업그레이드를 막지 못한다(3/22) | 업데이트 미루기 |
| F6 | 우회책 18건, "one more thing to install and maintain outside Dokploy on every server" | cron 대신 규칙. 어느 경로로 배포해도 걸린다. 사람 승인 | daemon plugin이 고장 나면 배포가 막힌다(13의 fail-closed), 오탐(14의 37/48) | 이미 cron이 돌고 있다 |

### 4.3 Comparison

언어 적합도는 `pain-language.jsonl`에서 아래 조건으로 센 문장 수 / 출처 수다. 반복 marker는 `again`, `recurring`, `keeps`, `every_time`, `n_times`, `still`, `randomly`, `every_period`다.

| Framing | 언어 적합 조건 | 문장 / 출처 (사고 글 문장) | 탓하는 대상 | 경쟁 문구와 겹침 | 사실과의 일치 | 과장 위험 |
|---|---|---|---|---|---|---|
| F1 Product | `platform_defect` + 반복 marker | 43 / 26 (38) | 플랫폼(=우리 제품) | 중간. Komodor "Better with Every Run", Datadog "learns" | 엇갈림. 반복이 플랫폼 결함인 것은 맞지만, 그 대부분인 업그레이드 사고를 규칙이 못 막는다(3/22) | **높음.** "never" |
| F2 Pain | `own_mistake` + 반복·`forgot`·`never_again` | 12 / 8 (3) | 사용자 | 낮음. Railway "Undo mistakes" | **충돌.** 별도 글 재발 3건 모두 플랫폼 업그레이드. 사고 글 본인 탓 5/112 | 중간. 사용자를 탓함 |
| F3 Memory | `knowledge_lost` 또는 `forgot` | 41 / 30 (28) | 아무도 아님(지식이 사라짐) | 중간. Komodor "shared memory", RobinRelay(11 points) | 맞다. 지식 유실 탓 40. 다만 "forgot" 단어는 1번 | 낮음–중간. "remembers"가 "어떤 재발도 잡는다"로 읽힐 수 있다 |
| F4 Agent-safety | `teammate_or_agent` 또는 에이전트 언급 | 8 / 1 (0) | 에이전트 | **높음.** Komodor, Dokploy, Railway, Claw Patrol(112), Agent Vault(156) | 약하다. 표본에서 에이전트 경로 사고는 P002 하나이고 원인은 플랫폼 결함이다. 공개 DB 삭제 3건은 강제 지점 밖이다. 다만 6/6 경로 강제는 사실이다 | **높음.** "safe"는 절대어. 첫 사고 전에는 규칙이 없다 |
| F5 Upgrade shield | `after_update` | 32 / 16 (32) | 플랫폼 공급자 | 없음 | **충돌.** 언어는 가장 강하지만 능력이 못 따른다(3/22) | **높음** |
| F6 Fix-to-rule | `cron_script` 또는 `never_again` | 24 / 15 (4) | 아무도 아님(고친 것이 흩어짐) | 낮음. Bugbot "custom rules"는 코드 쪽 | **맞다.** 우회책 18건, 6/6 경로, 오탐 검사와 범위 조정(14) | **낮음.** "규칙이 된다"는 그대로 참이다 |

F3과 F6을 합치면 60 / 38(사고 글 32, 우회책 24, 기능 요청 4)로 가장 넓다. F1은 문장 수가 비슷하지만 그 절반 이상이 업그레이드 문장이다.

정직하게 약속할 수 있는 범위는 이렇다. 규칙은 **같은 원인 유형**을 **배포 설정 수준**에서 막는다. 표본 81개 중 그런 사고는 14건(17%)으로 판정됐다. 새 규칙은 **새 배포에만** 강제하고 기존 앱은 audit로 둔다(14의 37/48 오탐 뒤 조정). 첫 사고는 막지 못하고, 앱 코드 버그와 업그레이드 고장, 외부 장애도 막지 못한다.

## 5. Recommendation

**F6 Fix-to-rule을 주 문장으로, F3 Memory를 부제로 쓴다.**

> Fix it once. The server enforces it on every deploy.
> 한 번 고친 것은 서버의 규칙이 된다. 누가, 어느 경로로 배포하든.

이유는 관찰한 데이터다.

| 기준 | F6 + F3 | 근거 |
|---|---|---|
| 실제 대안을 이름으로 부른다 | 우회책 18건이 전부 cron·script·timer·watchdog·기본값이다. "이 cron 대신"이라고 말할 수 있다 | 1.2, 1.3 |
| 사용자 언어 | 60문장 / 38곳으로 가장 넓다 | 4.3 |
| 탓하지 않는다 | 사고 글은 플랫폼(70/112)과 "아무도 몰랐음"(28/112)을 탓한다. 사용자 탓은 반발을 부른다(4661) | 2.2 |
| 자리가 비어 있다 | 9개 경쟁 hero 중 사고 이후를 약속하는 곳이 없다. "learns"와 "safe agents"는 이미 쓰인다 | 3.1 |
| 사실 그대로다 | 6/6 경로 차단(13), 재생과 오탐 검사(14) | 13, 14 |
| 과장 위험 | "never", "safe"가 없다 | 4.3 |

다른 프레이밍이 지는 이유:

- **F1**: "never"는 증명할 수 없다. 데이터에서 반복되는 사고는 대부분 업그레이드 고장인데, 이 규칙이 거의 못 막는다.
- **F2**: 사용자를 탓한다. 데이터의 소수(사고 글 5/112)이고, 공개 재발 3건은 모두 플랫폼 원인이다.
- **F3 단독**: "기억한다"는 메모 도구로 들린다. 기억형 Show HN은 1–11 points였고 "unable to distill" 반응을 받았다. 강제를 말하지 않으면 Komodor·Datadog의 학습 문구와 구별되지 않는다 `[INFERENCE]`.
- **F4**: 근거가 한 출처뿐이다. 범주는 가장 붐빈다. 공개 사고 대부분은 이 제품이 막지 못했을 종류라, 발표에서 그 사례를 들면 반례가 된다 `[INFERENCE]`. 다만 "에이전트 경로도 같은 규칙에 걸린다"는 F6의 증거 장면으로 쓴다.
- **F5**: 언어는 가장 강하지만 능력이 못 따른다. 09의 공유 규칙(플랫폼 버전별 결함)이 실제로 업그레이드를 막게 되면 그때 다시 볼 후보다 `[INFERENCE]`.

### 5.1 How this shapes the demo story

| 질문 | 추천 | 근거 |
|---|---|---|
| 누가 실수하나 | **사람도 에이전트도 아니다. 아무도 안 본 기본값이다.** Coolify 앱 메모리 상한 기본값 `'0'`(무제한) | 탓 분포. 4661에서 같은 사고를 두고 "you made a mistake"가 반박당함. W05 "the wrong default for a single-host install where nobody is watching the disk" |
| 첫 장면 | 옆 앱이 느려지거나 죽는다 → 운영자가 평소처럼 한 번 고친다(상한 설정) → "보통은 여기서 cron이나 메모를 남긴다"는 한 줄 → 서버가 그 수정을 규칙으로 제안한다 | 실제 대안(1.4)을 화면에 먼저 보여 줘야 대체 대상이 보인다 |
| 신뢰 장면 | 재생이 "이 사고를 잡았을 것"을 보이고, 오탐 검사가 정상 앱들을 찾아내 범위를 "새 배포만 강제, 기존 앱은 audit"으로 줄인다 | 14의 37/48. 과장하지 않는다는 것을 장면으로 보인다 |
| 마지막 장면 | 처음과 **다른 경로**로 같은 설정의 배포를 시도해 거부된다. 예: 첫 배포는 Coolify UI, 두 번째는 Claude Code(MCP)와 `docker run`. 거부 메시지에 규칙 ID와 고치는 법이 보인다 | Q4("코딩 에이전트가 못 하는 것")의 답이 이 장면이다. 에이전트는 자기 세션만 묶고, 서버는 UI·API·`docker run`까지 묶는다 |
| 피할 장면 | "AI가 운영 DB를 날렸다"로 여는 장면 | 그 사고들은 이 제품이 막지 못한다(2.3) |
| 주인공 | 서버(규칙)가 일하고, 공은 처음 고친 사람에게 돌린다 `[INFERENCE]` | 7의 Protagonist 참고 |

## Demo prototype

얇은 시제품을 격리된 KVM VM의 Coolify v4.7.10 위에서 처음부터 끝까지 한 번 돌렸다. 버릴 코드다. 재현 방법, 녹화(`out/01-incident.cast`, `out/02-enforce.cast`), 원자료는 [prototypes/ratchet-demo/README.md](prototypes/ratchet-demo/README.md)에 있다.

### Run result

| Step | 관찰 |
|---|---|
| 사고 | 앱 A를 메모리 상한 없이 Coolify MCP 경로로 배포했다(Coolify 기록 `is_mcp: true`). A가 몇 초 만에 2.4 GiB까지 커졌고, 커널이 옆 앱 B(billing-api)를 8번 OOM kill했다. B는 health check 70번 중 33번 실패했다 |
| 규칙 제안 | LLM이 사고 기록만 보고 "메모리 상한 필수" 규칙을 audit 모드로 제안했다 |
| 재생 | 규칙은 A의 컨테이너 생성 시점에 걸린다. B의 첫 health check 실패보다 3.6 s 앞선다 |
| 오탐 검사 | 지금 돌고 있는 두 앱과 14의 정상 기록 37/48에 걸렸다. 범위를 "새 배포는 차단, 기존 B는 기록만"으로 줄였다. 사고를 낸 A는 예외로 두지 않았다 |
| 승인 → 강제 | 승인부터 첫 거부까지 1,223 ms(VM으로 파일 복사 포함). VM 안에서 파일 교체부터 첫 거부까지 104 ms. dockerd PID는 바뀌지 않았다 |
| 다른 경로의 반복 | `docker run` 68 ms 거부. Coolify API 배포 약 9 s 뒤 실패. Coolify UI Redeploy 약 7–8 s 뒤 실패. 상한을 준 배포는 통과했고, 같은 부하에서 A는 자기 상한 안에서 OOM, B는 정상이었다 |

거부 메시지는 API 로그, UI, `docker run`에서 같다:

```text
authorization denied by plugin ratchet: [R-DEMO-01 rev 20] Memory limit is missing. An unlimited container can use all host RAM and get neighbouring apps OOM-killed. (incident DEMO-01) Fix: Set a memory limit for the app (for example in Coolify: Resource Limits > Maximum Memory Limit). ...
```

### What the run shows and does not show

- **Fix-to-rule의 핵심 장면은 실제로 돌았다.** 사고에서 나온 규칙이 재생과 오탐 검사를 거쳐 승인되고, 처음과 다른 경로(UI, API, `docker run`)의 같은 설정을 막았다. 5.1의 마지막 장면이 그대로 섰다.
- **경로 순서가 5.1의 추천과 반대다.** 이번 실행은 사고를 MCP로, 반복을 UI와 API로 냈다. 5.1은 사고를 UI로, 반복을 MCP로 내자고 했다. "다른 경로도 막힌다"는 메시지는 어느 쪽이든 성립한다. MCP 반복 장면이 필요하면 같은 스크립트로 다시 찍을 수 있다 `[INFERENCE]`.
- **MCP 호출은 Claude Code가 아니라 curl이 보낸 같은 JSON-RPC다.** 에이전트가 거부 메시지를 읽고 스스로 배포를 고치는 장면은 없다.
- **Coolify 경로의 거부는 약 7–9 s 걸린다.** Coolify가 이미지를 먼저 빌드하고 그 뒤에 컨테이너를 만들기 때문이다. 규칙 판정 자체는 0.18–0.73 ms다.
- **검증한 규칙과 강제한 규칙이 완전히 같지 않다.** spike plugin에 CEL 엔진이 없어서 "메모리 상한 > 0"만 옮겼다. LLM이 함께 제안한 "상한 ≤ 호스트 RAM 절반" 조건은 재생과 오탐 검사는 거쳤지만 강제되지 않았다. 범위 결정도 LLM이 아니라 `replay.py`의 고정 코드가 했다.
- **사고 재현은 부하를 맞춰야 했다.** 12 workers × 200 MB에서만 옆 앱이 죽었다. 더 무거우면 A가 먼저 죽거나 VM 전체가 멈췄다(run 1–2, `out/incident-run*`).

### Storyboards

같은 실행을 세 가지 이야기로 읽었다. 장면별 자막은 시제품 README에 있다.

| Storyboard | 이번 실행으로 보일 수 있나 | 5.1 추천과의 관계 |
|---|---|---|
| (a) AI 에이전트가 실수 | 예. 사고 배포가 실제 Coolify MCP 경로로 들어왔다 | 5.1은 에이전트 탓으로 여는 장면을 피하라고 한다. 에이전트는 "다른 경로" 중 하나로만 쓴다 |
| (b) 동료가 밤에 실수 | 예. 반복 시도가 실제 UI로 들어왔다. 사고 장면의 "당직자"는 스크립트다 | 사람 탓 프레이밍이라 2.2의 탓 분포와 어긋난다 |
| (c) 플랫폼 업그레이드가 기본값을 되돌림 | 시뮬레이션만. Coolify DB에서 값을 `'0'`으로 되돌려 재배포했고 거부됐다. 실제 업그레이드는 하지 않았다 | 화면에 "simulated"를 표시해야 한다 |
| (d) 아무도 안 본 기본값 (5.1 추천) | 예. Coolify 앱 메모리 상한 기본값이 실제로 `'0'`이고, 이번 사고가 그 기본값에서 났다 | 추천 이야기다. (a)의 실행을 첫 장면 자막만 바꿔 쓴다 |

관찰에 따른 추천: 팀 설명 영상은 **(d)를 주 이야기로, (a)의 MCP 장면을 "다른 경로" 증거로** 쓴다. (c)는 쓰려면 "simulated" 표시가 필요하다.

## 6. Team comprehension test sheet

목적: 팀원이 문장이나 데모만 보고 의도한 약속을 자기 말로 다시 말할 수 있는지 본다. 사용자가 직접 진행한다.

### 6.1 Intended promise (채점 기준, 팀원에게 보여 주지 않는다)

| # | 요소 | 이 요소가 있다는 신호 |
|---|---|---|
| E1 | 사고가 난 **뒤**에 동작한다 | "한 번 터지고 나면", "사고 후에" |
| E2 | 고친 것이 **규칙**이 된다 | "규칙", "정책", "막는 조건" |
| E3 | 규칙이 맞는지 **검증**한다(재생, 정상 배포 오탐 검사) | "그 사고에 넣어 봄", "정상 배포를 막는지 봄" |
| E4 | **사람이 승인**한다 | "승인", "사람이 OK" |
| E5 | 서버가 **모든 배포 경로**에서 강제한다 | "UI든 에이전트든", "docker run도" |
| E6 | 범위는 **같은 원인 유형**이다. 모든 장애가 아니다 | "같은 종류", "첫 번째는 못 막음" |

흔한 오해(나오면 기록한다): "AI가 버그를 고쳐 준다", "모니터링·알림 도구다", "자동 롤백이다", "어떤 장애도 다시 안 난다", "Coolify 플러그인으로 설정을 추천한다", "코딩 에이전트 프롬프트 규칙이다".

### 6.2 Script

1. 팀원 한 명씩 따로 진행한다. 다른 팀원의 답을 듣지 않게 한다.
2. 설명 없이 문장 카드 하나를 30초 보여 주고 치운다. 카드는 7의 슬로건 후보 중 하나다. 팀원마다 다른 카드를 주면 비교할 수 있다.
3. Q1–Q4를 묻는다. 진행자는 맞다·틀리다를 말하지 않고 "조금 더 말해 줄래?"만 쓴다.
4. 데모(위 Demo prototype)를 끝까지 보여 준다. 설명은 화면 자막 외에 덧붙이지 않는다.
5. Q1–Q4를 다시 묻는다. 답은 들은 그대로 받아 적는다.
6. 마지막에 Q5 "이걸 쓴다면 지금 쓰는 무엇을 그만두겠나?"를 묻는다(대안 인식 확인).

### 6.3 Questions

| # | Question | 의도한 답의 핵심 |
|---|---|---|
| Q1 | 이게 뭔지 한 문장으로 말해 줘 | E1 + E2 + E5 |
| Q2 | 누구의 어떤 문제를 풀어? | 셀프호스팅 서버 운영자. 한 번 고친 것이 흩어지거나 다른 경로로 다시 들어오는 문제. 사용자를 탓하지 않는 답이면 의도대로다 |
| Q3 | Coolify랑 뭐가 달라? | Coolify는 배포를 한다. 이것은 Coolify 위에서 사고를 규칙으로 바꿔 모든 경로에 강제한다 |
| Q4 | 서버가 한 일 중 코딩 에이전트가 못 하는 건? | 에이전트를 거치지 않는 경로(UI, API, `docker run`)까지 막는다. 세션이 끝나도 남는다. 재생과 오탐 검사로 규칙을 검증한다 |
| Q5 | 이걸 쓰면 지금 쓰는 무엇을 그만두겠어? | cron, 스크립트, 메모, "다음엔 조심" |

### 6.4 Recording table

| 팀원 | 본 카드 | 단계(문장/데모) | Q1 그대로 | Q2 그대로 | Q3 그대로 | Q4 그대로 | Q5 그대로 | E1 | E2 | E3 | E4 | E5 | E6 | 오해 | 합계 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | | 문장 | | | | | | | | | | | | | |
| A | | 데모 | | | | | | | | | | | | | |
| B | | 문장 | | | | | | | | | | | | | |
| B | | 데모 | | | | | | | | | | | | | |

### 6.5 Scoring

- 요소마다 0 = 없음, 1 = 비슷한 말이 있으나 흐림, 2 = 분명히 말함. Q1–Q5 답 전체에서 한 번이라도 나오면 센다. 합계 0–12.
- 오해 하나마다 −2. 특히 "어떤 장애도 다시 안 난다"(E6의 반대)는 과장으로 읽혔다는 신호라 따로 표시한다.
- 판정:
  - 데모 뒤 합계 8 이상이고 E2와 E5가 모두 2이면 전달됐다.
  - 문장 단계에서 E2가 0이면 그 카드는 약속을 전하지 못한다.
  - 데모 뒤에도 E5가 0이면 데모의 마지막 장면(다른 경로 거부)이 약하다.
- 채점은 진행자 혼자 하지 말고, 적은 답만 보고 다른 사람 한 명이 따로 채점한다. 두 사람 점수가 요소 둘 이상에서 다르면 그 답을 함께 다시 본다.
- 카드별 평균을 비교하되, 팀원 4명이면 차이가 우연일 수 있다. 숫자보다 오해 목록을 더 무겁게 본다.

## 7. Decisions for the user

정하지 않는다. 근거만 적는다.

| # | Decision | 고를 수 있는 답 | 근거 |
|---|---|---|---|
| P1 | 최종 슬로건 | (a) "Fix it once. The server enforces it on every deploy." (b) "한 번 고친 것은 서버의 규칙이 된다." (c) "What you fixed once, the server remembers." (d) "Safe to let agents deploy." (e) 시험지 결과로 새로 씀 | (a)(b)는 4.3에서 과장 위험이 가장 낮고 언어 적합이 넓다(F6 + F3 60/38). (c)는 강제가 빠진다. (d)는 경쟁 문구와 가장 많이 겹치고 근거 출처가 1곳이다. 시험지(6)의 문장 단계 E2, E5 점수로 고를 수 있다 |
| P2 | 대상 사용자 | VPS 위 1인 개발자 / homelab 사용자 / 소규모 팀 / 코딩 에이전트로 배포하는 개발자 | 우회책 18건은 대부분 VPS 운영자의 디스크·인증서 문제다. selfh.st 2026 설문은 homelab 중심이고 Coolify 응답자는 78명이다(12). 에이전트 배포자는 공개 근거가 4건이고 표본 사고 글에는 없다(2.3) |
| P3 | 톤 | 차분한 엔지니어링(검증, 범위, 승인) / 공포형("AI가 서버를 날린다") / 피로 공감형("또 cron?") | 고통 문장의 탓은 플랫폼과 "아무도 몰랐음"이 74%다. HN에서는 수치 주장에 "Source?", 의도 불명에 "unable to distill"이 붙었다. 공포형 사례(2.3)는 이 제품이 막지 못하는 종류다 |
| P4 | 주인공 | 사용자(처음 고친 사람) / 에이전트(배포하는 손) / 서버(규칙을 지키는 쪽) | 사용자를 주인공으로 하면 "실수한 사람"으로 읽힐 위험이 있다(4661). 에이전트를 주인공으로 하면 F4로 기운다. 서버를 주인공으로 하면 Q4의 답이 화면에 나오지만 "또 하나의 자동화"로 보일 수 있다. 섞는 안: 사람이 고치고, 서버가 그것을 규칙으로 지킨다 `[INFERENCE]` |

## What this cannot answer

- **실제 사용자가 이 문장에 끌리는가.** 공개 글의 언어는 고통의 모양만 보여 준다. 끌림은 시험지(6)와 MVP 사용자로 본다.
- **탓 분포의 모집단 값.** 표본은 키워드로 뽑은 도움 요청 글이고 GitHub 이슈 트래커가 54/81이다. 이슈 트래커는 플랫폼 결함 모음이라 `platform_defect`가 과대 대표된다(12의 Sampling bias). 우회책 블로그만 보면 본인 탓이 16/31로 가장 많다.
- **Discord.** Coolify와 Dokploy의 주 지원 채널이고 보지 않았다.

## Unverified

- 탓 분류, 사고 뒤 행동, 규칙으로 막을 수 있었는지는 Claude Haiku 5.5 판정기의 단일 판정이다. 사람이 검증한 것은 손으로 고친 4문장뿐이다. "규칙으로 막을 수 있었다" 14/81과 "업그레이드 사고 중 막을 수 있는 것" 3/22는 특히 거친 값이다.
- PocketOS 사고가 Railway API를 거쳤다는 설명은 The Guardian 본문에서 확인하지 못했고 2차 정리(Korvalis)에만 있다.
- Vercel과 Render의 hero는 회전 문구라 HTML에서 조각으로만 보였다. 화면에 보이는 순서는 확인하지 않았다.
- Komodor는 HEAD 요청에 403을 냈다. GET으로 받은 본문은 정상이었다.
- 경쟁 문구는 2026-12-06 UTC 시점의 HTML이다. A/B 시험이나 지역별 차이는 보지 않았다.

## Sources

데이터

1. `validation-data/pain-language.jsonl` (159행, 이 문서에서 만듦). 필드: `id`, `source_url`, `source_key`, `source_kind`, `phrase`, `blame`, `incident_type`, `markers`.
2. `validation-data/problem-sample.jsonl`, `problem-labels-coder1.jsonl`, `workarounds.jsonl` (12에서 만듦).

기능 요청 (2026-12-06 확인)

3. https://github.com/Dokploy/dokploy/issues/319 , https://github.com/coollabsio/coolify/discussions/4661 , https://github.com/coollabsio/coolify/issues/589 , https://github.com/Dokploy/dokploy/issues/2771 , https://github.com/coollabsio/coolify/issues/1915 , https://github.com/Dokploy/dokploy/issues/3601 , https://github.com/coollabsio/coolify/discussions/12476 , https://github.com/Dokploy/dokploy/issues/5634 , https://github.com/Dokploy/dokploy/issues/6200

에이전트 사고 (2026-12-06 확인)

4. https://github.com/coollabsio/coolify/issues/12442
5. The Register, 2025-07-21: https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/
6. Alexey Grigorev, "How I Dropped Our Production Database and Now Pay 10% More for AWS": https://aishippingblog.com/p/how-i-dropped-our-production-database
7. The Guardian, 2026-04-29: https://www.theguardian.com/technology/2026/apr/29/claude-ai-deletes-firm-database
8. The Guardian, 2026-02-20: https://www.theguardian.com/technology/2026/feb/20/amazon-cloud-outages-ai-tools-amazon-web-services-aws ; GeekWire: https://www.geekwire.com/2026/amazon-pushes-back-on-financial-times-report-blaming-ai-coding-tools-for-aws-outages
9. Manifold Agent incident ledger: https://www.manifold.security/incidents/anthropic-supabase-prisma-wipe-2026 ; Korvalis, "AI agents that deleted production databases: the list" (2026-11-27 갱신): https://www.korvalis.app/blog/ai-agents-deleted-production-databases

경쟁 문구 (2026-12-06 UTC 15시경)

10. https://coolify.io/ , https://dokploy.com/ , https://caprover.com/ , https://railway.com/ , https://render.com/ , https://vercel.com/ , https://komodor.com/ , https://www.datadoghq.com/product/ai/bits-ai-sre/ (→ /product/ai/bits-investigation/), https://cursor.com/bugbot , https://cursor.com/docs/bugbot

Hacker News

11. Algolia API: https://hn.algolia.com/api/v1/search?tags=show_hn , items: https://hn.algolia.com/api/v1/items/<id>. story 링크는 3.2 표에 있다.

배경

12. [12-problem-evidence.md](12-problem-evidence.md) (R, W, T, 표본 편향), [13-enforcement-spike.md](13-enforcement-spike.md) (6/6 경로), [14-rule-proposal-test.md](14-rule-proposal-test.md) (메모리 상한 규칙 37/48 오탐), [15-validation-report.md](15-validation-report.md), [10-ratchet-design.md](10-ratchet-design.md) (Coolify 메모리 상한 기본값 `'0'`)
