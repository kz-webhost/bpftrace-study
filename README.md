# bpftrace 관측 노트

초보자부터 중급자를 위한 11개 페이지의 한국어 HTML 교재. 왼쪽 학습 목차, 장내 목차, 검색, 코드 복사, 읽음 기록, 해설 퀴즈, 6개 조작형 실험과 직접 제작한 SVG 도해를 포함한다.

## 읽기와 실행

`index.html`을 직접 열거나 다음 정적 서버를 실행한다. 빌드나 패키지 설치가 필요 없다.

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

브라우저에서 `http://127.0.0.1:8765/`를 연다. 모든 본문은 정적 HTML에 들어 있다. JavaScript가 꺼져도 본문·코드·페이지 탐색·복습 정답을 읽을 수 있다. 외부 폰트·런타임·분석 서비스는 사용하지 않는다. 읽음 기록은 브라우저 localStorage에만 저장한다. 외부 자료 링크는 공식 문서로 연결된다.

## 문서 구조

- `index.html`: 개념과 학습 경로
- `first-run.html`: 실습 환경, 설치, 첫 관측
- `how-it-works.html`: 분석·컴파일·검증·연결·이벤트 처리
- `language.html`: 프로브·조건·액션, 변수·타입
- `probes.html`: 프로브 지도와 선택기
- `uprobe-kprobe.html`: uprobe·kprobe의 개념, 동작 원리, 진입·복귀와 실습
- `maps.html`: 집계 모형과 히스토그램
- `latency.html`: 진입·복귀와 지연 계산
- `recipes.html`: exec, read 바이트, CPU 스택, uprobe 실습
- `operations.html`: 관측 비용, 진단, 측정 기록
- `reference.html`: 명령·용어·과제·출처
- `assets/`: CSS, JavaScript, 검색 색인, favicon
- `examples/`: 6개 `.bt` 파일과 C 실습 코드
- `tools/build.py`: 콘텐츠 원본과 HTML·검색 색인 생성기
- `tools/check.py`: 정적 문서·링크·예제 일치 검증

## 수정

본문은 `tools/build.py`, 스타일은 `assets/style.css`, 상호작용은 `assets/app.js`를 수정한다. 이후 아래 명령으로 정적 페이지를 재생성하고 점검한다.

```sh
python3 tools/build.py
python3 tools/check.py
```

## 기술 범위

bpftrace 0.24 공식 문서 기준. Linux kernel 공식 문서와 bpftrace 공식 실습을 대조해 작성했다. 자료 확인일 2026-12-02. 최신 버전이라고 주장하지 않는다. 실제 프로브·필드·권한·BTF와 기능 지원은 실습 Linux에서 확인해야 한다. 이 작업 환경은 macOS이므로 BPF 스크립트의 Linux 실행은 검증하지 않았다. 웹 실험은 직접 만든 교육용 모형이며 실제 커널을 추적하지 않는다. 도해·출력 숫자는 실측 데이터가 아니다.

## 게시

사용자가 요청한 `kz-webhost` GitHub Pages에 별도 `bpftrace-study` 저장소로 게시한다. 사이트: https://kz-webhost.github.io/bpftrace-study/

공개 정적 교육 자료만 포함하며 개인 파일·토큰·로컬 환경 설정을 포함하지 않는다. 검색엔진 색인 요청은 `noindex,nofollow`로 제한한다. 이는 접근 제어가 아니며 사이트는 공개다.

## 확인한 내용

- 정적 검사: 11개 페이지, 내부 링크·앵커 316개, ID 중복, 다운로드 7개와 화면 코드의 일치, 검색 색인 범위, 전체 HTML의 `noindex,nofollow`.
- 기존 공식 자료 링크 10개: HTTP 200 확인. 새 장에는 Linux Uprobe tracer 공식 문서도 추가했습니다.
- 실제 Chrome UI: 한국어 검색, 프로브 로드 단계, PID 필터(6개 중 3개), 프로브 선택기, 집계 함수 전환(nginx 요청 합계 4,224 bytes), 지연 계산(2,000 μs → [1,024, 2,048)), 비용 계산(100만 × 1,000 ns = 1,000 ms/s), 오답·정답 해설, 읽음 표시와 새로고침 후 유지 확인.
- 데스크톱 및 Chrome 390×844 반응형 화면에서 레이아웃과 모바일 목차 전환 확인. 실제 휴대폰 기기·모든 브라우저에서 검증한 것은 아님.
- 배포 workflow에서 JavaScript 구문 검사와 정적 문서 검사를 다시 수행한다.
- 추가 장 검토: Chrome에서 새 페이지 레이아웃·검색·읽음 저장과 새로고침 후 유지 확인. 기존 숫자 기반 읽음 기록이 장 삽입 후에도 같은 문서를 가리키는지 Node에서 검증.
