# OneBar — 자체 심사 R2·R3 (2026-12-15 02:xx KST)

공식 심사: 4항목 × 1~5점 동일 비중(총 20점) → 100점 환산 = 총점 × 5
R1(기준선 77.5) → R2(90.0) → R3(92.5). 점수를 올린 항목마다 실제로 고친 것을 적었고,
올리지 못한 항목은 남은 감점 사유를 그대로 적었습니다.

## 점수 추이

| 심사 항목 | R1 | R2 | R3 | 무엇을 고쳤나 |
| --- | --- | --- | --- | --- |
| Barrier Removed | 4.0 | 4.5 | **5.0** | 추정 비교("60초 720p ≈ 7.5MB")를 **실측**으로 교체: 공개 학습 페이지 4곳을 같은 400kbps 회선에서 로드해 바이트·요청 수를 기록(`tools/benchmark_alternatives.py`, `tools/alternatives.json`). R3에서 "제약 → 강제된 설계 → 검증 방법" 표를 Devpost 본문에 추가해 실제 제약에 대한 이해를 증빙 |
| Learning Value | 3.5 | 4.5 | **4.5** | 약속만 하고 화면에 없던 **worked example을 실제로 렌더**(4단계 진행 + 막대 비교), 문항 6개에 막대 시각 모델, 정답 시 두 막대 비교, "첫 시도 정답/오답 횟수"로 점수 표기를 정직하게, 인쇄 학습지에 교사용 답안·오개념 표 추가 |
| Inclusive Experience | 4.0 | 4.5 | **4.5** | 영구 aria-live 1개로 낭독 보장, 오답→피드백 / 정답→Next / 다음 문항→제목으로 **포커스 이동**, `aria-keyshortcuts`, 다크 모드(자동·수동), Windows 강제색(forced-colors), 음성 엔진 없음 안내. axe-core 4.10.3 위반 0(라이트·다크 × 7화면 × 390/1440 = 28조합), 대비 최소 6.71:1(라이트)·8.86:1(다크) |
| Working Prototype & Explanation | 4.0 | 4.5 | **4.5** | 라이브·단일 파일 링크, 자동 테스트 14 → **23개**, 브라우저 감사 도구와 리포트, **2분 8초 자막 영상 + WebVTT + 대본**, 한계·AI 고지, 3:2 스크린샷 6장(캡션 포함) |
| **총점(20점)** | 15.5 | 18.0 | **18.5** | |
| **100점 환산** | **77.5** | **90.0** | **92.5** | |

## R3에서 남은 감점 사유 (95점 미달, 2.5점)

1. **실제 학습자·교실 검증 없음** — Barrier Removed와 Learning Value에서 "실제로 도움이 되었는가"를
   보여줄 자료가 없다. 학습자는 서사("The learner I had in mind is 12 …")이고, 측정은 회선·바이트·
   접근성까지다. 12분 수업을 실제 1~2명에게 풀게 하고 "전/후 3문항" 결과를 남기면 이 두 항목이 닫힌다.
2. **스크린리더 실사용 세션 없음** — Inclusive Experience가 4.5인 이유. 낭독 경로(영구 live region,
   포커스 이동, 버튼 접근성 이름)는 구현·자동 감사로 확인했지만, VoiceOver/TalkBack으로 실제 낭독을
   들어 본 기록이 없다. 한 번의 실기기 녹음이면 5로 올릴 수 있다.
3. **영상이 무음이고 YouTube 업로드가 아님** — Prototype & Explanation 4.5. 자막(VTT)·대본은 있으나
   Devpost 영상 필드는 YouTube/Vimeo 임베드만 받아 본문 링크(GitHub MP4)로 대신했다.
4. **수업 1개·영어 전용** — 범위 한계로 명시했고, 심사 기준이 "small prototype"이라 감점 폭은 작다.

## 검증 증빙 (재현 명령)

| 증빙 | 파일 | 명령 |
| --- | --- | --- |
| 빌드·바이트 예산·외부 참조 0 | `dist/onebar.html` (48,733 bytes) | `python3 build.py` |
| 자동 테스트 23개 | `tests/test_onebar.py` | `python3 -m pytest tests -q` |
| 브라우저 감사(axe·레이아웃·키보드·세션·대비) | `tools/audit-report.json` | `python3 tools/audit.py` |
| 느린 회선 실측 비교 | `tools/alternatives.json` | `python3 tools/benchmark_alternatives.py` |
| 데모 영상·자막·대본 | `demo/onebar-demo.mp4` (2:08), `.vtt`, `transcript.md` | `python3 demo/capture_shots.py && python3 demo/make_video.py` |
| Devpost 재제출 확인 | `evidence/devpost-project-page-2026-12-15.png`, `evidence/devpost-submitted-2026-12-15.png` | — |
| 라이브 화면 | `evidence/live-390-2026-12-15.png` | https://jin010511.github.io/onebar/ |

## 사용자만 할 수 있는 일 (점수를 실제로 더 올리는 순서)

1. **영상 YouTube 업로드**(자막 파일 `demo/onebar-demo.vtt` 첨부) → Devpost 영상 필드에 URL 입력.
2. **VoiceOver/TalkBack으로 5분 사용**(문항 1개 오답 → 낭독 확인) 후 소감 한 줄 → 한계·검증 문단에 반영.
3. **중학생/초등 1~2명에게 12분 수업 풀게 하기**(문제 3개 전/후) → Learning Value 증빙.
4. Devpost 썸네일 교체(편집 → Change image → `thumbnail-3x2.png`). 현재 카드 썸네일에는 이전 버전의
   "32 KB" 문구가 남아 있고, 이 작업에서 파일 업로드 창을 자동으로 넘길 수 없어 그대로 두었습니다.
