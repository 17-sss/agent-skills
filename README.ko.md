# Agent Skills

[English](README.md) | 한국어 | [빠른 시작](#빠른-시작) | [스킬 목록](#한눈에-보기) | [검증](#유지보수와-검증)

요구사항 정리부터 PR 리뷰까지, 코딩 에이전트에게 자주 맡기는 작업을 모았습니다. **스킬 17개** 모두 필요한 기능을 지원하는 에이전트에서 하나씩 설치해 쓸 수 있습니다.

<p align="center">
  <img src="assets/skill-visuals/agent-skills-dino-hero.png" width="420" alt="">
</p>

## 빠른 시작

`project-docs`로 README를 수정 없이 점검해 봅니다. 이 예시에는 Codex, Git, `npx`가 포함된 Node.js 22.20.0 이상이 필요합니다([skills CLI 1.11.0 기준](https://github.com/vercel-labs/skills/blob/v1.11.0/package.json)). `README.md`가 있는 프로젝트의 루트에서 Bash로 실행하세요.

```bash
npx skills add 17-sss/agent-skills \
  --skill project-docs --agent codex
npx skills list
```

설치 범위를 물으면 **Project**를 선택하세요. **Project Skills** 목록에 `project-docs`가 보이면 설치된 겁니다. 설치 과정에서 `.agents/skills/project-docs/`가 생기고 `skills-lock.json`이 생성되거나 갱신됩니다. 같은 프로젝트를 Codex에서 열고 아래처럼 요청하세요.

```text
$project-docs
README.md를 수정 없이 점검해줘.
처음 온 사람이 설치할 수 있을까?
링크도 확인하고 문제가 있으면
위치와 수정안을 알려줘.
```

점검 중에는 파일이 바뀌지 않습니다. 예를 들어 `README.md`에 `docs/setup.md` 링크가 있는데 해당 파일이 없다면, 대화에서 링크의 위치와 수정안을 확인할 수 있습니다.

링크만 다시 확인하려면 Python 3.9 이상에서 아래 명령을 실행하세요. 로컬 링크가 깨졌다면 파일명과 줄 번호를 출력하고 0이 아닌 종료 코드를 반환합니다. 외부 URL은 건너뜁니다.

```bash
python3 .agents/skills/project-docs/scripts/check_docs.py --root . README.md
```

다른 스킬을 설치하려면 `project-docs`를 원하는 이름으로 바꾸세요. 여러 프로젝트에서 쓰려면 `--global`을 추가합니다. [에이전트 선택과 설치 경로(영문)](docs/skill-classification.md#codex-installation-paths)도 확인할 수 있습니다. 설치 전에 목록만 보려면 다음 명령을 실행하세요.

```bash
npx skills add 17-sss/agent-skills --list
```

## 한눈에 보기

스킬 이름을 누르면 복사해서 쓸 수 있는 예시로 이동합니다. 필요한 도구는 [스킬별 호환성 표(영문)](docs/skill-classification.md#audited-inventory)에서 확인하세요.

- `Planning`: [`spec-interview`](#spec-interview)로 모호한 요구사항을 구체화합니다. [`reviewed-plan`](#reviewed-plan)으로 구현 계획을 검토합니다.
- `Execution`: [`completion-loop`](#completion-loop)으로 승인한 작업을 구현하고 검증합니다. [`milestone-runner`](#milestone-runner)로 단계별 진행 상황을 기록하고 이어서 작업합니다.
- `Design`: [`design-loop`](#design-loop)로 실행 중인 화면을 개선하고, 기준 화면이 정해져 있다면 [`visual-match`](#visual-match)로 맞춥니다.
- `Git Workflow`: 새 커밋은 [`commit-helper`](#commit-helper)로 만들고 기존 커밋은 [`commit-history-cleanup`](#commit-history-cleanup)으로 정리합니다. PR을 검토할 때는 [`github-pr-review`](#github-pr-review), 초안을 작성하거나 게시할 때는 [`github-pr-publish`](#github-pr-publish)를 씁니다. [`review-gate`](#review-gate)로 PR 생성이나 병합 전에 위험을 점검합니다.
- `Project Memory`: 다음에 이어 할 일은 [`handoff-memory`](#handoff-memory), 과거 결정의 배경은 [`project-chronicle`](#project-chronicle), 프로젝트 사용법은 [`project-docs`](#project-docs)로 정리합니다.
- `Experimental`: [`audio-asset-generator`](#audio-asset-generator)로 제품에 쓸 소리를 만들고, [`godot-dev-loop`](#godot-dev-loop)로 Godot 게임을 다듬습니다. 두 스킬은 아직 검증 중이라 동작과 사용법이 달라질 수 있습니다.
- `Legacy`: 기존 요청에서 사용하던 [`minimal`](#minimal)을 계속 호출할 수 있습니다.

## 사용 원칙

- Codex에서는 `$스킬이름`을 넣어 호출하세요. 이름을 직접 지정해야 하는 스킬은 [호환성 표(영문)](docs/skill-classification.md#audited-inventory)에 표시했습니다. 다른 에이전트의 호출 방식은 다를 수 있습니다.
- 각 스킬은 독립적으로 동작합니다. 후속 작업에 쓸 수 있는 스킬을 추천받아도 실행 여부는 직접 정합니다.
- 원하는 작업 범위를 알려주세요. 미리보기만 요청하면 게시, 파일 업로드, push, 커밋 이력 변경은 진행하지 않습니다.

## 공통 스킬

여러 에이전트에서 제공하는 도구로 실행할 수 있습니다. 각 설명의 링크에서 필요한 도구와 세부 동작, 제약 사항을 확인할 수 있습니다. 별도 표시가 없는 스킬 지침은 영문입니다.

### spec-interview

[요구사항 인터뷰](skills/spec-interview/SKILL.md)는 저장소에서 확인할 수 있는 내용을 먼저 조사하고, 결정이 필요한 부분만 한 번에 하나씩 묻습니다. 파일을 수정하지 않고 작업 범위와 제외할 일, 검증 가능한 완료 조건을 정리합니다.

사용 예시:

```text
$spec-interview
팀 API 키 발급과 폐기 권한을 정하자.
기존 권한 구조부터 확인해줘.
질문은 한 번에 하나씩 하고
요구사항 정리까지만 해줘.
```

### reviewed-plan

파일을 수정하지 않고 [구현 계획을 검토](skills/reviewed-plan/SKILL.md)합니다. Architect와 Critic이 같은 계획을 각자 읽기 전용 환경에서 차례로 검토합니다. 독립 검토가 불가능하면 `NOT APPROVED`로 멈춥니다. Codex에서는 `/plan $reviewed-plan`으로도 호출할 수 있습니다.

사용 예시:

```text
$reviewed-plan
서버 세션으로 옮길 계획을 세워줘.
기존 클라이언트와 호환돼야 해.
수정할 파일과 위험 요소, 롤백 방법,
검증 절차를 포함해줘.
```

### completion-loop

승인한 계획이나 명확히 요청한 수정을 [구현부터 검증까지](skills/completion-loop/SKILL.md) 진행합니다. 유효한 테스트 결과는 재사용하고 변경의 영향을 받은 항목은 다시 확인합니다. 독립적인 읽기 전용 검토가 필요한데 실행할 수 없다면 해당 검토를 미완료로 남깁니다.

사용 예시:

```text
$completion-loop
재현된 캐시 키 오류를 고쳐줘.
회귀 테스트를 실행하고 이 캐시를
공유하는 다른 호출부도 확인해줘.
남은 검증을 알려주고 커밋은 하지 마.
```

목표 추적 도구가 없어도 쓸 수 있습니다. 지원하는 Codex 모델에서 `/goal`을 입력하면 Persistent 모드가 켜집니다. 별도 Goal을 제공하는 환경도 있습니다.

> `/goal Implement the approved plan within its scope and completion criteria. Use $completion-loop.`

### milestone-runner

[단계별 목표를 순서대로 실행](skills/milestone-runner/SKILL.md)하고 [상태 관리 도구](skills/milestone-runner/references/goal-state-cli.md)로 계획과 검증 이력을 `.agent-workflows/goals/` 아래에 저장합니다. `local` 모드에서는 중단 후 같은 계획을 직접 재개합니다. 환경에 따라 Persistent 모드나 별도 Goal도 쓸 수 있습니다. 어느 모드든 구현을 변경했다면 독립 리뷰가 필요합니다.

사용 예시:

```text
$milestone-runner
승인된 세션 이전 계획을 실행해줘.
각 단계를 검증한 뒤 다음으로 넘어가고
마지막에 전체 검증과 독립 리뷰를 해줘.
```

### design-loop

스크린샷과 주요 동작을 근거로 [화면을 검토하거나 개선](skills/design-loop/SKILL.md)합니다. 검토만 요청하면 코드를 수정하지 않습니다. 수정한 화면은 영향을 받은 상태별로 다시 확인합니다. 브라우저를 새로 설치할 때는 먼저 승인을 받습니다.

사용 예시:

```text
$design-loop
데스크톱과 모바일 결제 화면을 다듬어줘.
상품명이 길어도 구매 버튼을
누를 수 있는지 확인해줘.
```

### visual-match

승인된 이미지나 URL을 기준으로 화면 크기와 상태를 맞춰 [렌더링 결과를 비교](skills/visual-match/SKILL.md)합니다. 기본 통과 조건은 가장 낮은 유사도 점수가 90점 이상이고, 비교 결과의 신뢰도가 높으며, 중대한 차이가 없는 것입니다.

사용 예시:

```text
$visual-match
첨부한 결제 화면 두 장에 맞춰줘.
화면 크기와 장바구니 상태를 재현하고
최저 유사도 점수와 남은 차이를 보여줘.
```

### commit-helper

스테이징한 변경만 바탕으로 [커밋 메시지를 작성하거나 로컬 커밋을 만듭니다](skills/commit-helper/SKILL.md). 저장소 규칙과 최근 이력을 따르며, 제목은 55자 이내로 작성합니다. 변경에 공통된 범위가 없다면 scope를 생략합니다.

사용 예시:

```text
$commit-helper
스테이징한 결제 화면 수정만 커밋해줘.
저장소의 커밋 형식을 따르고
push는 하지 마.
```

### commit-history-cleanup

[기준 브랜치와 기존 커밋을 비교](skills/commit-history-cleanup/SKILL.md)해 어떤 수정을 합칠지, 어떤 커밋을 따로 둘지 설명합니다. 정리할 필요가 없으면 그대로 두도록 제안합니다. [로컬 이력 변경](skills/commit-history-cleanup/references/apply.md)을 요청하면 기존 커밋을 백업하고 최종 파일 내용이 같은지 검증합니다. 원격 반영은 별도 요청이 필요합니다.

사용 예시:

```text
$commit-history-cleanup
현재 브랜치를 origin/main과 비교해줘.
합칠 만한 후속 수정이 있다면
커밋 ID와 이유를 보여줘.
이력은 변경하지 마.
```

### github-pr-review

최신 head와 base를 확인하고 [기존 PR을 검토](skills/github-pr-review/SKILL.md)합니다. 이전 스레드를 다시 확인하고 발견한 문제는 변경된 줄에 연결합니다. 게시를 승인하기 전까지 리뷰는 초안으로 남습니다.

사용 예시:

```text
$github-pr-review
이 브랜치의 PR에 회귀가 있는지 봐줘.
파일과 줄 번호를 넣어 코멘트 초안만
작성하고 게시하지 마.
```

### github-pr-publish

현재 브랜치와 저장소 템플릿으로 [PR 초안을 미리 확인](skills/github-pr-publish/SKILL.md)합니다. 화면이 바뀌었다면 [변경 전후 비교 이미지](skills/github-pr-publish/README.md#optional-visual-comparison)를 넣을 수 있습니다. 브랜치 push, 파일 업로드, PR 생성은 각각 허용한 범위에서만 진행합니다.

사용 예시:

```text
$github-pr-publish
현재 브랜치의 PR 초안을 보여줘.
모바일 섹션에 before.png와
after.png를 나란히 배치해줘.
push, 업로드, PR 생성은 하지 마.
```

### review-gate

위험이 큰 변경을 [두 검토자가 병렬로 검토](skills/review-gate/SKILL.md)합니다. 서로 격리된 읽기 전용 환경에서 같은 자료로 동작과 아키텍처를 각각 확인합니다. 격리나 근거가 부족하면 `INCONCLUSIVE`로 판정합니다. Codex에서 일상적인 검토에는 native `/review`를 쓰세요.

사용 예시:

```text
$review-gate
세션 이전 변경을 병합하기 전에
동작과 아키텍처를 따로 검토해줘.
병합을 막는 문제를 알려주고
작업 중인 파일은 수정하지 마.
```

### handoff-memory

[작업 상태를 기록하거나 이어서 진행](skills/handoff-memory/SKILL.md)합니다. 기본 문서는 저장소의 `docs/HANDOFF.md` 또는 워크스페이스의 `_memory/HANDOFF.md`입니다. 재개할 때는 다음 작업에 필요한 변경이 현재 작업 폴더에 실제로 있는지 확인합니다.

사용 예시:

```text
$handoff-memory
인수인계 문서를 갱신하고 검증해줘.
통과한 검증과 선행 변경의 위치,
다음 사람이 확인할 일을 기록해줘.
```

### project-chronicle

Git 이력과 문서, 코드를 바탕으로 [프로젝트가 변해 온 과정](skills/project-chronicle/SKILL.md)을 복원합니다. 관련 변경을 시기별로 묶고 근거가 부족한 결정은 따로 표시합니다. 기본 기록 위치는 `docs/project-history/`입니다.

사용 예시:

```text
$project-chronicle
인증 방식이 어떻게 바뀌었는지 기록해줘.
주요 변경마다 근거를 연결하고
결정 이유를 알 수 없으면 표시해줘.
```

### project-docs

[README와 가이드](skills/project-docs/SKILL.md)를 만들고 관리합니다. 수정 없이 점검만 할 수도 있습니다. README에 따라 해 볼 예시를 넣거나, 프로젝트에 맞게 짧은 소개에서 기존 가이드로 바로 연결합니다. 관련 번역과 스크린샷, 링크도 함께 확인합니다.

사용 예시:

```text
$project-docs
영문과 한국어 README를 갱신해줘.
설치 방법은 양쪽에 남기고
결제 단계 옆의 스크린샷을 교체해줘.
문제 해결 가이드 링크도 확인해줘.
```

### audio-asset-generator

**실험적 스킬입니다.** 기존 음원을 활용하거나 로컬에서 WAV 파일을 합성해 [제품에 효과음을 추가](skills/audio-asset-generator/SKILL.md)합니다. 비용이 드는 생성은 승인을 받습니다. 파일 검사 결과와 직접 들어 본 결과를 구분합니다.

사용 예시:

```text
$audio-asset-generator
클릭음과 성공음을 로컬에서 만들고
음소거 설정에 연결해줘.
직접 재생해 본 소리도 알려줘.
```

### godot-dev-loop

**실험적 스킬입니다.** [Godot 4 게임을 단계별로 개발](skills/godot-dev-loop/SKILL.md)하며 진행 상황을 프로젝트에 기록합니다. 화면 검증에는 실제 창에서 캡처한 PNG를 열어 보는 과정이 필요합니다. [실행 검증 현황](skills/godot-dev-loop/README.md#verification-status)을 먼저 확인하세요.

사용 예시:

```text
$godot-dev-loop
이 Godot 4 프로젝트를 준비해줘.
게임의 기본 구상과 종료 조건을 정하고
실제 창을 캡처해 PNG를 확인해줘.
자동 반복 실행 전에 멈춰줘.
```

### minimal

**레거시 스킬입니다.** [Minimal](skills/minimal/SKILL.md)은 호환성 문제와 중대한 오류만 수정합니다. 새 프로젝트에서는 코드 재사용과 테스트 유지 원칙을 프로젝트의 에이전트 지침에 적어 두세요.

사용 예시:

```text
$minimal
같은 검색어의 중복 요청을 막아줘.
기존 캐시를 활용하고 요청 실패 후
재시도하는 경우도 테스트해줘.
```

## 유지보수와 검증

이 저장소의 루트에서 로컬 테스트와 패키지 검사를 실행합니다. 두 번째 명령에는 `skill-creator`의 `quick_validate.py`와 PyYAML을 불러올 수 있는 Python이 필요합니다.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/check-native-workflow-skills.py --require-validator
python3 skills/project-docs/scripts/check_docs.py --root . README.md README.ko.md docs/*.md
```

### Workflow checker modes

`python3 scripts/check-native-workflow-skills.py`에 필요한 옵션을 추가하세요.

| 옵션 | 네트워크 | 검사 범위 |
| --- | --- | --- |
| 옵션 없음 | 불필요 | 패키지, 메타데이터, 로컬 링크, 카탈로그 누락과 그룹을 확인합니다. 검증기가 있으면 함께 실행합니다. |
| `--require-validator` | 불필요 | 검증기나 필요한 패키지가 없으면 실패로 처리합니다. |
| `--check-upstream` | 필요 | 관리 대상 워크플로 6개의 원본 해시를 최신 업스트림 아카이브와 비교합니다. |
| `--check-codex-docs` | 필요 | 기록해 둔 기능 설명이 Codex 매뉴얼에 남아 있는지 확인합니다. |

[카탈로그 유지보수(영문)](docs/skill-classification.md#maintenance-rule)에서 스킬 탐색과 패키지 테스트를, [워크플로 관리 가이드(영문)](docs/native-workflow-skills-maintenance.md)에서 네트워크를 사용하는 종합 검사와 실행 검증 절차를 확인할 수 있습니다.

## 저장소 구조

- [`skills/`](skills/)에는 스킬별 폴더가 있습니다. 각 폴더의 `SKILL.md`에서 시작하세요. 보조 도구와 참고 문서도 함께 들어 있습니다.
- [`marketplace.json`](.claude-plugin/marketplace.json)은 CLI에 표시할 그룹을 정합니다. Claude Code를 설치할 필요는 없습니다.
- [`scripts/`](scripts/)와 [`tests/`](tests/)에서 카탈로그와 패키지 동작을 검사합니다.
- [`docs/`](docs/)에는 설치 방법과 유지보수 절차, 시점별 검증 기록이 있습니다. [`assets/`](assets/)에는 카탈로그에 쓰는 이미지가 있습니다.
