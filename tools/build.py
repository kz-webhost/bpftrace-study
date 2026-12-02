#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a dependency-free Korean bpftrace handbook from authored content."""
from pathlib import Path
import html, re, json
ROOT = Path(__file__).resolve().parents[1]
chapters = [
 ('index','bpftrace 시작하기','실행 중인 리눅스에 질문을 건네는 법','입문','8분'),
 ('first-run','첫 번째 관측','설치 확인부터 내 프로세스 관측까지','입문','12분'),
 ('how-it-works','내부 동작 원리','짧은 스크립트가 커널에서 실행되기까지','입문 → 중급','15분'),
 ('language','문법 읽고 쓰기','언제, 어떤 조건으로, 무엇을 할 것인가','기초','15분'),
 ('probes','프로브 선택하기','질문에 맞는 관측 지점을 고르는 법','기초 → 중급','13분'),
 ('uprobe-kprobe','uprobe와 kprobe 이해하기','사용자 함수와 커널 함수에 관측 지점 붙이기','기초 → 중급','14분'),
 ('maps','맵과 데이터 집계','수많은 이벤트를 작은 답으로 바꾸기','중급','15분'),
 ('latency','지연 시간 분석','진입과 복귀를 연결해 시간을 측정하기','중급','18분'),
 ('recipes','문제별 실전 레시피','실제 질문을 관측 코드로 옮기기','중급','18분'),
 ('operations','운영과 문제 해결','측정의 비용과 결과의 한계를 이해하기','중급','12분'),
 ('reference','용어와 빠른 참고','명령, 학습 과제, 공식 자료 모아 보기','참고','10분'),
]
LANG='https://bpftrace.org/docs/release_024/language'
STDLIB='https://bpftrace.org/docs/release_024/stdlib'
CLI='https://bpftrace.org/docs/release_024/cli'
SOURCES={
'language':('bpftrace 0.24 언어 문서',LANG),
'stdlib':('bpftrace 0.24 표준 라이브러리',STDLIB),
'cli':('bpftrace 0.24 명령행 문서',CLI),
'core':('공식 실습: 핵심 언어 기능','https://bpftrace.org/hol/core-language'),
'syscalls':('공식 실습: 시스템 호출','https://bpftrace.org/hol/system-calls'),
'verifier':('Linux: eBPF verifier','https://docs.kernel.org/bpf/verifier.html'),
'btf':('Linux: BPF Type Format','https://docs.kernel.org/bpf/btf.html'),
'kprobes':('Linux: Kernel Probes','https://docs.kernel.org/trace/kprobes.html'),
'uprobes':('Linux: Uprobe tracer','https://docs.kernel.org/trace/uprobetracer.html'),
'ftrace':('Linux: ftrace','https://docs.kernel.org/trace/ftrace.html'),
'repo':('bpftrace 공식 저장소','https://github.com/bpftrace/bpftrace'),
'one':('공식 한 줄 예제 튜토리얼','https://bpftrace.org/tutorial-one-liners'),
}
def esc(s): return html.escape(str(s))
def code(text,title='bpftrace',download=None):
    text=text.strip('\n')
    tokens=re.compile(r'("(?:[^"\\]|\\.)*"|\x27[^\x27\n]*\x27|//[^\n]*|@[a-zA-Z_]*(?:\[[^\]\n]*\])?|\b(?:BEGIN|END|tracepoint|kprobe|kretprobe|uprobe|uretprobe|profile|interval|fentry|fexit|if|else|count|hist|lhist|sum|avg|stats|printf|print|delete|clear|exit|str|nsecs|pid|tid|comm|args|cpid)\b)')
    out='';last=0
    for m in tokens.finditer(text):
        out+=esc(text[last:m.start()]);t=m.group();cl='comment' if t.startswith('//') else 'string' if t[0] in ['"',"'"] else 'map' if t.startswith('@') else 'key'
        out+=f'<span class="tok-{cl}">{esc(t)}</span>';last=m.end()
    out+=esc(text[last:])
    if download: (ROOT/'examples'/download).write_text(text+'\n')
    return f'<div class="codebox"><div class="code-top"><span>{esc(title)}</span><button class="copy" type="button" aria-label="코드 복사">복사</button></div><pre><code>{out}</code></pre></div>'
def sec(id,title,body): return f'<section class="section" id="{id}"><h2>{title}</h2>{body}</section>'
def note(title,body,warning=False): return f'<aside class="{"notice" if warning else "takeaway"}"><strong>{title}</strong>{body}</aside>'
def table(headers,rows): return '<div class="table-wrap"><table><thead><tr>'+''.join(f'<th scope="col">{x}</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def visual(title,body,caption='',kind='개념도'):
    if body.lstrip().startswith('<svg'):
        body = '<div class="diagram-scroll" tabindex="0" role="region" aria-label="'+esc(title)+' 도해, 좁은 화면에서는 가로 스크롤">'+body+'</div><span class="diagram-hint">도해를 좌우로 움직여 전체를 볼 수 있습니다.</span>'
    return f'<figure class="visual"><div class="visual-head"><h3>{title}</h3><span class="sim-label">{kind}</span></div>{body}<figcaption>{caption}</figcaption></figure>'
def quiz(q,options,correct,explain):
    return f'<section class="quiz" aria-label="복습 문제" data-answer="{correct}" data-explain="{esc(explain)}"><h3>잠깐, 확인해 볼까요?</h3><p>{q}</p><div class="quiz-options">'+''.join(f'<button type="button" data-option="{i}">{x}</button>' for i,x in enumerate(options))+f'</div><p class="quiz-feedback" aria-live="polite"></p><noscript><p>정답: {options[correct]}<br>{explain}</p></noscript></section>'
def flow(nodes): return '<div class="flow">'+ '<span class="arrow" aria-hidden="true">→</span>'.join(f'<div class="node {c}"><strong>{a}</strong>{b}</div>' for a,b,c in nodes)+'</div>'
def bars(rows):return '<div class="bar-chart">'+''.join(f'<div class="bar-row {"tail" if i==len(rows)-1 else ""}"><span>{a}</span><div class="bar-track"><div class="bar-fill" style="width:{n}%"></div></div><span>{b}</span></div>' for i,(a,n,b) in enumerate(rows))+'</div>'
HERO='''<svg viewBox="0 0 460 410" role="img" aria-labelledby="hero-title hero-desc" xmlns="http://www.w3.org/2000/svg">
<title id="hero-title">실행 중인 시스템을 관측하는 bpftrace</title><desc id="hero-desc">사용자 공간의 앱이 read 호출을 하면 커널 프로브가 이벤트를 잡고 맵에 집계한다. bpftrace가 집계 결과를 읽어 터미널에 보여 준다.</desc>
<defs><marker id="arr" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6" fill="none" stroke="#8593ab"/></marker><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#d4ddec"/></pattern></defs>
<rect x="2" y="3" width="456" height="402" rx="12" fill="url(#dots)"/>
<text x="22" y="30" fill="#64748b" font-size="11">사용자 공간</text><rect x="23" y="49" width="161" height="62" rx="7" fill="white" stroke="#c8d3e4"/><text x="42" y="75" fill="#172943" font-size="14" font-weight="600">실행 중인 앱</text><text x="42" y="95" fill="#718198" font-size="11" font-family="monospace">read(fd, buf, 4096)</text>
<rect x="265" y="49" width="171" height="62" rx="7" fill="#4658c8"/><text x="285" y="75" fill="white" font-size="14" font-weight="600">bpftrace</text><text x="285" y="95" fill="#d0d8ff" font-size="11">질문을 작성하고 결과 읽기</text>
<path d="M3 144H457" stroke="#b6c6d9" stroke-dasharray="5 5"/><text x="22" y="166" fill="#177d76" font-size="11">커널 공간</text>
<path d="M104 111V202" fill="none" stroke="#8593ab" marker-end="url(#arr)"/><rect x="63" y="128" width="83" height="29" rx="14" fill="#fcf0ec"/><circle cx="78" cy="143" r="4" fill="#d65338"/><text x="90" y="147" font-size="11" fill="#b64b34">이벤트 발생</text>
<rect x="23" y="204" width="161" height="71" rx="7" fill="#e5f3f0" stroke="#add3c9"/><text x="42" y="231" fill="#177d76" font-size="14" font-weight="600">프로브 + eBPF</text><text x="42" y="253" fill="#476f6e" font-size="11">조건 확인 · 필요한 값 집계</text>
<path d="M184 240H260" fill="none" stroke="#8593ab" marker-end="url(#arr)"/><text x="211" y="226" fill="#64748b" font-size="10">기록</text>
<rect x="265" y="204" width="171" height="71" rx="7" fill="white" stroke="#add3c9"/><text x="284" y="230" fill="#172943" font-size="14" font-weight="600">BPF 맵</text><text x="284" y="253" fill="#177d76" font-size="12" font-family="monospace">@calls["app"] = 42</text>
<path d="M352 204V117" fill="none" stroke="#8593ab" marker-end="url(#arr)"/><rect x="329" y="144" width="45" height="22" fill="#f8fafc"/><text x="335" y="159" fill="#64748b" font-size="10">읽기</text>
<rect x="23" y="313" width="413" height="70" rx="7" fill="#192d49"/><circle cx="40" cy="330" r="3" fill="#d65338"/><circle cx="51" cy="330" r="3" fill="#c4a762"/><circle cx="62" cy="330" r="3" fill="#64a494"/><text x="42" y="358" fill="#c5d4eb" font-size="12" font-family="monospace">@calls[app]: 42</text><text x="282" y="358" fill="#9bb1cf" font-size="11">터미널에서 확인</text></svg>'''
P=[]
P.append(dict(hero=True,sections=[('what','bpftrace란?'),('questions','어떤 질문에 답할까?'),('route','학습 경로'),('boundaries','먼저 알아둘 것')],sources=['repo','core','cli'],body=
sec('what','코드를 바꾸지 않고, 실행을 들여다봅니다.', '''<p>웹 서버가 갑자기 느려졌습니다. CPU 사용률은 평소와 비슷하고, 애플리케이션 로그에는 오류가 없습니다. 이제 필요한 것은 “느리다”라는 사실보다 <strong>어느 동작에 시간이 걸리는지</strong>입니다.</p><p><strong>bpftrace는 리눅스의 실행 중인 동작을 관측하는 고수준 추적 도구이자 언어</strong>입니다. 시스템 호출, 커널 함수, 사용자 프로그램의 함수 같은 지점에 관측 코드를 연결합니다. 해당 이벤트가 발생하면 작은 eBPF 프로그램이 실행되어 횟수를 세거나, 시간을 재거나, 필요한 정보를 기록합니다.</p>'''+flow([('질문','어느 프로세스가 read를 많이 호출할까?',''),('관측','read 진입 이벤트에 작은 코드를 연결','coral'),('답','프로세스별 호출 횟수를 집계','teal')])+note('먼저 기억할 한 문장','bpftrace는 “어떤 일이 발생할 때, 조건이 맞으면, 이 값을 기록하라”를 짧은 코드로 표현합니다.'))+
sec('questions','수치에서 행동으로, 행동에서 원인으로', '''<h3>세 가지 단어를 먼저 알아두세요.</h3><dl class="explain-list"><div><dt>프로세스</dt><dd>실행 중인 프로그램입니다. 한 프로세스 안에서 여러 스레드가 일을 나눌 수 있습니다.</dd></div><div><dt>커널</dt><dd>CPU·메모리·파일·장치 같은 자원을 관리하는 운영체제의 핵심입니다. 일반 앱과 다른 권한 영역에서 실행됩니다.</dd></div><div><dt>시스템 호출</dt><dd>앱이 커널에 기능을 요청하는 통로입니다. read는 파일·소켓 등에서 데이터를 읽을 때 쓰는 요청입니다.</dd></div></dl>'''+table(['알고 싶은 것','관측할 데이터','해석할 때 주의할 점'],[
('파일을 누가 여는가?','openat 진입의 PID·파일 경로','진입은 시도입니다. 성공 여부는 복귀 값으로 봅니다.'),
('read는 얼마나 느린가?','동일 스레드의 진입·복귀 시간 차이','파일 읽기는 디스크 접근과 같지 않습니다. 캐시에서도 읽습니다.'),
('CPU에서 무엇을 하는가?','주기적인 호출 스택 샘플','샘플은 통계적 단서이며 모든 실행을 기록하지 않습니다.'),
('작은 쓰기가 너무 많은가?','write 호출의 요청 크기 분포','요청 바이트와 실제로 쓴 바이트를 구분합니다.')]))+
sec('route',f'{len(chapters)}개의 장, 하나의 관측 습관', '''<p>처음이라면 순서대로 읽으세요. 이미 eBPF를 접했다면 프로브 선택과 지연 분석부터 시작해도 좋습니다. 각 장에는 직접 조작하는 모형이나 개념도, 실행 예제, 복습 문제가 있습니다.</p><div class="lesson-list">'''+''.join(f'<a class="lesson-link" href="{slug}.html"><span class="lesson-num">{i:02}</span><div><h3>{title}</h3><p>{desc}</p></div></a>' for i,(slug,title,desc,_,_) in enumerate(chapters[1:],1))+ '</div>')+
sec('boundaries','eBPF와 bpftrace는 어떤 관계일까요?', '''<div class="diagram-grid"><div><span class="tag">eBPF</span><strong>실행 기술</strong><p>커널이 검증한 작은 프로그램을 특정 이벤트에 연결해 실행합니다. 추적 외에도 네트워크·보안 등 여러 분야에서 사용합니다.</p></div><div><span class="tag">bpftrace</span><strong>관측 언어와 도구</strong><p>추적에 필요한 의도를 짧게 쓰면 컴파일과 로드·연결·출력을 도와줍니다.</p></div><div><span class="tag">BPF map</span><strong>데이터 저장소</strong><p>이벤트를 넘어서 상태를 유지합니다. 호출 수와 시간 분포를 커널에서 집계할 수 있습니다.</p></div></div>'''+note('리눅스에서 실습하세요','이 문서는 브라우저에서 읽는 교재입니다. 웹의 실험은 교육용 모형이며 실제 커널을 추적하지 않습니다. 명령은 bpftrace 0.24 문서를 기준으로 작성했고, 설치된 버전과 커널에 따라 지원 기능이 다를 수 있습니다. macOS에서는 Linux 가상 머신 또는 별도 Linux 호스트가 필요합니다.'))+
quiz('“nginx가 read를 1,000번 호출했다”는 결과만으로 알 수 있는 것은?', ['디스크를 정확히 1,000번 읽었다.','관측 조건을 통과한 read 진입이 1,000번 있었다.','모든 read가 성공했다.'],1,'시스템 호출 횟수는 관측한 이벤트의 횟수입니다. 실제 I/O 여부나 성공은 별도 데이터가 필요합니다.')))

P.append(dict(sections=[('environment','실습 환경'),('hello','실행과 종료'),('discover','프로브 찾기'),('observe','내 프로세스 관측')],sources=['cli','syscalls','repo'],body=
sec('environment','실습할 리눅스부터 확인합니다', '''<p>처음에는 별도의 Linux 실습 환경에서 시작하는 편이 이해하기 쉽습니다. 일반 컨테이너는 호스트 커널을 공유하므로, 컨테이너 안에 패키지만 설치해도 추적이 가능해지는 것은 아닙니다. 커널 설정과 실행 권한이 함께 필요합니다.</p>'''+code('''# Debian / Ubuntu 예시: 저장소에 따라 버전이 다릅니다.
sudo apt update
sudo apt install bpftrace

uname -r
bpftrace --version
sudo bpftrace --info''','터미널')+note('버전보다 기능 지원을 확인하세요','<code>--info</code>는 현재 커널과 bpftrace 빌드가 지원하는 기능을 보여 줍니다. BTF, 프로브, helper 지원 여부를 확인하세요. 이 교재는 모든 예제를 특정 최소 커널 하나로 보장하지 않습니다.')+table(['환경','시작 방법'],[('일반 Linux 호스트','배포판 패키지 설치 후 --info 확인'),('macOS / Windows','추적을 허용하는 Linux VM 또는 원격 Linux 사용'),('WSL2','Linux 커널 설정과 BPF·tracefs 지원을 별도 확인'),('컨테이너','호스트 기능·권한·tracefs 접근을 함께 확인')]))+
sec('hello','가장 작은 프로그램을 실행합니다',code('''sudo bpftrace -e 'BEGIN { printf("Hello, tracing!\\n"); exit(); }' ''','터미널')+'''<p><code>-e</code>는 파일 대신 문자열을 프로그램으로 실행합니다. <code>BEGIN</code>은 시작 시 한 번 실행되고, <code>printf()</code>는 출력을 요청하며, <code>exit()</code>는 추적을 종료합니다. 이 예제는 실제 시스템 이벤트를 기다리지 않습니다.</p>'''+code('''sudo bpftrace -e 'tracepoint:raw_syscalls:sys_enter { @calls = count(); }'
# 다른 터미널에서 ls 같은 명령을 실행한 뒤 Ctrl-C로 종료합니다.''','터미널')+'''<div class="terminal" role="region" aria-label="교육용 출력 예시">Attached 1 probe
^C

@calls: 18402</div><p>두 번째 프로그램은 전체 시스템의 시스템 호출 진입을 셉니다. 종료 시 비어 있지 않은 맵이 기본 출력됩니다. 숫자는 관측 시간과 작업에 따라 바뀌며, 위 출력은 형식을 보여 주는 가상 예시입니다.</p>'''+flow([('시작','컴파일·검증·연결',''),('관측','이벤트마다 count()','teal'),('Ctrl-C','연결 해제·맵 출력','')]))+
sec('discover','프로브 이름과 인자를 먼저 확인합니다',code('''sudo bpftrace -l 'tracepoint:syscalls:sys_enter_openat'
sudo bpftrace -lv 'tracepoint:syscalls:sys_enter_openat' ''','터미널')+'''<p><code>-l</code>은 관측할 수 있는 프로브를 나열합니다. <code>-lv</code>는 인자 정보까지 보여 줍니다. 인터넷 예제의 필드 이름을 그대로 믿기보다, 실행할 시스템에서 <code>filename</code>, <code>dfd</code>, <code>flags</code> 같은 필드를 확인하는 습관을 들이세요.</p>'''+code('''sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat {
  printf("%d %-16s %s\\n", pid, comm, str(args.filename));
}' ''','터미널')+'''<p><code>str()</code>는 주소가 가리키는 문자열을 읽습니다. 원시 포인터 자체를 파일 이름처럼 출력하는 것과 다릅니다. <code>args.filename</code>은 0.24 문서의 표기입니다. 예전 자료에서는 <code>args-&gt;filename</code>도 볼 수 있으므로 설치 버전의 문법을 확인하세요.</p>''')+
sec('observe','이번에는 내가 실행한 명령만 봅니다',code('''sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat /pid == cpid/ {
  printf("%d %s\\n", pid, str(args.filename));
}' -c '/usr/bin/ls /tmp' ''','터미널')+'''<p><code>-c</code>로 자식 명령을 실행하고 <code>cpid</code>로 그 PID를 참조합니다. 여기서는 명시적 조건 <code>/pid == cpid/</code>로 범위를 좁힙니다. 자식의 또 다른 자손까지 자동으로 선택하는 조건은 아닙니다. 명령이 종료되면 bpftrace도 종료됩니다.</p>'''+note('실습에서 실행할 명령을 확인하세요','<code>sudo bpftrace -c</code>의 자식 명령은 bpftrace와 같은 권한으로 실행됩니다. 여기서는 단순한 <code>ls</code>만 사용합니다. 일반 애플리케이션을 평소 사용자 권한으로 실행한 뒤 PID를 지정하는 방식도 사용할 수 있습니다.',True)+'''<h3>이 장을 마쳤다면</h3><ol><li><code>BEGIN</code> 프로그램이 바로 끝나는지 확인합니다.</li><li>프로브 목록에서 <code>openat</code>를 찾습니다.</li><li>한 번 관측한 파일 경로가 왜 나왔는지 설명해 봅니다. 동적 로더가 라이브러리를 열 수도 있습니다.</li></ol>''')+
quiz('실행할 시스템에서 tracepoint의 인자를 확인하는 명령은?', ['bpftrace --version','sudo bpftrace -lv \'tracepoint:syscalls:sys_enter_openat\'','uname -r'],1,'-l은 프로브 목록, -lv는 상세 인자 정보까지 보여 줍니다. 버전 확인만으로 인자 구성을 알 수는 없습니다.')))

P.append(dict(sections=[('lifecycle','로드까지의 흐름'),('event','이벤트가 발생하면'),('data-path','데이터가 돌아오는 길'),('safety','검증과 타입 정보')],sources=['cli','verifier','btf'],body=
sec('lifecycle','스크립트가 매번 해석되는 것은 아닙니다', '''<p>bpftrace는 이벤트가 발생할 때마다 문자열 스크립트를 읽는 인터프리터가 아닙니다. 시작할 때 코드를 분석하고 LLVM을 통해 eBPF 바이트코드로 컴파일합니다. 이후 커널에 로드하고 관측 지점에 연결합니다.</p>'''+visual('한 단계씩 따라가는 로드 과정','''<div class="pipeline" id="pipeline"><button class="active" type="button" data-step="0" aria-pressed="true"><span>01</span>분석</button><button type="button" data-step="1" aria-pressed="false"><span>02</span>컴파일</button><button type="button" data-step="2" aria-pressed="false"><span>03</span>검증·로드</button><button type="button" data-step="3" aria-pressed="false"><span>04</span>연결</button><button type="button" data-step="4" aria-pressed="false"><span>05</span>관측</button></div><div class="step-description" id="pipeline-description" aria-live="polite"><strong>분석: 무슨 의도로 쓴 코드인가?</strong>문법, 타입, 프로브 인자를 확인하고 내부 표현으로 바꿉니다. 존재하지 않는 필드나 맞지 않는 타입은 여기서 오류가 날 수 있습니다.</div><div class="controls"><button class="button small secondary" id="pipeline-next" type="button">다음 단계 보기</button></div>''','버튼으로 단계별 설명을 바꿔 보세요. 프로브 종류와 커널에 따라 실제 연결 방식은 다릅니다.','직접 조작')+note('사용자 공간과 커널 공간을 나누어 생각하세요','bpftrace 프로세스는 사용자 공간에 남아 있습니다. 연결된 이벤트의 처리 코드는 커널의 eBPF 실행 경로에서 동작합니다. 지원되는 환경에서는 JIT가 eBPF를 기계어로 변환하며, JIT 사용 여부와 구현은 환경에 달려 있습니다.'))+
sec('event','read 한 번이 일어났을 때',visual('관측 코드는 이벤트의 실행 경로에 있습니다',flow([('앱의 read()','시스템 호출 진입',''),('tracepoint','연결된 BPF 코드 실행','coral'),('조건·집계','pid 비교 → 맵 갱신','teal'),('원래 실행','호출의 처리를 계속','')]),'단순화한 동기 실행 흐름입니다. 모든 커널 동작이 이 네 단계로만 이루어진다는 의미는 아닙니다.')+'''<p>조건이 거짓이면 액션을 건너뜁니다. 하지만 그 조건을 검사하기 위한 이벤트 처리 비용까지 사라지는 것은 아닙니다. 조건이 참이면 <code>count()</code> 같은 집계가 수행되고 원래 실행이 이어집니다.</p><p>이 점이 성능과 연결됩니다. 초당 수백만 번 호출되는 지점에서 큰 문자열을 읽거나 스택을 수집하면 작은 작업도 누적됩니다. 관측 코드는 짧게 유지하고, 질문에 필요한 데이터만 수집하는 것이 좋습니다.</p>''')+
sec('data-path','집계와 이벤트 출력은 길이 다릅니다', '''<div class="two-col"><div><h3>맵에 집계하기</h3>'''+code('@calls[comm] = count();','커널의 액션')+'''<p>커널의 맵에서 횟수를 누적합니다. 사용자 공간은 집계 결과를 읽습니다. 모든 이벤트의 상세 내용을 각각 전송할 필요가 없습니다.</p></div><div><h3>한 줄씩 출력하기</h3>'''+code('printf("%d %s\\n", pid, comm);','커널의 액션')+'''<p>필요한 값을 출력 이벤트로 전달하고, 사용자 공간이 실제 문자열을 포맷해 터미널에 씁니다. <code>printf()</code>는 비동기 작업입니다.</p></div></div>'''+visual('두 개의 데이터 경로', '''<svg viewBox="0 0 720 205" role="img" aria-label="BPF 프로그램의 집계는 맵을 통해, printf 이벤트는 버퍼를 통해 사용자 공간으로 전달된다"><rect x="5" y="15" width="710" height="72" rx="5" fill="#e5f3f0"/><rect x="5" y="114" width="710" height="72" rx="5" fill="#eef0ff"/><text x="22" y="40" font-size="12" fill="#177d76">커널</text><text x="22" y="140" font-size="12" fill="#4658c8">사용자</text><text x="125" y="59" font-size="14" fill="#172943">집계 → BPF 맵</text><text x="432" y="59" font-size="14" fill="#172943">printf → 이벤트 버퍼</text><path d="M208 70v57m0 0l-5-8m5 8l5-8M520 70v57m0 0l-5-8m5 8l5-8" fill="none" stroke="#72839d"/><text x="125" y="158" font-size="14" fill="#172943">맵 읽기 → 요약 출력</text><text x="432" y="158" font-size="14" fill="#172943">이벤트 소비 → 텍스트 출력</text></svg>''','버퍼의 구체적 구현은 버전과 설정에 따라 다릅니다. 넘치는 이벤트와 느린 소비자는 출력 유실을 일으킬 수 있습니다.')+note('화면에 늦게 보였다고 이벤트가 늦게 일어난 것은 아닙니다','비동기 출력은 실제 사건 시각과 화면 표시 시각이 다를 수 있습니다. 여러 CPU의 출력 순서를 전체 시스템의 엄밀한 실행 순서로 해석하지 마세요.'))+
sec('safety','verifier와 BTF의 역할은 다릅니다',table(['구성 요소','하는 일','보장하지 않는 것'],[('verifier','커널에 로드할 BPF 코드의 메모리 접근·타입·실행 경로 등을 검사','분석의 정확성, 측정의 저비용, 모든 커널 버그의 부재'),('BTF','구조체와 함수 시그니처 같은 타입 메타데이터를 제공','모든 함수의 추적 가능성이나 커널 버전 간 의미 동일성'),('JIT','지원 환경에서 BPF 명령을 기계어로 변환','관측 비용 0')])+'''<p>타입 정보가 있으면 bpftrace는 커널 자료구조나 함수 인자를 더 잘 이해할 수 있습니다. 예를 들어 <code>fentry</code> 계열의 타입 있는 인자 접근에는 BTF와 관련 기능 지원이 필요합니다. BTF가 없다고 모든 tracepoint 관측이 불가능해지는 것은 아닙니다.</p>''')+
quiz('printf()가 호출될 때 실제 터미널 문자열을 출력하는 주체는?', ['커널의 BPF 프로그램이 터미널에 직접 쓴다.','사용자 공간의 bpftrace가 전달받은 출력 이벤트를 처리한다.','관측 중인 애플리케이션이 출력한다.'],1,'BPF 코드는 출력에 필요한 이벤트를 전달합니다. 사용자 공간의 bpftrace가 이를 소비하고 출력하므로 버퍼와 소비 속도를 고려해야 합니다.')))

P.append(dict(sections=[('anatomy','세 부분으로 읽기'),('filter','조건 실험'),('variables','변수와 내장 값'),('types','문자열과 타입')],sources=['language','core','stdlib'],body=
sec('anatomy','언제 / 어떤 조건으로 / 무엇을',code('''tracepoint:syscalls:sys_enter_openat
/pid == 4242/
{
  @opens[comm] = count();
}''','open-count.bt')+'''<div class="syntax-parts"><div class="syntax-part"><strong>probe</strong><p>openat에 진입했을 때 실행합니다. 이벤트를 선택합니다.</p></div><div class="syntax-part"><strong>/predicate/</strong><p>PID가 4242일 때만 액션을 실행합니다. 생략하면 모든 대상 이벤트를 처리합니다.</p></div><div class="syntax-part"><strong>{ action }</strong><p>comm을 키로 호출 수를 누적합니다. 명령문은 세미콜론으로 끝냅니다.</p></div></div><p>Python처럼 위에서 아래로 한 번만 읽는 프로그램으로 생각하면 헷갈립니다. 각 블록은 자기 이벤트가 발생할 때 실행됩니다. 여러 프로브를 쉼표로 묶어 같은 액션을 연결할 수도 있습니다.</p>''')+
sec('filter','필터가 어떤 이벤트를 남길까요?',visual('같은 이벤트 흐름, 다른 조건', '''<div class="controls"><label for="event-filter">조건</label><select id="event-filter"><option value="all">조건 없음</option><option value="pid">/pid == 4242/</option><option value="comm">/comm == "nginx"/</option></select></div><div class="event-stream" id="event-stream"></div><div class="sim-output" id="filter-output" aria-live="polite">JavaScript를 켜면 가상 이벤트 6개의 필터 결과를 볼 수 있습니다.</div>''','입력 이벤트는 고정된 교육용 데이터입니다. comm은 짧은 스레드 이름이며, 전체 명령행이나 유일한 프로세스 식별자가 아닙니다.','직접 조작')+'''<p><code>pid</code>는 프로세스 식별자(TGID), <code>tid</code>는 개별 스레드 식별자입니다. 한 프로세스의 여러 스레드는 같은 <code>pid</code>를 가지면서 서로 다른 <code>tid</code>를 가질 수 있습니다. 네임스페이스 안에서 보는 PID와 호스트에서 관측되는 값의 차이에도 주의하세요.</p>''')+
sec('variables','임시 값과 공유 상태를 구분합니다',code('''tracepoint:syscalls:sys_enter_write
/pid == 4242/
{
  $requested = args.count;
  @bytes = sum($requested);
  @calls[tid] = count();
}''','문법 예제')+table(['표현','역할','유효 범위'],[('<code>$requested</code>','임시 계산을 위한 지역 변수','이번 액션 실행 안. 다음 이벤트까지 저장되지 않음'),('<code>@bytes</code>','이름 있는 맵','이벤트 사이에 상태 유지. 여러 CPU·프로브에서 사용 가능'),('<code>@calls[tid]</code>','스레드별 키가 있는 맵','키마다 별도 값. 키 개수도 자원 사용에 영향'),('<code>args.count</code>','현재 프로브의 인자','프로브별로 구조가 다름. -lv로 확인')])+note('맵은 자동으로 원자적 연산을 보장하는 변수가 아닙니다','호출 수는 <code>@calls = count()</code>로 집계하세요. 공유 값에 대한 <code>@calls++</code>는 여러 CPU가 동시에 갱신하면 업데이트를 잃을 수 있습니다.'))+
sec('types','주소, 문자열, 숫자를 구분하세요', '''<p>프로브의 인자가 문자열을 가리키는 주소라면 <code>str(args.filename)</code>처럼 읽어야 합니다. 포인터와 문자열은 다른 타입입니다. 읽기 길이 제한이나 잘못된 주소 때문에 문자열이 잘리거나 읽기에 실패할 수도 있습니다.</p>'''+code('''tracepoint:syscalls:sys_enter_openat {
  printf("pid=%d comm=%s path=%s\\n",
         pid, comm, str(args.filename));
}''','출력 형식')+'''<p>맵의 키와 값은 일관된 타입을 가져야 합니다. 같은 <code>@value</code>에 처음에는 문자열, 다음에는 숫자를 넣을 수 없습니다. 또한 <code>hist()</code>와 <code>count()</code>의 집계 타입을 같은 맵 값에 섞지 않습니다.</p>'''+table(['자주 보는 내장 값','의미'],[('<code>pid / tid</code>','현재 프로세스 / 스레드 ID'),('<code>comm</code>','현재 스레드의 짧은 이름'),('<code>cpu</code>','이벤트를 처리하는 CPU 번호'),('<code>nsecs</code>','시간 간격 측정에 쓰는 나노초 시간 값'),('<code>retval</code>','지원되는 함수 복귀 프로브의 반환 값. syscall tracepoint에서는 보통 args.ret 사용'),('<code>probe</code>','현재 실행된 프로브의 이름')]))+
quiz('서로 다른 두 이벤트 사이에 시작 시각을 보관하려면?', ['$start만 사용한다.','@start[tid] 같은 맵에 보관한다.','printf()의 출력 문자열에 보관한다.'],1,'$ 변수는 이번 액션 실행의 임시 값입니다. 진입 이벤트에서 저장한 값을 복귀 이벤트에서 쓰려면 맵과 적절한 키가 필요합니다.')))

P.append(dict(sections=[('map','관측 지점의 지도'),('choose','프로브 선택 실험'),('compare','종류별 차이'),('inspect','발견부터 연결까지')],sources=['language','kprobes','btf'],body=
sec('map','어디에 질문을 걸 것인가', '''<p><strong>프로브(probe)</strong>는 “언제 코드를 실행할지”를 정하는 관측 지점입니다. 시스템 호출 경계, 커널 내부 함수, 앱 함수, 타이머는 서로 다른 질문에 답합니다. 도구가 지원하는 프로브라도 현재 시스템에 해당 지점이 존재하는지는 별개입니다.</p>'''+visual('애플리케이션에서 커널까지', '''<svg viewBox="0 0 730 300" role="img" aria-label="사용자 공간의 앱과 라이브러리는 uprobe와 USDT, 시스템 호출 경계는 tracepoint, 커널 함수는 kprobe와 fentry로 관측한다"><rect x="10" y="10" width="710" height="115" rx="6" fill="#eef0ff"/><rect x="10" y="158" width="710" height="130" rx="6" fill="#e5f3f0"/><text x="28" y="37" fill="#4658c8" font-size="12">사용자 공간</text><text x="28" y="184" fill="#177d76" font-size="12">커널 공간</text><rect x="175" y="39" width="210" height="58" rx="5" fill="white" stroke="#c4caed"/><text x="196" y="74" fill="#172943" font-size="14">앱 / 라이브러리 함수</text><text x="440" y="60" fill="#4658c8" font-size="13">uprobe / uretprobe</text><text x="440" y="83" fill="#57677e" font-size="12">USDT: 앱이 정의한 의미 있는 이벤트</text><path d="M280 98v93" stroke="#8293aa"/><circle cx="280" cy="141" r="6" fill="#d65338"/><path d="M294 141h130" stroke="#d65338" stroke-dasharray="4 4"/><text x="440" y="146" fill="#d65338" font-size="13">tracepoint: 시스템 호출 등</text><rect x="175" y="193" width="210" height="65" rx="5" fill="white" stroke="#add3c9"/><text x="196" y="231" fill="#172943" font-size="14">커널 내부 함수</text><text x="440" y="217" fill="#177d76" font-size="13">kprobe / kretprobe</text><text x="440" y="242" fill="#177d76" font-size="13">fentry / fexit (BTF 기반)</text></svg>''','tracepoint는 시스템 호출 이외에 스케줄러·블록·네트워크 등 여러 서브시스템에도 있습니다. 위치는 이해를 돕기 위한 개념적 배치입니다.'))+
sec('choose','질문을 고르면 출발점을 제안합니다',visual('프로브 선택기', '''<div class="controls"><label for="probe-question">나의 질문</label><select id="probe-question"><option value="open">어떤 파일을 열려고 할까?</option><option value="kernel">커널의 특정 함수가 호출될까?</option><option value="user">내 앱의 특정 함수가 실행될까?</option><option value="cpu">CPU에서 어떤 스택이 자주 보일까?</option><option value="timer">5초마다 요약을 출력하고 싶다</option></select></div><div class="step-description" id="probe-answer" aria-live="polite"><strong>tracepoint부터 확인하세요.</strong>시스템 호출의 명명된 진입 이벤트를 찾고 -lv로 인자를 확인합니다.</div><div class="sim-output" id="probe-command">sudo bpftrace -lv 'tracepoint:syscalls:sys_enter_openat'</div>''','추천은 시작점입니다. 커널·아키텍처·프로그램 빌드 방식에 따라 다른 지점을 선택해야 할 수 있습니다.','직접 조작'))+
sec('compare','편의성보다 관측 의미를 먼저 비교합니다','<p>함수 관측이 처음이라면 <a href="uprobe-kprobe.html">uprobe와 kprobe 이해하기</a>에서 두 이름의 뜻과 진입·복귀 예제를 먼저 읽어 보세요.</p>'+table(['종류','예시·인자','선택 기준과 제약'],[
('tracepoint','<code>tracepoint:syscalls:sys_enter_read</code><br><code>args.fd</code> 등','명명된 이벤트. 내부 함수명보다 대체로 유지되기 쉽지만, 존재 여부·필드를 현장에서 확인'),
('kprobe / kretprobe','<code>kprobe:vfs_read</code><br><code>arg0</code> / <code>retval</code>','커널 함수 진입·복귀. 함수명·인자·추적 가능 지점이 커널에 의존'),
('fentry / fexit','<code>fentry:vfs_read</code><br>타입이 있는 <code>args</code>','BTF와 커널·bpftrace 지원 필요. 구버전 문서의 kfunc/kretfunc 명칭과 차이 확인'),
('uprobe / uretprobe','<code>uprobe:/path/app:work</code>','사용자 함수. 실제 바이너리 경로, 심볼, 인라이닝, 호출 규약의 영향'),
('USDT','<code>usdt:/path/app:provider:name</code>','앱에 미리 정의된 의미 있는 추적 지점. 해당 마커가 있어야 함'),
('profile','<code>profile:hz:49</code>','주기적 스택 샘플. CPU별 타이머 샘플링이므로 결과는 통계적 해석'),
('interval','<code>interval:s:5</code>','주기적인 요약·종료. profile과 달리 한 주기에 한 CPU에서 실행')]))+
sec('inspect','와일드카드는 목록에서 먼저 사용하세요',code('''sudo bpftrace -l 'tracepoint:sched:*'
sudo bpftrace -l 'kprobe:*vfs*read*'
sudo bpftrace -lv 'fentry:vfs_read'
sudo bpftrace -l 'uprobe:/usr/bin/bash:*read*' ''','프로브 탐색')+'''<p>처음부터 광범위한 와일드카드를 액션에 연결하면 많은 프로브가 붙거나, 서로 다른 인자 타입 때문에 컴파일이 실패할 수 있습니다. 목록을 보고 하나를 고른 뒤 넓혀 가세요. 사용자 함수의 <code>arg0</code>는 항상 소스 코드의 첫 인자와 단순히 일치한다고 가정하지 마세요. ABI, C++ 심볼, 최적화가 해석을 바꿀 수 있습니다.</p>'''+note('관측 지점의 이름이 측정 대상을 정의합니다','<code>vfs_read</code>의 시간과 블록 장치 요청의 시간은 다른 값입니다. “디스크가 느리다”를 확인하려면 파일시스템·캐시·블록 계층 사이에서 어떤 경계를 재는지 먼저 정해야 합니다.'))+
quiz('이미 존재하는 앱의 함수가 인라이닝되어 독립 심볼이 없을 때, 함수명만으로 uprobe를 붙이면?', ['항상 자동으로 원래 함수를 복원한다.','연결이 안 되거나 기대한 범위를 관측하지 못할 수 있다.','tracepoint로 자동 변환된다.'],1,'uprobe는 실제 바이너리의 관측 가능한 위치에 의존합니다. 심볼과 빌드 최적화, 정확한 바이너리 경로를 확인해야 합니다.')))

P.append(dict(sections=[('tracepoint-vs-function','tracepoint와 일반 함수'),('meaning','두 이름의 뜻'),('mechanism','관측이 실행되는 방식'),('entry-return','진입과 복귀'),('kernel-example','kprobe 실습'),('user-example','uprobe 실습'),('pitfalls','선택 기준과 함정')],sources=['language','kprobes','uprobes','ftrace','cli','stdlib'],body=
sec('tracepoint-vs-function','tracepoint가 없는 일반 함수에도 붙일 수 있나요?', '''<p><strong>네. bpftrace는 미리 정의된 tracepoint와 일반 함수에 모두 연결할 수 있습니다.</strong> 코드 앞의 <code>tracepoint:</code>는 필수 접두사가 아니라 관측 방식을 고르는 이름입니다.</p>'''+table(['시작 표기','관측 대상','미리 정의된 tracepoint 필요 여부'],[
('<code>tracepoint:</code>','커널 소스에 정의되어 빌드된 이벤트','필요'),
('<code>kprobe:</code>','일반 커널 함수','불필요. 추적 가능한 실행 지점이 있어야 함'),
('<code>uprobe:</code>','앱·공유 라이브러리의 사용자 함수','불필요. 해당 바이너리의 실행 지점을 찾아야 함'),
('<code>fentry:</code>','지원되는 커널 함수의 진입점','불필요. BTF와 커널·bpftrace 등의 지원 필요')])+code('''// 커널에 미리 정의된 read 시스템 호출 진입 이벤트
tracepoint:syscalls:sys_enter_read {
  @sys_read = count();
}

// 별도의 tracepoint 마커가 없어도 커널 함수 진입에 연결
kprobe:vfs_read {
  @vfs_read = count();
}''','서로 다른 두 관측 지점')+'''<p>첫 액션은 미리 정의된 시스템 호출 이벤트를, 둘째 액션은 <code>vfs_read()</code> 함수의 진입을 셉니다. 두 수치는 관측 범위가 다르므로 같다고 가정하지 마세요. kprobe를 쓰기 위해 해당 함수 안에 tracepoint를 새로 넣거나 커널을 다시 빌드할 필요는 없습니다. 다만 현재 커널에서 그 함수가 추적 가능해야 합니다.</p>'''+note('tracepoint와 ftrace는 구분해서 부릅니다','<strong>tracepoint</strong>는 미리 정의한 이벤트 지점이고, <strong>ftrace</strong>는 함수 추적·이벤트 추적 등을 제공하는 커널 추적 프레임워크입니다. “ftrace point를 넣어 둔 곳”이 소스에 심어 둔 이벤트를 뜻한다면 여기서는 tracepoint에 해당합니다. ftrace의 함수 추적은 컴파일러가 넣는 함수 진입 계측도 활용하므로, 모든 함수에 개발자가 이벤트 마커를 직접 적는 방식과는 구분됩니다.')+'''<h3>문서 앞부분에 tracepoint 예제가 많은 이유</h3><p>명명된 이벤트와 제공되는 필드를 사용하므로 커널 내부 함수명에 덜 의존하고 입문자가 관측 의미를 파악하기 쉽습니다. 일반 함수가 궁금하면 커널에는 kprobe 또는 지원되는 fentry를, 앱에는 uprobe를 선택하세요. 인라이닝으로 독립 함수가 사라졌거나 추적 금지 지점인 경우에는 연결이 제한될 수 있습니다.</p>'''+code('''# 미리 정의된 이벤트와 추적 가능한 함수를 각각 확인합니다.
sudo bpftrace -lv 'tracepoint:syscalls:sys_enter_read'
sudo bpftrace -l 'kprobe:vfs_read'
sudo bpftrace -lv 'fentry:vfs_read'
sudo bpftrace -l 'uprobe:/tmp/bt-demo:work' ''','연결 전 탐색')+'''<p>마지막 명령은 아래 uprobe 실습에서 <code>/tmp/bt-demo</code>를 빌드한 뒤 사용합니다. 각 프로브의 존재 여부와 기능 지원은 실행할 Linux에서 확인하세요.</p>''')+
sec('meaning','u는 user, k는 kernel을 뜻합니다', '''<p><strong>uprobe(user-space probe)</strong>는 실행 파일이나 공유 라이브러리의 사용자 공간 코드를 관측하는 지점입니다. “내 앱의 <code>work()</code>가 호출되는가?”에 답할 때 씁니다. <strong>kprobe(kernel probe)</strong>는 커널 코드를 관측하는 지점입니다. “커널의 <code>vfs_read()</code>가 호출되는가?”에 답할 때 씁니다.</p><p>여기서 probe는 로그를 남길 <strong>관측 지점</strong>입니다. 지정한 지점이 실행될 때 연결한 액션이 실행됩니다. 이 장에서는 가장 흔한 사용법인 함수 진입을 중심으로 설명합니다.</p>'''+table(['비교','uprobe','kprobe'],[
('관측 대상','앱·공유 라이브러리의 사용자 공간 코드','커널·커널 모듈의 코드'),
('함수 진입 표기','<code>uprobe:/tmp/bt-demo:work</code>','<code>kprobe:vfs_read</code>'),
('함수 복귀 표기','<code>uretprobe:/tmp/bt-demo:work</code>','<code>kretprobe:vfs_read</code>'),
('찾는 데 필요한 것','실제 실행 파일 / 라이브러리와 심볼','현재 커널에서 추적 가능한 함수'),
('영향받는 변화','앱 빌드·심볼·인라이닝·호출 규약','커널 버전·설정·인라이닝·함수 변경')])+note('사용자 공간은 관측 대상의 위치입니다','uprobe로 연결한 bpftrace의 eBPF 관측 코드는 커널에서 실행됩니다. “uprobe는 일반 사용자 권한으로 실행하는 bpftrace”라는 뜻이 아닙니다. 권한·커널 지원은 <a href="first-run.html#environment">실습 환경</a>에서 확인하세요.'))+
sec('mechanism','소스에 로그를 추가하는 대신 실행 지점에 연결합니다', '''<p>두 방식은 <strong>동적 계측</strong>입니다. 이미 빌드된 프로그램이나 실행 중인 커널의 관측 가능한 위치에 나중에 연결할 수 있습니다. 관측을 위해 소스에 로그를 넣고 다시 빌드하는 것이 필수는 아닙니다. 다만 모든 소스 함수가 빌드 결과에 독립된 함수로 남는 것은 아닙니다.</p>'''+visual('관측 대상은 달라도 액션의 역할은 같습니다',flow([('실행 지점','사용자 함수: uprobe<br>커널 함수: kprobe','coral'),('커널의 관측 코드','조건을 검사하고<br>호출 수·시각 등을 기록','teal'),('bpftrace','맵을 읽거나<br>출력 이벤트를 처리','')]),'uprobe는 사용자 코드의 실행을 계기로 커널의 관측 경로에 들어옵니다. 전체 로드 과정은 내부 동작 원리 장에서 설명합니다.')+'''<p>기본 원리를 설명하면, kprobe는 대상 명령에 브레이크포인트를 두고 그 지점에 도달했을 때 처리기를 실행한 뒤 원래 실행을 이어 갑니다. 실제 연결 방식과 최적화는 아키텍처·커널에 따라 달라집니다. uprobe는 실행 파일이나 라이브러리의 <strong>파일 내 위치</strong>를 대상으로 하며, bpftrace가 함수 심볼을 해당 위치로 해석해 줍니다. 디스크의 실행 파일을 소스 수준에서 수정하는 작업과는 다릅니다.</p><p>이것은 디버거처럼 사용자가 계속 버튼을 누를 때까지 멈추는 방식이 아닙니다. 대신 이벤트마다 관측 비용이 생깁니다. 호출이 잦은 지점에서는 필요한 값만 집계하고 관측 시간을 제한하세요.</p>''')+
sec('entry-return','진입에서는 인자를, 복귀에서는 반환 값을 봅니다',table(['시점','사용자 함수','커널 함수','주로 읽는 값'],[
('함수 진입','<code>uprobe</code>','<code>kprobe</code>','<code>arg0</code>, <code>arg1</code> … 입력 인자'),
('함수 복귀','<code>uretprobe</code>','<code>kretprobe</code>','<code>retval</code>: 반환 값')])+'''<p><code>arg0</code>는 호출 규약에 따라 레지스터로 전달된 첫 인자입니다. 정수·포인터의 실제 타입은 함수 선언을 확인해 해석합니다. 문자열 포인터라면 <code>str(arg0)</code>처럼 메모리를 읽어야 문자열이 됩니다. C++의 숨은 인자나 부동소수점 인자는 소스의 인자 순서와 단순히 대응하지 않을 수 있습니다. DWARF 정보가 있는 uprobe에서는 타입이 있는 <code>args</code>도 사용할 수 있습니다.</p><p>복귀 시점의 레지스터에 진입 인자가 그대로 남아 있다고 가정하면 안 됩니다. 입력 값이나 시작 시각이 나중에도 필요하면 진입에서 맵에 저장합니다. <code>retval</code>도 함수의 실제 반환 타입에 맞춰 해석하고, <code>void</code> 함수에서는 의미 있는 반환 값을 기대하지 마세요.</p>'''+visual('함수 한 번의 경과 시간',flow([('진입','@start[tid] = nsecs','coral'),('함수 실행','CPU 실행 + 대기',''),('복귀','nsecs - @start[tid]','teal')]),'같은 스레드의 진입과 복귀를 연결하는 기본 모형입니다. 재귀·중첩 호출에는 깊이까지 구분하는 키가 필요합니다.')+'''<p>스레드별로 시작 시각을 저장하면 서로 다른 스레드의 호출을 구분할 수 있습니다. 같은 스레드에서 같은 함수가 재귀 호출되면 <code>@start[tid]</code> 하나는 덮어써집니다. 자세한 짝짓기와 정리는 <a href="latency.html#pair">지연 시간 분석</a>에서 이어집니다.</p>''')+
sec('kernel-example','kprobe: 커널 함수 호출 수를 세어 봅니다', '''<p>Linux 터미널에서 먼저 대상이 존재하는지 확인합니다. 아래 예제는 커널의 VFS 읽기 경로에 있는 <code>vfs_read</code>를 사용합니다. 목록에 없다면 이 함수가 모든 커널에서 제공된다고 가정하지 말고, 해당 시스템의 프로브 목록을 확인하세요.</p>'''+code('''sudo bpftrace -l 'kprobe:vfs_read'

sudo bpftrace -e '
kprobe:vfs_read { @calls[comm] = count(); }
interval:s:5 { exit(); }
' ''','Linux 터미널 · 5초 관측')+'''<p>프로브가 연결된 뒤 다른 터미널에서 <code>cat /etc/hostname</code>처럼 파일을 읽어 보세요. 종료 시 <code>@calls</code>에 스레드 이름별 관측 횟수가 출력됩니다. 결과에는 같은 시간에 실행된 다른 프로세스도 포함될 수 있고, 같은 이름은 하나로 합쳐집니다.</p>'''+note('vfs_read 호출 수는 디스크 접근 횟수가 아닙니다','이 함수의 진입을 세는 것이므로 읽기 성공 여부·반환 바이트·실제 장치 I/O는 알 수 없습니다. 캐시에서 읽었을 수도 있고, 다른 읽기 경로는 빠질 수 있습니다. 시스템 호출 경계가 질문이라면 <code>tracepoint:syscalls:sys_enter_read</code>도 비교하세요.'))+
sec('user-example','uprobe: 내 앱의 work() 호출을 세어 봅니다', '''<p>교재에 포함된 <a href="examples/bt-demo.c" download>C 실습 코드</a>를 사용합니다. <code>work(void)</code>는 약 10 ms 대기를 요청하며 반복 호출됩니다. 이 함수는 인자와 반환 값이 없으므로 여기서는 호출 횟수만 셉니다.</p>'''+code('''# 저장소 루트에서 빌드하고 이 터미널에서 실행합니다.
cc -O0 -g -fno-omit-frame-pointer -o /tmp/bt-demo examples/bt-demo.c
/tmp/bt-demo''','Linux 터미널 A')+code('''# 별도 터미널에서 실행 중인 bt-demo의 PID를 확인합니다.
pgrep -x bt-demo
sudo bpftrace -l 'uprobe:/tmp/bt-demo:work'

# 4242는 예시입니다. 위에서 확인한 대상 PID로 바꾸세요.
sudo bpftrace -e '
uprobe:/tmp/bt-demo:work /pid == 4242/ {
  @calls = count();
}
interval:s:5 { exit(); }
' ''','Linux 터미널 B · 5초 관측')+'''<p><code>uprobe</code>는 종류, <code>/tmp/bt-demo</code>는 바이너리 경로, <code>work</code>는 함수 심볼입니다. <code>/pid == 4242/</code>는 실행한 프로세스만 집계하는 조건입니다. 경로만 지정하면 같은 바이너리를 실행하는 여러 프로세스가 대상이 될 수 있으므로, 파일 선택과 프로세스 선택을 구분하세요.</p><p>5초 뒤 집계 결과를 확인하고 터미널 A에서 <code>Ctrl-C</code>로 앱을 종료합니다. 정확한 횟수는 실행 환경과 연결 시점에 따라 달라집니다. 진입과 복귀 사이의 시간을 재는 완성 예제는 <a href="recipes.html#uprobe">앱 함수 지연 레시피</a>에 있습니다.</p>''')+
sec('pitfalls','같은 이름보다 같은 의미를 찾으세요', '''<p>사용자 공간의 <code>read()</code> 래퍼에 붙인 uprobe와 커널의 <code>vfs_read()</code>에 붙인 kprobe는 다른 지점을 봅니다. 라이브러리를 거치지 않는 직접 시스템 호출은 래퍼에서 보이지 않을 수 있습니다. 함수 이름이 비슷해도 호출 횟수와 측정 구간이 같다고 가정하지 마세요.</p>'''+table(['상황','확인할 것'],[
('uprobe의 심볼이 안 보임','실행 중인 바이너리와 경로가 같은지, 심볼 제거·인라이닝·C++ 이름 변환 여부를 확인합니다. JIT 코드는 별도 지원이 필요할 수 있습니다.'),
('kprobe 연결에 실패함','현재 커널의 함수 목록, 추적 금지 지점, 커널 설정과 권한을 확인합니다. 커널 내부 함수는 안정된 공개 API가 아닙니다.'),
('연결됐는데 결과가 없음','연결 이후 실제로 그 경로를 실행했는지, PID 조건이 맞는지 확인합니다. 과거 호출을 재생하는 도구는 아닙니다.'),
('진입과 복귀 수가 다름','추적 시작·종료 경계, 함수의 비정상 종료, 재귀와 누락 가능성을 살핍니다. 모든 진입에 복귀가 관측된다고 단정하지 않습니다.')])+'''<p>시스템 호출이나 스케줄러의 명명된 이벤트가 필요하면 <strong>tracepoint</strong>, BTF 기반으로 타입이 있는 커널 함수 인자를 읽고 싶으면 지원되는 <strong>fentry / fexit</strong>, 앱이 미리 정의한 의미 있는 이벤트가 필요하면 <strong>USDT</strong>를 함께 검토하세요. <a href="probes.html#compare">프로브 비교표</a>로 돌아가 질문에 맞는 지점을 고를 수 있습니다.</p>''')+
quiz('내 앱의 work()가 몇 번 실행되는지와 커널의 vfs_read()가 몇 번 실행되는지를 각각 세려면?', ['둘 다 kprobe를 사용한다.','work에는 uprobe, vfs_read에는 kprobe를 사용한다.','uprobe는 시스템 호출만 관측하므로 둘 다 사용할 수 없다.'],1,'uprobe는 사용자 공간의 앱·라이브러리 코드를, kprobe는 커널 코드를 관측합니다. 두 지점의 호출 횟수는 서로 다른 의미입니다.')))

P.append(dict(sections=[('key-value','키와 값'),('aggregate','집계 실험'),('histogram','분포 읽기'),('lifecycle','맵의 수명과 동시성')],sources=['stdlib','core','one'],body=
sec('key-value','맵은 이벤트를 넘어 기억합니다', '''<p>이벤트 한 건은 순간이지만, 분석에는 누적된 정보가 필요합니다. <code>@calls[comm] = count()</code>에서 <code>comm</code>은 분류 기준인 키이고, <code>count()</code>는 그 키에 해당하는 이벤트를 세는 집계 방식입니다. 이름 없는 맵 <code>@</code>도 사용할 수 있습니다.</p>'''+visual('같은 키는 같은 집계 항목으로',flow([('이벤트','nginx, nginx, bash','coral'),('키 선택','comm','indigo'),('집계 결과','nginx → 2 / bash → 1','teal')]),'실제 count()는 동시 갱신에 적합한 CPU별 집계를 사용하며, 출력할 때 결과를 합산합니다.')+code('''tracepoint:syscalls:sys_enter_write {
  @calls[comm] = count();
  @requested[comm] = sum(args.count);
}''','write-count.bt','write-count.bt')+'''<p>복합 키도 가능합니다. <code>@calls[pid, comm] = count()</code>는 프로세스와 이름의 조합으로 나눕니다. 반대로 같은 이름의 여러 프로세스를 <code>comm</code> 하나로 묶으면 서로 합쳐집니다. 키 선택은 분석 결과의 의미를 결정합니다.</p>''')+
sec('aggregate','이벤트를 한 건씩 맵에 넣어 봅니다',visual('가상 write 이벤트 집계', '''<div class="controls"><label for="map-mode">집계 함수</label><select id="map-mode"><option value="count">count() · 호출 수</option><option value="sum">sum(bytes) · 요청 바이트 합</option><option value="avg">avg(bytes) · 평균 요청 바이트</option></select><button class="button small" id="map-add" type="button">이벤트 1개 처리</button><button class="button small secondary" id="map-reset" type="button">초기화</button></div><div class="sim-output" id="map-event" aria-live="polite">다음 이벤트: nginx, 128 bytes</div><div id="map-chart"></div><div class="caption" id="map-summary" aria-live="polite">아직 처리한 이벤트가 없습니다.</div>''','고정된 가상 이벤트 8개를 순서대로 처리합니다. 단위가 호출 수인지 바이트인지, 같은 키에 어떤 값이 더해지는지 관찰하세요.','직접 조작')+table(['함수','질문','결과 단위'],[('<code>count()</code>','몇 번 일어났는가?','호출 수'),('<code>sum(x)</code>','전체 양은 얼마인가?','x의 단위'),('<code>avg(x)</code>','평균은 얼마인가?','x의 단위'),('<code>min(x) / max(x)</code>','가장 작은 값 / 큰 값은?','x의 단위'),('<code>stats(x)</code>','횟수·평균·합계를 함께 보려면?','count, average, total'),('<code>hist(x)</code>','크기가 여러 배로 벌어지는 분포인가?','대략 2의 거듭제곱 구간'),('<code>lhist(x, min, max, step)</code>','고정 폭 구간으로 보고 싶은가?','지정한 선형 구간')]))+
sec('histogram','평균이 숨기는 꼬리를 읽습니다',visual('대부분 빠르지만, 일부는 느립니다',bars([('[0, 1) μs',15,'20'),('[1, 2) μs',100,'130'),('[2, 4) μs',65,'84'),('[4, 8) μs',30,'39'),('[8, 16) μs',8,'10'),('[16, 32) μs',5,'6')]),'가상 지연 데이터입니다. 가로 막대는 해당 구간에 들어온 호출 수입니다. 긴 오른쪽 꼬리는 드물지만 느린 호출을 뜻합니다.')+'''<p><code>[2, 4)</code>는 2 이상 4 미만입니다. <code>hist()</code>의 구간 폭은 커지므로 막대 길이 자체는 밀도가 아니라 <strong>그 구간의 건수</strong>입니다. 기본 출력의 0 근처에는 별도 구간 표현이 있을 수 있습니다.</p>'''+code('''tracepoint:syscalls:sys_exit_read
/args.ret > 0/
{
  @sizes = hist(args.ret);
}''','read 크기 분포')+'''<p>위 예제의 단위는 시간이 아니라 <strong>실제로 읽은 바이트</strong>입니다. 변수 이름만 보고 단위를 판단하면 안 됩니다. <code>args.ret == 0</code>은 EOF일 수 있고 음수는 오류이므로, 여기서는 양수 반환만 분포에 넣었습니다. 히스토그램의 버킷으로 정확한 p99 값을 복원할 수는 없습니다.</p>''')+
sec('lifecycle','맵을 비우는 시점도 측정의 일부입니다',code('''tracepoint:syscalls:sys_enter_write {
  @calls[comm] = count();
}
interval:s:5 {
  print(@calls);
  clear(@calls);
}''','주기적 요약')+'''<p><code>print(@calls)</code>와 <code>clear(@calls)</code>는 비동기입니다. 관측이 계속되는 동안 읽고 비우는 작업은 원자적인 창 경계가 아닙니다. 이 코드는 대략적인 주기 요약에 적합하며, 정확히 나뉜 5초 구간이나 손실 없는 계량을 보장하지 않습니다.</p>'''+note('키 개수를 설계하세요','파일 경로·PID·스택을 키로 쓰면 항목 수가 빠르게 늘어날 수 있습니다. 필터로 범위를 좁히고 맵 한도와 메모리를 확인하세요. 임시 상관관계 맵은 사용 후 <code>delete(@start[tid])</code>로 항목을 제거하고, 집계 맵 전체를 지울 때는 <code>clear(@calls)</code>를 사용합니다.'))+
quiz('write의 args.count를 sum()한 값은 무엇일까요?', ['실제로 저장 장치에 기록된 바이트 수','write에 요청된 바이트 수의 합','write가 성공한 횟수'],1,'진입 인자 args.count는 요청 크기입니다. 실제로 쓴 바이트는 복귀 값이 양수인 호출을 대상으로 args.ret를 합산해야 합니다.')))

LATENCY='''BEGIN {
  printf("Tracing read latency for PID %d for 10 seconds\\n", $1);
}
tracepoint:syscalls:sys_enter_read
/pid == $1/
{
  @start[tid] = nsecs;
}
tracepoint:syscalls:sys_exit_read
/@start[tid]/
{
  $us = (nsecs - @start[tid]) / 1000;
  @latency_us = hist($us);
  delete(@start[tid]);
}
interval:s:10 {
  exit();
}
END {
  clear(@start);
}'''
P.append(dict(sections=[('pair','진입과 복귀 연결'),('timeline','시간 계산 실험'),('script','완성된 스크립트'),('meaning','결과의 의미와 한계')],sources=['syscalls','repo','stdlib'],body=
sec('pair','시작과 끝을 같은 작업으로 묶습니다', '''<p><code>read</code> 진입에서 시각을 저장하고, 같은 스레드의 복귀에서 현재 시각을 뺍니다. 핵심은 시계보다 <strong>무엇으로 두 이벤트를 짝지을 것인가</strong>입니다. 한 프로세스 안에서도 여러 스레드가 동시에 read를 호출할 수 있으므로 PID 하나로 시작 시각을 공유하면 덮어쓸 수 있습니다.</p>'''+visual('스레드별로 시작 시각을 저장합니다', '''<div class="timeline-lanes"><div class="timeline-row"><span>tid 101</span><div class="timeline-track"><span class="timeline-span" style="left:6%;width:70%">진입 100 → 복귀 800</span></div></div><div class="timeline-row"><span>tid 102</span><div class="timeline-track"><span class="timeline-span" style="left:28%;width:24%;background:#d7ece5;border-color:#177d76;color:#177d76">300 → 540</span></div></div></div><div class="sim-output">@start[101] = 100　　@start[102] = 300</div>''','개념적인 시간 단위입니다. 두 read가 겹쳐도 키를 tid로 나누면 시작 시각이 섞이지 않습니다.')+note('tid는 이 예제의 연결 키입니다','동일 스레드의 중첩 없는 syscall 진입·복귀에 적합합니다. 재귀 함수는 스레드 안에서 중첩될 수 있고, 비동기 I/O는 다른 스레드·컨텍스트에서 완료될 수 있습니다. 그런 작업에는 깊이 또는 요청 식별자 같은 추가 키가 필요합니다.'))+
sec('timeline','나노초를 마이크로초로 바꿔 봅니다',visual('read 지연 시간 계산기', '''<label for="latency-range">진입 후 복귀까지의 시간 <strong id="latency-value">240 μs</strong></label><input type="range" id="latency-range" min="1" max="2000" step="1" value="240"><div class="timeline-row"><span>read()</span><div class="timeline-track"><span id="latency-span" class="timeline-span" style="left:0;width:12%">240 μs</span></div></div><div class="sim-output" id="latency-math" aria-live="polite">(1,000,240,000 ns − 1,000,000,000 ns) / 1,000 = 240 μs</div><div class="metric" id="latency-bucket">[128, 256) <small>μs 버킷에 1건 추가</small></div>''','고정된 시작 시각을 둔 계산 모형입니다. 슬라이더는 지연과 log2 버킷의 관계만 보여 주며 실제 read를 수행하지 않습니다.','직접 조작')+'''<p>단위를 바꾼 후 정수로 저장하므로 1 μs보다 짧은 시간은 0으로 잘릴 수 있습니다. 더 미세한 해상도가 필요하면 나노초를 그대로 집계하고 출력할 때 단위를 해석하세요. 정밀한 숫자가 곧 정밀한 측정을 뜻하는 것도 아닙니다. 추적 오버헤드가 포함됩니다.</p>''')+
sec('script','10초 동안 특정 PID의 read를 관측합니다',code(LATENCY,'read-latency.bt','read-latency.bt')+code('''# 먼저 다른 터미널에서 실습용 프로그램을 실행합니다.
# 4242는 실제 대상 프로세스 PID로 바꾸세요.
sudo bpftrace read-latency.bt 4242''','터미널')+'''<dl class="explain-list"><div><dt><code>$1</code></dt><dd>스크립트 뒤에 전달한 첫 숫자 인자입니다. 이 예제에서는 대상 PID입니다.</dd></div><div><dt><code>@start[tid]</code></dt><dd>스레드별 진입 시각입니다. 복귀에서 시작 기록이 있는 호출만 처리하므로, 관측 시작 전에 진입한 호출을 제외합니다.</dd></div><div><dt><code>hist($us)</code></dt><dd>read 경계 안에서 흐른 시간을 마이크로초 분포로 누적합니다.</dd></div><div><dt><code>delete()</code></dt><dd>이번 호출의 임시 시작 기록을 없앱니다. 다음 호출에서 오래된 시각을 쓰지 않게 합니다.</dd></div><div><dt><code>END</code></dt><dd>끝나지 않은 시작 기록을 정리합니다. 지연 집계 맵은 남겨 기본 종료 출력으로 확인합니다.</dd></div></dl><div class="download-list"><a class="button secondary small" href="examples/read-latency.bt" download>read-latency.bt 다운로드</a></div>''')+
sec('meaning','이 값은 CPU 실행 시간일까요?',visual('read 경계의 경과 시간', '''<svg viewBox="0 0 720 140" role="img" aria-label="전체 1000마이크로초 중 CPU 실행 100, 대기 800, CPU 실행 100의 구성. read 지연은 전체 경과 시간이다"><text x="10" y="20" font-size="12" fill="#57677e">read 진입</text><text x="620" y="20" font-size="12" fill="#57677e">read 복귀</text><rect x="10" y="40" width="70" height="45" fill="#4658c8"/><rect x="80" y="40" width="560" height="45" fill="#dce3ee"/><rect x="640" y="40" width="70" height="45" fill="#4658c8"/><text x="360" y="68" text-anchor="middle" font-size="13" fill="#57677e">대기·스케줄링 등 800 μs</text><text x="10" y="114" font-size="11" fill="#4658c8">실행 100 μs</text><text x="620" y="114" font-size="11" fill="#4658c8">실행 100 μs</text></svg>''','가상의 1 ms 호출입니다. 코드가 CPU에서 실행된 시간뿐 아니라 그 경계 사이의 대기도 포함됩니다.')+'''<p>측정한 것은 read 진입부터 복귀까지의 <strong>경과 시간</strong>입니다. 저장 장치 대기, 다른 작업을 기다린 시간, 스케줄링 지연 등이 들어갈 수 있습니다. 페이지 캐시에서 처리된 read도 관측됩니다. 이 분포만으로 느린 원인을 디스크라고 단정할 수 없습니다.</p><ul><li>이 스크립트는 성공·실패·EOF를 모두 포함합니다. 성공한 호출만 보려면 복귀 액션에서 <code>args.ret &gt; 0</code>일 때만 hist를 갱신하되, 시작 항목 삭제는 항상 수행하세요.</li><li>진입만 보이고 복귀가 없는 호출은 분포에 들어가지 않습니다. 종료 시 진행 중인 긴 호출도 제외됩니다.</li><li>표본 수, 측정 기간, 대상 PID, 부하 조건을 분포와 함께 기록하세요.</li></ul>''')+
quiz('동일 프로세스의 두 스레드가 read를 동시에 호출합니다. @start[pid]를 사용하면?', ['두 스레드의 시작 시각이 같은 키에서 덮어써질 수 있다.','커널이 자동으로 tid를 키에 추가한다.','두 호출의 정확한 평균이 자동으로 계산된다.'],0,'PID는 프로세스 안에서 공유됩니다. 이 syscall 예제에서는 tid로 시작 시각을 분리해야 합니다.')))

EXEC='''tracepoint:syscalls:sys_enter_execve {
  printf("pid=%d comm=%s target=%s\\n",
         pid, comm, str(args.filename));
}
interval:s:10 { exit(); }'''
READ_BYTES='''tracepoint:syscalls:sys_exit_read
/pid == $1 && args.ret > 0/
{
  @bytes[tid] = sum(args.ret);
  @sizes = hist(args.ret);
}
interval:s:10 { exit(); }'''
CPU='''profile:hz:49
/pid == $1/
{
  @[ustack] = count();
}
interval:s:10 { exit(); }'''
UPROBE='''uprobe:/tmp/bt-demo:work
/pid == $1/
{
  @start[tid] = nsecs;
}
uretprobe:/tmp/bt-demo:work
/@start[tid]/
{
  @work_us = hist((nsecs - @start[tid]) / 1000);
  delete(@start[tid]);
}
interval:s:10 { exit(); }
END { clear(@start); }'''
DEMO='''#include <unistd.h>

__attribute__((noinline)) void work(void) {
  usleep(10000);
}

int main(void) {
  while (1) work();
}'''
(ROOT/'examples'/'bt-demo.c').write_text(DEMO+'\n')
P.append(dict(sections=[('exec','프로세스 실행'),('bytes','실제 읽기 크기'),('cpu','CPU 스택 샘플'),('uprobe','앱 함수 지연')],sources=['one','syscalls','language','kprobes'],body=
note('레시피를 실행하기 전에','Linux 실습 환경에서 <code>--info</code>와 <code>-lv</code>로 지원을 확인하세요. 아래 파일은 10초 관측 후 종료합니다. 웹에 표시된 숫자와 도표는 모두 예시이며, 실제 bpftrace 실행으로 검증된 측정 결과가 아닙니다.')+
sec('exec','새 프로그램을 누가 실행하려고 할까요?', '''<p>짧게 생겼다 사라지는 프로세스는 <code>ps</code>로 놓치기 쉽습니다. execve 진입 이벤트를 관측하면 실행 요청 순간의 PID와 대상 경로를 볼 수 있습니다.</p>'''+code(EXEC,'exec-watch.bt','exec-watch.bt')+code('sudo bpftrace exec-watch.bt','터미널')+visual('실행 시도와 실행 성공을 분리합니다',flow([('execve 진입','실행할 경로를 요청','coral'),('커널 처리','파일·권한·형식 확인',''),('성공 또는 실패','복귀/성공 이벤트로 확인','teal')]),'진입의 comm은 실행 전 스레드 이름일 수 있습니다. 이 레시피는 실패한 실행 시도도 보여 줍니다.')+'''<p>이 예제는 <code>execveat</code>까지 포함하지 않습니다. 성공한 실행만 필요하다면 <code>tracepoint:sched:sched_process_exec</code>의 존재와 인자를 확인하세요. 경로만 읽으므로 전체 인자나 환경변수는 수집하지 않습니다.</p>''')+
sec('bytes','read가 실제로 반환한 바이트는 얼마일까요?',code(READ_BYTES,'read-bytes.bt','read-bytes.bt')+code('sudo bpftrace read-bytes.bt 4242','터미널')+table(['관측 값','의미'],[('<code>sys_enter_read의 args.count</code>','읽어 달라고 요청한 크기'),('<code>sys_exit_read의 args.ret &gt; 0</code>','실제로 반환된 바이트 수'),('<code>args.ret == 0</code>','더 읽을 내용이 없는 EOF 등'),('<code>args.ret &lt; 0</code>','실패. 음수 오류 값')])+'''<p>이것은 대상 프로세스의 <code>read</code>만 봅니다. <code>readv</code>, <code>pread64</code>, <code>mmap</code>, <code>io_uring</code> 등의 경로는 빠집니다. “프로세스 전체 디스크 처리량”이라는 이름으로 결과를 제시하면 범위가 과장됩니다. 파일뿐 아니라 소켓·파이프의 read도 포함될 수 있습니다.</p>''')+
sec('cpu','CPU에서 자주 보이는 호출 경로를 찾습니다',code(CPU,'oncpu.bt','oncpu.bt')+code('sudo bpftrace oncpu.bt 4242','터미널')+visual('샘플은 실행의 일부를 봅니다', '''<svg viewBox="0 0 720 165" role="img" aria-label="A 함수, B 함수, 대기, C 함수로 이어진 시간선에 주기적 샘플이 A와 B와 C에서 수집되고 대기 구간은 대상 스택으로 수집되지 않는다"><rect x="10" y="45" width="140" height="42" fill="#d5dcf8"/><rect x="150" y="45" width="220" height="42" fill="#4658c8"/><rect x="370" y="45" width="210" height="42" fill="#e7ecf2"/><rect x="580" y="45" width="130" height="42" fill="#d5dcf8"/><text x="80" y="71" text-anchor="middle" fill="#172943" font-size="14">A()</text><text x="260" y="71" text-anchor="middle" fill="white" font-size="14">B()</text><text x="475" y="71" text-anchor="middle" fill="#57677e" font-size="14">대기</text><text x="645" y="71" text-anchor="middle" fill="#172943" font-size="14">C()</text><path d="M80 20v95M210 20v95M340 20v95M470 20v95M600 20v95" stroke="#d65338" stroke-dasharray="4 4"/><circle cx="80" cy="25" r="4" fill="#d65338"/><circle cx="210" cy="25" r="4" fill="#d65338"/><circle cx="340" cy="25" r="4" fill="#d65338"/><circle cx="470" cy="25" r="4" fill="#dce3ee"/><circle cx="600" cy="25" r="4" fill="#d65338"/><text x="10" y="145" font-size="12" fill="#57677e">샘플 시각의 호출 스택을 집계합니다. 모든 함수 호출을 기록하는 방식은 아닙니다.</text></svg>''','한 CPU의 실행을 단순화한 가상 그림입니다. 실제 profile 프로브는 CPU별로 샘플링합니다.')+'''<p><code>ustack</code>은 사용자 공간의 호출 스택입니다. 커널 스택을 보고 싶으면 <code>kstack</code>을 검토하세요. 샘플 수가 많은 경로는 CPU 사용의 단서입니다. <strong>잠든 동안의 긴 지연을 이 샘플만으로 설명할 수는 없습니다.</strong></p><p>프레임 포인터 생략, 최적화, 심볼 부재, JIT 코드 때문에 스택이 짧거나 주소로만 표시될 수 있습니다. 짧은 관측과 적은 샘플에서는 결과의 흔들림이 큽니다.</p>''')+
sec('uprobe','내가 만든 함수의 경과 시간을 봅니다', '''<p>아래는 재귀나 중첩이 없는 간단한 C 함수입니다. 사용자 함수 진입·복귀를 <code>uprobe</code>와 <code>uretprobe</code>로 짝지으면 시스템 호출과 비슷한 방식으로 시간을 잴 수 있습니다.</p>'''+code(DEMO,'bt-demo.c')+code('''cc -O0 -g -fno-omit-frame-pointer -o /tmp/bt-demo examples/bt-demo.c
/tmp/bt-demo
# 다른 터미널에서 PID를 확인한 뒤 실행합니다.
# pgrep -x bt-demo
sudo bpftrace work-latency.bt 4242''','Linux 터미널')+code(UPROBE,'work-latency.bt','work-latency.bt')+'''<p><code>work()</code> 안의 <code>usleep(10000)</code>은 약 10 ms 대기를 요청합니다. 분포가 10 ms 근처에 보여도 이는 함수 안의 CPU 소비 시간이 아닙니다. 스케줄링과 추적 비용 때문에 정확히 10 ms가 되지 않습니다. 실습 프로그램은 실행한 터미널에서 <code>Ctrl-C</code>로 종료하세요.</p><div class="download-list"><a class="button secondary small" href="examples/bt-demo.c" download>C 실습 코드 다운로드</a><a class="button secondary small" href="examples/work-latency.bt" download>함수 지연 스크립트 다운로드</a></div>''')+
quiz('대상 프로세스가 대부분 잠들어 있는데 응답이 느립니다. on-CPU 스택만으로 원인을 설명할 수 있을까요?', ['네. 모든 대기 시간이 스택 샘플 수에 포함됩니다.','아니요. 경과 시간과 스케줄링·I/O 등 대기 원인을 함께 관측해야 합니다.'],1,'on-CPU 샘플은 실행 중 자주 보이는 경로의 단서입니다. 잠든 시간의 원인은 별도 관측이 필요합니다.')))

P.append(dict(sections=[('cost','관측 비용'),('workflow','작게 시작하는 절차'),('trouble','증상별 해결'),('report','좋은 측정 기록')],sources=['cli','verifier','stdlib'],body=
sec('cost','짧은 코드도 자주 실행되면 비싸집니다', '''<p>비용은 프로브의 개수만으로 정해지지 않습니다. 이벤트 빈도, 실행할 액션, 읽을 문자열 길이, 스택 수집, 맵 키 수, 사용자 공간 출력량이 함께 작용합니다. verifier를 통과했다는 사실은 부하가 작다는 뜻이 아닙니다.</p>'''+visual('이벤트 빈도와 한 번의 비용', '''<div class="two-col"><div><label for="event-rate">초당 이벤트 수</label><input type="range" id="event-rate" min="1000" max="1000000" value="100000" step="1000"><div id="rate-label" class="status">100,000 events/s</div></div><div><label for="event-cost">이벤트당 추가 시간</label><select id="event-cost"><option value="100">100 ns · 가정 A</option><option value="1000">1,000 ns · 가정 B</option><option value="5000">5,000 ns · 가정 C</option></select></div></div><div class="metric" id="cost-metric">10 <small>ms/s · 단일 CPU 시간의 1%</small></div><div class="bar-track"><div class="bar-fill" id="cost-bar" style="width:1%"></div></div><p class="caption" id="cost-detail" aria-live="polite">100,000 × 100 ns = 10,000,000 ns/s</p>''','숫자는 추정 원리를 보여 주는 가정이며 bpftrace 벤치마크가 아닙니다. 단일 CPU 시간 등가치로 계산하며, 실제 추가 지연·여러 CPU 분산·버퍼 비용을 예측하지 않습니다. 막대는 100%에서 포화됩니다.','가정 계산기')+note('집계를 먼저, 상세 출력은 좁게','전체 이벤트를 printf로 보내기 전에 count·hist로 현상을 확인하세요. 특정 PID·짧은 기간으로 범위를 줄이고 필요한 경우에만 문자열이나 스택을 수집하세요.'))+
sec('workflow','관측 범위를 한 번에 하나씩 넓힙니다', '''<ol><li><strong>질문을 문장으로 씁니다.</strong> “느리다” 대신 “이 PID의 read가 1 ms를 넘는가?”라고 정의합니다.</li><li><strong>지점과 필드를 확인합니다.</strong> <code>-l</code>, <code>-lv</code>, <code>--info</code>로 환경을 확인합니다.</li><li><strong>짧은 집계부터 시작합니다.</strong> 대상 PID 하나, 5~10초, count 또는 hist로 결과 존재를 확인합니다.</li><li><strong>추적 전후를 비교합니다.</strong> 대상 지연·CPU·처리량에 관측의 영향이 있는지 봅니다.</li><li><strong>필요한 정보만 추가합니다.</strong> 원인 가설에 맞춰 반환 값, 스택 또는 더 낮은 계층을 관측합니다.</li></ol>'''+code('''# 기능 지원 확인
sudo bpftrace --info

# bpftrace 0.24: 파싱·로드·연결 후 바로 종료
sudo bpftrace --dry-run read-latency.bt 4242

# 문자열 읽기 등 helper 오류 진단
sudo bpftrace -k read-latency.bt 4242''','검증·진단 명령')+'''<p><code>--dry-run</code>은 실제 연결을 시도합니다. 무작용 문법 검사만 수행하는 옵션은 아닙니다. 성공해도 실부하에서의 결과 정확성이나 성능이 보장되지는 않습니다. 다른 버전에서는 <code>--help</code>로 지원 옵션을 먼저 확인하세요.</p>''')+
sec('trouble','증상에서 다음 확인 지점으로', '''<details open><summary>프로브가 없거나 연결이 실패합니다.</summary><p><code>-l</code>로 정확한 이름을 확인하세요. 커널 설정, 아키텍처별 syscall 이름, 함수 인라이닝·추적 제외, 실제 바이너리 경로가 원인일 수 있습니다. 비슷한 이름을 고르기 전에 관측 의미가 같은지 확인하세요.</p></details><details><summary>Operation not permitted 또는 권한 오류가 납니다.</summary><p>관리 가능한 Linux 실습 환경에서 sudo 실행 여부와 커널 정책을 확인하세요. 컨테이너 권한, tracefs 접근, lockdown 및 BPF·perf 관련 제한이 영향을 줄 수 있습니다. 전역 보안 설정을 무작정 비활성화하지 말고 시스템 관리자와 필요한 관측 범위를 맞추세요.</p></details><details><summary>args의 필드 또는 타입을 찾지 못합니다.</summary><p><code>-lv</code> 결과와 설치 버전 문서를 비교하세요. tracepoint의 <code>args.ret</code>와 함수 복귀의 <code>retval</code>를 혼동하지 않았는지 확인합니다. fentry의 타입 인자에는 BTF와 기능 지원이 필요합니다.</p></details><details><summary>연결은 됐는데 출력이 없습니다.</summary><p>해당 이벤트를 실제로 유발했는지, PID가 맞는지, 조건이 너무 좁지 않은지 확인하세요. count 맵은 보통 종료 시 출력됩니다. <code>Ctrl-C</code>로 정상 종료해 보세요. PID 네임스페이스와 다른 I/O 경로 사용도 확인합니다.</p></details><details><summary>출력 이벤트가 유실되거나 화면이 밀립니다.</summary><p>이벤트 빈도와 printf 빈도를 줄이고 맵 집계로 바꿔 보세요. 대상과 기간을 좁히세요. 버퍼만 늘리면 느린 소비 문제를 근본적으로 해결하지 못할 수 있습니다. 유실된 출력이 있다면 로그가 완전한 기록이라고 주장하지 않습니다.</p></details><details><summary>메모리가 늘거나 맵 업데이트가 실패합니다.</summary><p>고유 경로·스택·PID 등 키의 개수를 확인하세요. 불필요한 차원을 제거하고 임시 항목을 삭제하세요. 현재 버전의 맵 한도와 관련 설정을 확인하고, 한도를 늘리기 전에 왜 키가 늘어나는지 분석합니다.</p></details><details><summary>verifier가 프로그램을 거부합니다.</summary><p>실패 메시지에서 문제가 된 접근·타입·복잡도를 찾고 스크립트를 최소화하세요. 지원되지 않는 helper, 과도한 스택 사용, 복잡한 경로 등이 관련될 수 있습니다. verifier를 우회하기보다 작은 코드로 원인을 분리합니다.</p></details>''')+
sec('report','숫자에 맥락을 붙여 기록하세요',table(['기록할 것','예시'],[('질문과 범위','PID 4242의 read 경과 시간, 성공·실패 모두 포함'),('환경','배포판, uname -r, bpftrace --version, --info'),('관측 방식','프로브 이름, 코드, 필터, 단위'),('기간과 부하','10초, 요청률, 재현 절차, 관측 시작 시점'),('결과와 품질','샘플 수, 분포, 출력 유실 여부, 관측 전후 변화'),('해석과 다음 가설','긴 read 존재 확인 → 캐시 miss·I/O·스케줄링을 다음 단계에서 구분')])+'''<p>출력에 파일 경로나 프로세스 이름을 포함했다면 공유 전에 필요한 부분만 남기세요. 학습용 결과에도 범위와 단위를 쓰면, 나중에 같은 질문을 다시 검증할 수 있습니다.</p>''')+
quiz('100만 events/s 지점에 이벤트당 1,000 ns를 추가한다면 단순 계산의 CPU 시간 등가치는?', ['1 ms/s','100 ms/s','1,000 ms/s, 단일 CPU 시간의 100%'],2,'1,000,000 × 1,000 ns = 1초/s입니다. 가정 모델이며 실제 비용은 환경과 액션에 따라 달라집니다.')))

GLOSS=[('관측 가능성 (observability)','출력 데이터를 통해 시스템 내부 상태를 이해하는 능력입니다. 로그·메트릭·추적은 서로 다른 단서를 줍니다.'),('추적 (tracing)','이벤트가 발생하는 순간의 정보 또는 그 집계를 수집합니다.'),('프로브 (probe)','관측 코드를 실행할 이벤트와 연결 지점을 정의합니다.'),('조건 (predicate)','프로브가 발생했을 때 액션을 실행할지를 결정하는 조건입니다.'),('액션 (action)','이벤트마다 실행할 계산·집계·출력 요청입니다.'),('eBPF','커널이 검증한 작은 프로그램을 이벤트에 연결하는 실행 기술입니다.'),('맵 (map)','커널의 BPF 자료 저장소입니다. 여러 이벤트와 사용자 공간 사이에 데이터를 공유합니다.'),('verifier','로드할 BPF 프로그램의 접근·타입·경로 등을 검사하는 커널 구성 요소입니다.'),('BTF','타입·함수 등 BPF 관련 디버그 정보를 담는 메타데이터 형식입니다.'),('JIT','BPF 명령을 실행 환경의 기계어로 변환하는 컴파일 방식입니다.'),('PID / TID','프로세스 ID(TGID)와 스레드 ID입니다. 동시 작업을 구분하는 키 선택에 중요합니다.'),('시스템 호출 (syscall)','사용자 프로그램이 커널 기능을 요청하는 경계입니다.'),('지연 (latency)','정의한 시작과 끝 사이에 흐른 시간입니다. 무엇의 경계인지 명시해야 합니다.'),('샘플링 (sampling)','전체 이벤트 대신 일부 시점·일부 사건을 수집하는 방식입니다.'),('히스토그램','관측 값을 구간으로 나누어 각 구간에 포함된 건수를 세는 분포 표현입니다.'),('카디널리티 (cardinality)','서로 다른 키의 개수입니다. 차원을 많이 나누면 맵 메모리가 증가할 수 있습니다.')]
P.append(dict(sections=[('cheatsheet','빠른 참고'),('glossary','용어 사전'),('exercises','혼자 풀어볼 과제'),('sources','공식 자료와 범위')],sources=['language','stdlib','cli','core','syscalls','verifier','btf','kprobes','uprobes','repo','one'],body=
sec('cheatsheet','다시 꺼내 보는 명령과 패턴',table(['하고 싶은 일','명령 / 패턴'],[('버전·기능 확인','<code>bpftrace --version</code><br><code>sudo bpftrace --info</code>'),('프로브 찾기','<code>sudo bpftrace -l \'tracepoint:syscalls:*read*\'</code>'),('인자 확인','<code>sudo bpftrace -lv \'tracepoint:syscalls:sys_enter_read\'</code>'),('한 줄 코드 실행','<code>sudo bpftrace -e \'BEGIN { print("hello"); exit(); }\'</code>'),('파일 실행·인자 전달','<code>sudo bpftrace read-latency.bt 4242</code>'),('PID 조건','<code>/pid == 4242/</code>'),('호출 수 / 합계','<code>@n = count();</code> / <code>@bytes = sum(args.ret);</code>'),('시간 단위','<code>1 μs = 1,000 ns</code><br><code>1 ms = 1,000 μs</code>'),('일정 시간 후 종료','<code>interval:s:10 { exit(); }</code>')])+'''<h3>실습 파일</h3><p>스크립트의 대상 PID·프로브·필드를 먼저 확인하고 실행하세요. 레시피의 가정과 해석은 각 장에 설명했습니다.</p><div class="download-list">'''+''.join(f'<a class="button secondary small" href="examples/{f}" download>{f}</a>' for f in ['write-count.bt','read-latency.bt','exec-watch.bt','read-bytes.bt','oncpu.bt','work-latency.bt','bt-demo.c'])+'''</div><p class="print-hint">브라우저의 인쇄 기능으로 현재 장을 PDF로 저장할 수도 있습니다.</p>''')+
sec('glossary','관측을 위한 작은 사전','<dl class="glossary">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a,b in GLOSS)+'</dl>')+
sec('exercises','이제 질문부터 직접 만들어 보세요', '''<details><summary>과제 1. PID별 openat 진입 횟수를 세어 보세요.</summary><p><code>@opens[pid] = count()</code>를 사용합니다. 종료 시 PID별 결과가 나오는지 확인하세요. 이름까지 보고 싶으면 <code>@opens[pid, comm]</code>으로 키를 늘립니다. 같은 이름의 두 프로세스가 분리되는지 비교하세요.</p></details><details><summary>과제 2. 성공한 read만 지연 분포에 넣어 보세요.</summary><p>복귀 액션 안에서 <code>if (args.ret &gt; 0)</code>으로 hist 갱신을 감쌉니다. <code>delete(@start[tid])</code>는 조건 바깥에 두어 실패나 EOF에서도 시작 기록을 정리하세요. sys_exit 조건 자체에 성공 여부를 추가하면 정리가 빠질 수 있습니다.</p></details><details><summary>과제 3. 100 μs 간격의 선형 지연 분포를 만드세요.</summary><p><code>hist($us)</code>를 <code>lhist($us, 0, 1000, 100)</code>으로 바꾸세요. 구간 폭과 범위 밖 값의 처리 방식을 확인하고, log2 분포와 비교하세요. 버킷 개수 증가가 메모리 비용에 영향을 준다는 점도 생각해 보세요.</p></details><details><summary>과제 4. read가 느리다는 결과 다음에 무엇을 볼까요?</summary><p>먼저 read 대상이 파일인지 소켓·파이프인지 구분합니다. 파일이라면 캐시·파일시스템·블록 계층의 증거를, 일반적인 대기라면 스케줄링과 동기화를 살펴볼 수 있습니다. 어떤 한 도구의 숫자만으로 원인을 단정하지 않는 것이 목표입니다.</p></details>''')+
sec('sources','공식 자료로 더 깊이 들어갑니다', '''<p>이 교재는 <strong>bpftrace 0.24 문서</strong>를 고정 기준으로 작성한 한국어 해설입니다. 최신 버전 번호를 보장하려는 문서는 아닙니다. 다른 버전을 쓰고 있다면 해당 버전의 언어·표준 라이브러리·CLI 문서를 함께 보세요. 자료 확인일: 2026-12-02.</p>'''+''.join(f'<div class="source-card"><h3>{title}</h3><p>{desc}</p><a href="{url}" target="_blank" rel="noopener noreferrer">공식 자료 열기 ↗</a></div>' for title,url,desc in [
('언어·프로브',LANG,'프로그램 구조, 변수, 인자와 프로브 종류의 기준 문서입니다.'),
('표준 라이브러리',STDLIB,'내장 값, 집계 함수, 시간·문자열과 비동기 함수의 동작을 확인합니다.'),
('명령행 도구',CLI,'실행 옵션, PID 지정, 자식 명령, 기능 조회와 출력 모드를 확인합니다.'),
('공식 실습: 핵심 언어','https://bpftrace.org/hol/core-language','가설과 데이터 수집을 반복하며 언어와 맵을 익힙니다.'),
('공식 실습: 시스템 호출','https://bpftrace.org/hol/system-calls','진입·복귀 이벤트, 인자, 반환 값의 차이를 익힙니다.'),
('공식 한 줄 튜토리얼','https://bpftrace.org/tutorial-one-liners','짧은 관측 패턴을 단계별로 읽어 볼 수 있습니다.'),
('bpftrace 공식 저장소','https://github.com/bpftrace/bpftrace','배포·설치 안내, 소스, 이슈와 버전별 변경을 확인합니다.'),
('Linux verifier','https://docs.kernel.org/bpf/verifier.html','검증기의 레지스터·타입·메모리 접근 검사 원리를 설명합니다.'),
('Linux BTF','https://docs.kernel.org/bpf/btf.html','BPF 타입 메타데이터의 목적과 형식을 설명합니다.'),
('Linux Uprobes','https://docs.kernel.org/trace/uprobetracer.html','실행 파일·라이브러리의 사용자 공간 코드에 관측 지점을 지정하는 원리를 설명합니다.'),
('Linux Kprobes','https://docs.kernel.org/trace/kprobes.html','커널 함수의 동적 관측과 복귀 프로브의 제약을 설명합니다.')])+note('교재의 검증 범위','본문과 예제는 공식 자료를 대조해 작성했습니다. 이 작업 환경은 macOS이므로 Linux 커널에서 bpftrace 스크립트를 실행 검증하지 않았습니다. 웹 도해·출력은 직접 만든 교육용 자료이며 실제 시스템의 측정값을 표시하지 않습니다. 브라우저 실험은 커널 실행·이벤트 유실·CPU 간 순서를 재현하는 시뮬레이터가 아닙니다.'))))

LOGO='''<svg viewBox="0 0 34 40" fill="none" aria-hidden="true"><path d="M6 5v30M17 5v30M28 5v30" stroke="#bcc8dc" stroke-width="2"/><path d="M1 26h10V14h11v9h11" stroke="#4658c8" stroke-width="2.7"/><circle cx="17" cy="14" r="4" fill="#d65338"/></svg>'''
assert len(chapters) == len(P), 'Every chapter must have content'
search=[]
for i, (ch,page) in enumerate(zip(chapters,P)):
    slug,title,desc,level,duration=ch
    nav=''
    for j,(sl,ti,_,_,_) in enumerate(chapters):
        if j in [0,3,6,10]: nav+=f'<div class="nav-divider">{ {0:"시작과 원리",3:"관측의 기본기",6:"분석과 실전",10:"다시 찾아보기"}[j]}</div>'
        nav+=f'<li><a href="{sl}.html" data-chapter="{sl}" {"aria-current=page" if j==i else ""}><span class="num">{j:02}</span><span>{ti}</span></a></li>'
    # Keep navigation valid: group labels are list items too.
    nav=re.sub(r'<div class="nav-divider">(.*?)</div>',r'<li class="nav-divider" aria-hidden="true">\1</li>',nav)
    outline='<nav class="on-this-page" aria-label="이 장의 내용"><strong>이 장에서</strong>'+''.join(f'<a href="#{sid}">{label}</a>' for sid,label in page['sections'])+'</nav>'
    meta=f'<div class="chapter-meta"><span class="chapter-count">Chapter {i:02}</span><span class="level">{level}</span><span>읽기 약 {duration}</span></div>'
    if page.get('hero'):
        header=f'''<header class="hero"><div>{meta}<h1>리눅스 안에서<br>무슨 일이<br>일어나고 있을까?</h1><p class="lead">bpftrace로 실행 중인 시스템에 질문해 보세요.<br>첫 관측부터 커널의 동작 원리, 지연 분석까지.<br>읽고, 움직여 보고, 직접 추적하는 학습 노트입니다.</p><div class="hero-actions"><a class="button" href="first-run.html">첫 번째 관측 시작하기 <span aria-hidden="true">↗</span></a><a class="button secondary" href="how-it-works.html">동작 원리 보기</a></div><p class="hero-note">선행 지식: 터미널 기초 · 실습 환경: Linux</p></div><div class="hero-art">{HERO}</div></header><div class="intro-rule"><span><strong>{len(chapters)}개 장</strong>으로 차근차근</span><span><strong>6개 실험</strong>으로 직접 이해하기</span><span><strong>7개 파일</strong>로 실습하기</span></div>'''
    else:header=f'<header>{meta}<h1>{title}</h1><p class="lead">{desc}. 이 장을 읽고 나면 { ["","리눅스에서 프로브를 찾고 짧은 관측을 실행할 수 있습니다","컴파일부터 이벤트 집계·출력까지의 흐름을 설명할 수 있습니다","프로브·조건·액션을 읽고 간단한 코드를 쓸 수 있습니다","질문에 맞는 관측 지점을 고를 수 있습니다","uprobe와 kprobe의 차이를 설명하고 함수 호출을 관측할 수 있습니다","키와 집계 함수를 선택하고 분포를 해석할 수 있습니다","진입·복귀를 연결해 지연을 측정하고 한계를 설명할 수 있습니다","구체적인 질문을 실행 가능한 관측 코드로 옮길 수 있습니다","관측 비용을 관리하고 흔한 실패를 진단할 수 있습니다","필요한 패턴을 찾아 활용하고 다음 학습을 이어갈 수 있습니다"][i]}.</p></header>'
    prev=f'<a href="{chapters[i-1][0]}.html"><small>이전 장</small>← {chapters[i-1][1]}</a>' if i else '<span class="empty-nav"></span>'
    nex=f'<a href="{chapters[i+1][0]}.html"><small>다음 장</small>{chapters[i+1][1]} →</a>' if i<len(chapters)-1 else '<a href="index.html"><small>다시 시작하기</small>전체 학습 경로 →</a>'
    sources='<div class="source-links">이 장의 근거: '+''.join(f'<a href="{SOURCES[k][1]}" target="_blank" rel="noopener noreferrer">{SOURCES[k][0]} ↗</a>' for k in page['sources'])+'</div>'
    body=f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · bpftrace 관측 노트</title><meta name="description" content="{desc}. 초보자부터 중급자를 위한 한국어 bpftrace 학습 문서."><meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#edf1f7"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="assets/style.css"><script defer src="assets/search-index.js"></script><script defer src="assets/app.js"></script></head>
<body data-page="{slug}"><a class="skip" href="#main">본문으로 건너뛰기</a><aside class="sidebar" id="sidebar" aria-label="학습 목차"><a class="brand" href="index.html">{LOGO}<span>bpftrace<small>관측 노트 / Linux tracing</small></span></a><div class="side-label">작은 코드로, 깊이 들여다보기</div><nav class="chapter-nav" aria-label="전체 장"><ol>{nav}</ol></nav><div class="side-progress"><span id="progress-text">0 / {len(chapters)}개 장 읽음</span><div class="progress-track"><span id="progress-bar"></span></div><a href="reference.html#sources">자료 출처와 문서 기준 ↗</a></div></aside><button class="mobile-shade" id="mobile-shade" type="button" aria-label="목차 닫기" tabindex="-1"></button><div class="workspace"><div class="topbar"><button class="menu-toggle" id="menu-toggle" type="button" aria-controls="sidebar" aria-expanded="false">☰ 목차</button><div class="crumb">학습 문서 <span>/</span> {title}</div><div class="top-actions"><button class="search-open" type="button">문서 검색 <kbd>/</kbd></button><a href="reference.html#sources">공식 자료 ↗</a></div></div><div class="reading-line" aria-hidden="true"><span id="reading-progress"></span></div><main class="main" id="main">{header}<article class="article">{outline}{page['body']}{sources}<div class="chapter-end"><div><strong>한 장 더, 한 걸음 깊이.</strong><p>읽음 상태는 이 브라우저에만 저장됩니다.</p></div><button class="button secondary" id="mark-complete" type="button" aria-pressed="false">이 장 읽음 표시</button></div><nav class="page-turn" aria-label="이전 장과 다음 장">{prev}{nex}</nav></article><footer class="footer"><span>bpftrace 관측 노트 · 한국어 학습 문서</span><span>기준: bpftrace 0.24 · <a href="reference.html#sources">출처와 검증 범위</a></span></footer></main></div><dialog class="search-dialog" id="search-dialog" aria-label="문서 검색"><div class="search-head"><input id="search-input" type="search" placeholder="프로브, 지연, count…" aria-label="검색어"><button class="search-close" type="button">닫기</button></div><div class="search-results" id="search-results" aria-live="polite"><p>제목·본문·코드에서 검색합니다. / 키로 열고 Esc로 닫습니다.</p></div></dialog></body></html>'''
    (ROOT/(slug+'.html')).write_text(body)
    plain=html.unescape(re.sub('<[^>]+>',' ',page['body']))
    plain=re.sub(r'\s+',' ',plain).strip()
    search.append(dict(url=slug+'.html',title=title,desc=desc,text=plain))
(ROOT/'assets'/'search-index.js').write_text('window.BPF_SEARCH_INDEX = '+json.dumps(search,ensure_ascii=False)+';\n')
(ROOT/'assets'/'favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="8" fill="#edf1f7"/><path d="M5 27h9V13h12v10h9" fill="none" stroke="#4658c8" stroke-width="3"/><circle cx="20" cy="13" r="4" fill="#d65338"/></svg>')
print(f'Built {len(P)} HTML pages and {len(list((ROOT/"examples").iterdir()))} example files.')
