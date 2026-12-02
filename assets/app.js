'use strict';
(() => {
  const $ = (q, root = document) => root.querySelector(q);
  const $$ = (q, root = document) => [...root.querySelectorAll(q)];
  const page = document.body.dataset.page;
  const chapterIds = $$('[data-chapter]').map(a => a.dataset.chapter);
  const storageKey = 'bpftrace-notes-completed-v2';
  // Preserve v1 reading records when a chapter is inserted into the learning order.
  const legacyChapters = ['index', 'first-run', 'how-it-works', 'language', 'probes', 'maps', 'latency', 'recipes', 'operations', 'reference'];
  const load = () => {
    try {
      const stored = localStorage.getItem(storageKey);
      const v = JSON.parse(stored ?? localStorage.getItem('bpftrace-notes-completed-v1') ?? '[]');
      if (!Array.isArray(v)) return [];
      const ids = stored === null ? v.filter(Number.isInteger).map(n => legacyChapters[n]) : v;
      return ids.filter(id => chapterIds.includes(id));
    } catch { return []; }
  };
  let completed = new Set(load());
  const save = () => { try { localStorage.setItem(storageKey, JSON.stringify([...completed])); } catch { /* Reading remains available without storage. */ } };
  function renderProgress() {
    $('#progress-text').textContent = `${completed.size} / ${chapterIds.length}개 장 읽음`;
    $('#progress-bar').style.width = `${completed.size / chapterIds.length * 100}%`;
    $$('[data-chapter]').forEach((a, n) => {
      const done = completed.has(a.dataset.chapter);
      a.classList.toggle('done', done);
      $('.num', a).textContent = done ? '✓' : String(n).padStart(2, '0');
      a.setAttribute('aria-label', `${String(n).padStart(2, '0')} ${a.querySelector('span:last-child').textContent}${done ? ', 읽음' : ''}`);
    });
    const done = completed.has(page);
    $('#mark-complete').textContent = done ? '읽음 표시됨 ✓' : '이 장 읽음 표시';
    $('#mark-complete').setAttribute('aria-pressed', String(done));
  }
  $('#mark-complete').addEventListener('click', () => { completed.has(page) ? completed.delete(page) : completed.add(page); save(); renderProgress(); });
  renderProgress();
  window.addEventListener('storage', e => { if (e.key === storageKey) { completed = new Set(load()); renderProgress(); } });
  function readingProgress() {
    const max = document.documentElement.scrollHeight - innerHeight;
    $('#reading-progress').style.width = `${max > 0 ? Math.min(100, scrollY / max * 100) : 0}%`;
  }
  window.addEventListener('scroll', readingProgress, { passive: true });
  window.addEventListener('resize', readingProgress); readingProgress();
  const sidebar = $('#sidebar'), shade = $('#mobile-shade'), menu = $('#menu-toggle'), workspace = $('.workspace');
  const mobile = matchMedia('(max-width: 900px)');
  function menuState(open, restore = true) {
    const isOpen = mobile.matches && open;
    sidebar.classList.toggle('open', isOpen); shade.classList.toggle('open', isOpen);
    menu.setAttribute('aria-expanded', String(isOpen));
    sidebar.inert = mobile.matches && !isOpen; workspace.inert = isOpen;
    document.body.style.overflow = isOpen ? 'hidden' : '';
    if (isOpen) $('.brand', sidebar).focus(); else if (restore && mobile.matches) menu.focus();
  }
  menu.addEventListener('click', () => menuState(!sidebar.classList.contains('open')));
  shade.addEventListener('click', () => menuState(false));
  mobile.addEventListener('change', () => menuState(false, false));
  menuState(false, false);
  sidebar.addEventListener('keydown', e => {
    if (e.key !== 'Tab' || !mobile.matches || !sidebar.classList.contains('open')) return;
    const focusables = $$('a,button', sidebar), first = focusables[0], last = focusables.at(-1);
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  const dialog = $('#search-dialog'), input = $('#search-input'), results = $('#search-results');
  const index = window.BPF_SEARCH_INDEX || [];
  function openSearch() { if (sidebar.classList.contains('open')) menuState(false, false); if (!dialog.open) dialog.showModal(); input.focus(); }
  $('.search-open').addEventListener('click', openSearch);
  $('.search-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', e => { if (e.target === dialog) { const r = dialog.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close(); } });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && sidebar.classList.contains('open')) menuState(false);
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.activeElement.isContentEditable) { e.preventDefault(); openSearch(); }
  });
  input.addEventListener('input', () => {
    const q = input.value.trim().toLocaleLowerCase(); results.replaceChildren();
    const help = text => { const p = document.createElement('p'); p.textContent = text; results.append(p); };
    if (!q) { help('제목·본문·코드에서 검색합니다. / 키로 열고 Esc로 닫습니다.'); return; }
    const words = q.split(/\s+/);
    const matches = index.filter(p => words.every(w => `${p.title} ${p.desc} ${p.text}`.toLocaleLowerCase().includes(w))).sort((a,b) => Number(b.title.toLocaleLowerCase().includes(q)) - Number(a.title.toLocaleLowerCase().includes(q)));
    help(`${matches.length}개 장을 찾았습니다.`);
    for (const p of matches) {
      const a = document.createElement('a'), title = document.createElement('strong'), desc = document.createElement('p');
      a.href = p.url; title.textContent = p.title;
      const pos = p.text.toLocaleLowerCase().indexOf(words[0]);
      desc.textContent = pos >= 0 ? `${pos > 30 ? '…' : ''}${p.text.slice(Math.max(0,pos-30),Math.max(0,pos-30)+135)}…` : p.desc;
      a.append(title, desc); results.append(a);
    }
  });
  $$('.copy').forEach(button => button.addEventListener('click', async () => {
    const text = $('code', button.closest('.codebox')).textContent;
    try {
      if (!navigator.clipboard || !window.isSecureContext) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(text); button.textContent = '복사됨 ✓';
      setTimeout(() => { button.textContent = '복사'; }, 1700);
    } catch {
      const range = document.createRange(); range.selectNodeContents($('code', button.closest('.codebox')));
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range); button.textContent = '선택됨 · 직접 복사';
    }
  }));
  $$('.quiz').forEach(quiz => {
    const correct = Number(quiz.dataset.answer), buttons = $$('.quiz-options button', quiz), feedback = $('.quiz-feedback', quiz);
    buttons.forEach(button => button.addEventListener('click', () => {
      buttons.forEach(b => { b.classList.remove('correct','wrong'); b.setAttribute('aria-pressed','false'); });
      const hit = Number(button.dataset.option) === correct;
      button.classList.add(hit ? 'correct' : 'wrong'); button.setAttribute('aria-pressed','true');
      feedback.textContent = `${hit ? '맞습니다.' : '다시 생각해 보세요.'} ${quiz.dataset.explain}`;
    }));
  });
  if ($('#pipeline')) {
    const steps = [
      ['분석: 무슨 의도로 쓴 코드인가?', '문법, 타입, 프로브 인자를 확인하고 내부 표현으로 바꿉니다. 존재하지 않는 필드나 맞지 않는 타입은 여기서 오류가 날 수 있습니다.'],
      ['컴파일: 커널이 실행할 코드로', 'LLVM을 통해 eBPF 바이트코드를 생성합니다. 사용자 공간의 bpftrace가 이 준비 작업을 담당합니다.'],
      ['검증·로드: 커널이 코드를 검사합니다', 'BPF 로드 요청을 받은 커널이 메모리 접근·타입·실행 경로 등을 검증합니다. 실패하면 프로그램을 연결할 수 없습니다. 지원 환경에서는 JIT로 기계어를 생성합니다.'],
      ['연결: 이벤트와 코드를 묶습니다', '검증된 프로그램을 tracepoint, 함수, 타이머 등 선택한 관측 지점에 붙입니다. 프로브 종류에 따라 연결 방식은 다릅니다.'],
      ['관측: 이벤트가 올 때마다 짧게 실행', '이벤트 발생 → 조건 검사 → 액션 실행 → 원래 실행을 계속합니다. BPF 맵의 요약이나 출력 이벤트를 사용자 공간의 bpftrace가 읽습니다.']
    ]; let current = 0;
    const setStep = n => { current = n; $$('#pipeline button').forEach((b,i) => { b.classList.toggle('active', i === n); b.setAttribute('aria-pressed', String(i === n)); }); const box = $('#pipeline-description'); box.replaceChildren(); const strong = document.createElement('strong'); strong.textContent = steps[n][0]; box.append(strong,document.createTextNode(steps[n][1])); $('#pipeline-next').textContent = n === 4 ? '처음 단계로' : '다음 단계 보기'; };
    $$('#pipeline button').forEach(b => b.addEventListener('click', () => setStep(Number(b.dataset.step))));
    $('#pipeline-next').addEventListener('click', () => setStep((current+1)%5));
  }
  if ($('#event-filter')) {
    const events = [{pid:4242,comm:'nginx'},{pid:900,comm:'bash'},{pid:4242,comm:'nginx'},{pid:8120,comm:'nginx'},{pid:215,comm:'python'},{pid:4242,comm:'worker'}];
    const render = () => {
      const mode = $('#event-filter').value; const accepted = events.filter(e => mode === 'all' || (mode === 'pid' ? e.pid === 4242 : e.comm === 'nginx'));
      $('#event-stream').replaceChildren(...events.map(e => { const el = document.createElement('div'); el.className = `event-chip ${accepted.includes(e) ? 'selected' : 'rejected'}`; const label = document.createElement('span'); label.textContent = e.comm; el.append(label,document.createElement('br'),document.createTextNode(`pid ${e.pid}`)); return el; }));
      $('#filter-output').textContent = `6개 중 ${accepted.length}개 통과 → @calls = ${accepted.length}`;
    }; $('#event-filter').addEventListener('change', render); render();
  }
  if ($('#probe-question')) {
    const answers = {
      open:['tracepoint부터 확인하세요.','명명된 시스템 호출 진입 이벤트를 찾고 -lv로 인자를 확인합니다. 실행 시도와 성공 여부는 구분하세요.',"sudo bpftrace -lv 'tracepoint:syscalls:sys_enter_openat'"],
      kernel:['fentry 또는 kprobe를 검토하세요.','BTF와 기능 지원이 있으면 타입 있는 fentry를, 그 외에는 가능한 kprobe 지점을 확인합니다. 함수명은 커널 버전에 의존합니다.',"sudo bpftrace -lv 'fentry:vfs_read'"],
      user:['uprobe로 실제 바이너리를 확인하세요.','경로·심볼·인라이닝을 확인합니다. 앱에 USDT 마커가 있다면 의미 있는 이벤트를 바로 관측할 수 있습니다.',"sudo bpftrace -l 'uprobe:/tmp/bt-demo:work'"],
      cpu:['profile 샘플링으로 시작하세요.','CPU별 주기 샘플에서 호출 스택을 집계합니다. 대상 PID를 필터링하고 충분한 표본 수를 확인하세요. 대기 시간 분석과는 목적이 다릅니다.',"profile:hz:49 /pid == 4242/ { @[ustack] = count(); }"],
      timer:['interval로 요약 시점을 정하세요.','한 주기마다 한 CPU에서 실행합니다. print·clear는 비동기이므로 정확한 구간 분리를 보장하지 않습니다.',"interval:s:5 { print(@calls); clear(@calls); }"]
    };
    const render = () => { const a = answers[$('#probe-question').value], box = $('#probe-answer'), strong = document.createElement('strong'); strong.textContent = a[0]; box.replaceChildren(strong,document.createTextNode(a[1])); $('#probe-command').textContent = a[2]; };
    $('#probe-question').addEventListener('change', render); render();
  }
  if ($('#map-mode')) {
    const events = [['nginx',128],['nginx',4096],['bash',64],['python',1024],['nginx',256],['python',2048],['bash',128],['nginx',8192]];
    let processed = 0;
    const fmt = n => Number.isInteger(n) ? n.toLocaleString() : n.toFixed(1);
    function render() {
      const mode = $('#map-mode').value, totals = {};
      for (const [key,bytes] of events.slice(0,processed)) { totals[key] ||= {count:0,sum:0}; totals[key].count++; totals[key].sum += bytes; }
      const values = Object.entries(totals).map(([key,v]) => [key, mode === 'count' ? v.count : mode === 'sum' ? v.sum : v.sum/v.count]);
      const max = Math.max(1,...values.map(v => v[1])); const chart = $('#map-chart'); chart.replaceChildren();
      for (const [key,value] of values) { const row = document.createElement('div'); row.className='bar-row'; const name = document.createElement('span'), track = document.createElement('div'), fill = document.createElement('div'), val = document.createElement('span'); name.textContent=key; track.className='bar-track'; fill.className='bar-fill'; fill.style.width=`${value/max*100}%`; track.append(fill); val.textContent=fmt(value); row.append(name,track,val); chart.append(row); }
      chart.className='bar-chart';
      $('#map-event').textContent = processed < events.length ? `다음 이벤트: ${events[processed][0]}, ${events[processed][1].toLocaleString()} bytes` : '모든 가상 이벤트를 처리했습니다.';
      $('#map-summary').textContent = `${processed} / 8개 처리 · ${values.length}개 키 · 단위: ${mode === 'count' ? 'calls' : 'bytes'}${mode === 'avg' ? ' · 평균은 표시할 때 소수 첫째 자리까지 표현' : ''}`;
      $('#map-add').disabled=processed === events.length;
    }
    $('#map-add').addEventListener('click', () => { if (processed < events.length) processed++; render(); });
    $('#map-reset').addEventListener('click', () => { processed=0; render(); });
    $('#map-mode').addEventListener('change',render); render();
  }
  if ($('#latency-range')) {
    const render = () => {
      const us = Number($('#latency-range').value), lower = 2 ** Math.floor(Math.log2(us));
      $('#latency-value').textContent = `${us.toLocaleString()} μs`;
      $('#latency-span').style.width=`${Math.max(0.5,us/2000*100)}%`; $('#latency-span').textContent=us >= 500 ? `${us} μs` : ''; 
      $('#latency-math').textContent = `(${(1e9+us*1000).toLocaleString()} ns − 1,000,000,000 ns) / 1,000 = ${us.toLocaleString()} μs`;
      const small = document.createElement('small'); small.textContent='μs 버킷에 1건 추가'; $('#latency-bucket').replaceChildren(document.createTextNode(`[${lower.toLocaleString()}, ${(lower*2).toLocaleString()}) `),small);
    }; $('#latency-range').addEventListener('input',render); render();
  }
  if ($('#event-rate')) {
    const render = () => {
      const rate = Number($('#event-rate').value), cost = Number($('#event-cost').value), ns = rate*cost, ms=ns/1e6, percent=ns/1e9*100;
      $('#rate-label').textContent=`${rate.toLocaleString()} events/s`;
      const small=document.createElement('small'); small.textContent=`ms/s · 단일 CPU 시간의 ${Number(percent.toFixed(1))}%`;
      $('#cost-metric').replaceChildren(document.createTextNode(`${Number(ms.toFixed(1)).toLocaleString()} `),small);
      $('#cost-bar').style.width=`${Math.min(100,percent)}%`;
      $('#cost-detail').textContent=`${rate.toLocaleString()} × ${cost.toLocaleString()} ns = ${ns.toLocaleString()} ns/s${percent > 100 ? ' · 여러 CPU에 걸친 시간의 합은 단일 CPU 시간 100%를 넘을 수 있습니다.' : ''}`;
    }; $('#event-rate').addEventListener('input',render); $('#event-cost').addEventListener('change',render); render();
  }
})();
