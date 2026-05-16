let isDark = localStorage.getItem('theme') !== 'light';
let msgCount = 0;
let conversations = [];
let reactions = window.api.readMemJSON('reactions.json') || {};
let activePage = 'chat';
let lastWave = false;
let currentStatus = 'idle';

// Theme Initialization
function applyTheme() {
  document.documentElement.className = isDark ? '' : 'light';
  document.getElementById('theme-icon').innerHTML = isDark
    ? `<path d="M10.47 7.85A4.5 4.5 0 014.15 1.53a4.5 4.5 0 100 9 4.49 4.49 0 006.32-2.68z"/>`
    : `<circle cx="6" cy="6" r="2"/><g stroke="currentColor" stroke-width="1.3" stroke-linecap="round"><line x1="6" y1=".5" x2="6" y2="2.5"/><line x1="6" y1="9.5" x2="6" y2="11.5"/><line x1=".5" y1="6" x2="2.5" y2="6"/><line x1="9.5" y1="6" x2="11.5" y2="6"/><line x1="2.05" y1="2.05" x2="3.46" y2="3.46"/><line x1="8.54" y1="8.54" x2="9.95" y2="9.95"/><line x1="9.95" y1="2.05" x2="8.54" y2="3.46"/><line x1="3.46" y1="8.54" x2="2.05" y2="9.95"/></g>`;
}
applyTheme();
document.getElementById('theme-btn').onclick = () => { isDark = !isDark; localStorage.setItem('theme', isDark ? 'dark' : 'light'); applyTheme(); };

// Set Greeting
(function(){
  const h = new Date().getHours();
  const saved = window.api.readMemJSON('user_settings.json') || {};
  const name = saved.user_name || 'Jayan';
  document.getElementById('greeting').textContent =
    h<5?`Still up, ${name}?`:h<12?`Good morning, ${name}.`:
    h<17?`Good afternoon, ${name}.`:h<21?`Good evening, ${name}.`:`Good night, ${name}.`;
})();

// Clock
function tickClock(){
  const n=new Date();
  const days=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const mons=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  document.getElementById('clock-time').textContent=String(n.getHours()).padStart(2,'0')+':'+String(n.getMinutes()).padStart(2,'0');
  document.getElementById('clock-date').textContent=mons[n.getMonth()]+' '+n.getDate()+', '+n.getFullYear();
  document.getElementById('clock-day').textContent=days[n.getDay()];
  const fmtTZ = tz => n.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit',hour12:true,timeZone:tz});
  const india = document.getElementById('cz-india');
  const canada = document.getElementById('cz-canada');
  if (india) india.textContent = fmtTZ('Asia/Kolkata');
  if (canada) canada.textContent = fmtTZ('America/Toronto');
}
tickClock(); setInterval(tickClock, 10000);

// Custom Model Selector
const modelPill = document.getElementById('model-pill');
const modelMenu = document.getElementById('model-menu');
const modelPillName = modelPill.querySelector('.mp-name');
const modelPillDot = modelPill.querySelector('.mp-dot');
const stModelBtn = document.getElementById('st-model');
const stModelName = stModelBtn?.querySelector('.st-model-name');
const stModelDot = stModelBtn?.querySelector('.st-model-dot');

let prefs = window.api.readMemJSON('preferences.json') || {};
if (!prefs.llm_model) {
  prefs.llm_model = 'gpt-4o-mini';
  window.api.writeMemJSON('preferences.json', prefs);
}

const MODEL_SHORT = {
  'claude-sonnet-4-6': 'Sonnet 4.6',
  'claude-opus-4-7': 'Opus 4.7',
  'claude-haiku-4-5-20251001': 'Haiku 4.5',
  'gpt-4o': 'GPT-4o',
  'gpt-4o-mini': 'GPT-4o Mini',
  'o1': 'o1',
  'o1-mini': 'o1 Mini'
};
const MODEL_DOT_COLOR = {
  'claude-sonnet-4-6': 'var(--vi)',
  'claude-opus-4-7': 'var(--rd)',
  'claude-haiku-4-5-20251001': 'var(--gr)',
  'gpt-4o': 'var(--cy)',
  'gpt-4o-mini': 'var(--gr)',
  'o1': 'var(--am)',
  'o1-mini': 'var(--am)'
};

function applyModelUI(modelId) {
  const item = modelMenu.querySelector(`[data-model="${modelId}"]`);
  const fullName = item?.querySelector('.mm-name')?.textContent || modelId;
  modelPillName.textContent = fullName;
  modelPillDot.style.background = MODEL_DOT_COLOR[modelId] || 'var(--accent-primary)';
  if (stModelName) stModelName.textContent = MODEL_SHORT[modelId] || modelId;
  if (stModelDot) stModelDot.style.background = MODEL_DOT_COLOR[modelId] || 'var(--accent-primary)';
  modelMenu.querySelectorAll('.mm-item').forEach(b => b.classList.toggle('active', b.dataset.model === modelId));
}
applyModelUI(prefs.llm_model);

function openModelMenu() {
  modelMenu.hidden = false;
  modelPill.classList.add('open');
}
function closeModelMenu() {
  modelMenu.hidden = true;
  modelPill.classList.remove('open');
}

modelPill.addEventListener('click', e => {
  e.stopPropagation();
  if (modelMenu.hidden) openModelMenu(); else closeModelMenu();
});
stModelBtn?.addEventListener('click', e => {
  e.stopPropagation();
  if (modelMenu.hidden) openModelMenu(); else closeModelMenu();
});
modelMenu.addEventListener('click', e => {
  const item = e.target.closest('.mm-item');
  if (!item) return;
  const modelId = item.dataset.model;
  prefs.llm_model = modelId;
  window.api.writeMemJSON('preferences.json', prefs);
  applyModelUI(modelId);
  closeModelMenu();
  toast(`Switched to ${item.querySelector('.mm-name').textContent}`);
});
document.addEventListener('click', e => {
  if (!modelMenu.hidden && !modelMenu.contains(e.target) && !modelPill.contains(e.target) && !stModelBtn?.contains(e.target)) {
    closeModelMenu();
  }
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !modelMenu.hidden) closeModelMenu(); });

// Window controls
document.getElementById('min-btn').onclick = () => window.api.send('minimize-window');
document.getElementById('max-btn').onclick = () => window.api.send('maximize-window');
document.getElementById('close-btn').onclick = () => window.api.send('close-window');
document.getElementById('stop-btn').onclick = () => { window.api.send('stop-speaking'); };

function toggleListen() {
  const isListening = currentStatus === 'active' || currentStatus === 'listening';
  if (isListening) {
    window.api.send('stop-speaking');
    toast('Stopped.');
  } else {
    window.api.send('trigger-listen');
    toast('Listening…');
  }
}

let _transcribing = false;

function startSpeechInput() {
  if (_transcribing) return;
  _transcribing = true;
  const micBtn = document.getElementById('mic-chat');
  micBtn.classList.add('mic-active');
  toast('Listening…');
  window.api.send('trigger-transcribe');
}

window.api.on('transcript', (text) => {
  _transcribing = false;
  const micBtn = document.getElementById('mic-chat');
  micBtn.classList.remove('mic-active');
  const input = document.getElementById('user-input');
  input.value = (input.value ? input.value + ' ' : '') + text;
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 160) + 'px';
  // Auto-send: voice-first UX means no manual Enter press
  if (text && text.trim() && typeof send === 'function') {
    setTimeout(() => send(), 80);
  } else {
    input.focus();
  }
});

document.getElementById('mic-chat').addEventListener('click', startSpeechInput);
document.getElementById('mic-nav').onclick = toggleListen;
document.getElementById('new-chat-btn').onclick = () => newConversation();

// Navigation
document.getElementById('sidebar').addEventListener('click', e => {
  const btn = e.target.closest('.nav-btn[data-page]');
  if (!btn) return;
  switchPage(btn.dataset.page);
});

function switchPage(name) {
  activePage = name;
  document.querySelectorAll('.nav-btn[data-page]').forEach(b => b.classList.toggle('on', b.dataset.page === name));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('on', p.id === `page-${name}`));
  document.getElementById('waveform').classList.toggle('on', name === 'chat' && lastWave);
  if(name === 'dashboard') loadDashboard();
  if(name === 'conversations') loadConversations();
  if(name === 'costs') loadCosts();
  if(name === 'settings') loadSettings();
}

// Quick Actions
document.getElementById('quick-grid').addEventListener('click', e => {
  const btn = e.target.closest('.qa'); if(!btn) return;
  switchPage('chat');
  document.getElementById('user-input').value = btn.dataset.q;
  send();
});

// Chat Logic
function el(tag, cls) { const e = document.createElement(tag); if(cls) e.className = cls; return e; }
function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function fmt(ts) { return new Date(ts).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}); }

// Markdown + syntax highlighting
if (window.marked) {
  marked.setOptions({ breaks: true, gfm: true });
}

function renderMarkdown(bubble, text) {
  if (!window.marked) { bubble.textContent = text; return; }
  bubble.innerHTML = marked.parse(text || '');
  // Highlight code blocks
  if (window.hljs) {
    bubble.querySelectorAll('pre code').forEach(block => {
      try { hljs.highlightElement(block); } catch(_) {}
    });
  }
  // Wrap each <pre> with copy button
  bubble.querySelectorAll('pre').forEach(pre => {
    if (pre.parentElement && pre.parentElement.classList.contains('code-wrap')) return;
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    const btn = document.createElement('button');
    btn.className = 'copy-btn';
    btn.textContent = 'Copy';
    btn.onclick = () => {
      const code = pre.querySelector('code');
      navigator.clipboard.writeText(code ? code.innerText : pre.innerText);
      btn.textContent = 'Copied!';
      setTimeout(() => { btn.textContent = 'Copy'; }, 1500);
    };
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(btn);
    wrap.appendChild(pre);
  });
  // Open links in external browser
  bubble.querySelectorAll('a[href]').forEach(a => {
    a.setAttribute('target', '_blank');
    a.setAttribute('rel', 'noopener');
  });
}

function addMessage(role, text, ts=Date.now()) {
  if(activePage !== 'chat') switchPage('chat');
  if(msgCount === 0) {
    document.getElementById('welcome').style.display = 'none';
  }
  msgCount++;

  const scroll = document.getElementById('chat-scroll');
  const typing = document.getElementById('typing');
  const id = `m${Date.now()}_${msgCount}`;
  conversations.push({ role, text, ts, id });

  const mg = el('div', `mg ${role}`);
  mg.dataset.msgId = id;
  const inner = el('div', 'mg-inner');
  const av = el('div', `av ${role==='aria'?'aa':'ua'}`); av.textContent = role==='aria'?'A':'Y';
  const content = el('div', 'msg-content');
  const roleName = el('span', 'role-name'); roleName.textContent = role==='aria' ? 'JARVIS' : 'You';

  const bub = el('div', 'bubble');
  if (role === 'aria') {
    renderMarkdown(bub, text);
  } else {
    bub.textContent = text;
  }

  content.append(roleName, bub);

  if (role === 'user') {
    const actions = el('div', 'msg-actions');
    const editBtn = el('button', 'msg-edit-btn');
    editBtn.title = 'Edit and resend';
    editBtn.innerHTML = `<svg width="11" height="11" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 1.5l2 2L3.5 10.5l-2.5.5.5-2.5L8.5 1.5z"/></svg> Edit`;
    editBtn.onclick = (e) => { e.stopPropagation(); editMessage(id); };
    actions.appendChild(editBtn);
    content.appendChild(actions);
  }

  inner.append(av, content);
  mg.appendChild(inner);

  scroll.insertBefore(mg, typing);
  scroll.scrollTop = scroll.scrollHeight;
  typing.classList.remove('show');
}

function editMessage(msgId) {
  const idx = conversations.findIndex(m => m.id === msgId);
  if (idx === -1) return;
  const originalText = conversations[idx].text;

  // Remove that message and everything after it from the DOM
  const scroll = document.getElementById('chat-scroll');
  let removing = false;
  for (const mg of Array.from(scroll.querySelectorAll('.mg[data-msg-id]'))) {
    if (mg.dataset.msgId === msgId) removing = true;
    if (removing) mg.remove();
  }

  // Trim conversations and message count
  conversations.splice(idx);
  msgCount = conversations.length;
  if (msgCount === 0) document.getElementById('welcome').style.display = '';

  // Tell Python to trim its history to match
  window.api.send('user-message', `__truncate__:${idx}`);

  // Pre-fill the input
  const input = document.getElementById('user-input');
  input.value = originalText;
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 160) + 'px';
  if (activePage !== 'chat') switchPage('chat');
  input.focus();
  input.setSelectionRange(input.value.length, input.value.length);
  toast('Edit your message and send');
}

// ── File attachment (multi-file) ──────────────────────────────────────────────
let pendingFiles = [];

document.getElementById('attach-btn').onclick = () => document.getElementById('file-picker').click();

document.getElementById('file-picker').addEventListener('change', function() {
  for (const file of this.files) {
    const p = (window.api.getFilePath && window.api.getFilePath(file)) || file.path || '';
    if (!p) { toast('Could not resolve file path: ' + file.name); continue; }
    pendingFiles.push({
      name: file.name,
      path: p,
      ext: (file.name.split('.').pop() || '').toLowerCase()
    });
  }
  renderAttachBar();
  this.value = '';
});

function renderAttachBar() {
  const bar = document.getElementById('attach-bar');
  if (!pendingFiles.length) { bar.hidden = true; bar.innerHTML = ''; return; }
  bar.hidden = false;
  bar.innerHTML = pendingFiles.map((f, i) => {
    const icon = FICONS[f.ext] || '📎';
    return `<div class="attach-chip">
      <span class="attach-chip-icon">${icon}</span>
      <span class="attach-chip-name" title="${esc(f.name)}">${esc(f.name)}</span>
      <button class="attach-chip-remove" onclick="removePendingFile(${i})" title="Remove">✕</button>
    </div>`;
  }).join('');
}

function removePendingFile(idx) {
  pendingFiles.splice(idx, 1);
  renderAttachBar();
}

function clearPendingFiles() { pendingFiles = []; renderAttachBar(); }

function send() {
  const inp = document.getElementById('user-input');
  const txt = inp.value.trim();
  if (!txt && !pendingFiles.length) return;
  inp.value = ''; inp.style.height = 'auto';

  const ib = document.getElementById('input-box');
  if (ib) { ib.classList.add('spring'); setTimeout(() => ib.classList.remove('spring'), 150); }

  if (pendingFiles.length) {
    const fileLine = pendingFiles
      .map(f => (FICONS[f.ext] || '📎') + ' ' + f.name)
      .join('\n');
    const displayText = (txt ? txt + '\n\n' : '') + fileLine;
    addMessage('user', displayText);
    document.getElementById('typing').classList.add('show');
    document.getElementById('chat-scroll').scrollTop = 9e9;
    const paths = pendingFiles.map(f => f.path).join('|');
    window.api.send('user-message', `__files__:${paths}||${txt}`);
    clearPendingFiles();
  } else {
    addMessage('user', txt);
    document.getElementById('typing').classList.add('show');
    document.getElementById('chat-scroll').scrollTop = 9e9;
    window.api.send('user-message', txt);
  }
}

document.getElementById('send-btn').onclick = send;
document.getElementById('user-input').addEventListener('keydown', e => {
  if(e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); }
});
document.getElementById('chip-groups')?.addEventListener('click', e => {
  const c = e.target.closest('.chip'); if(!c) return;
  document.getElementById('user-input').value = c.dataset.q; send();
});

// IPC Listeners
window.api.on('reply', text => {
  document.getElementById('typing').classList.remove('show');
  addMessage('aria', text);
  updateLastTokens();
});

// Streaming reply handlers
let _streamBubble = null;
let _streamText = '';
let _streamRenderTimer = null;

function _renderStreamMarkdown() {
  if (!_streamBubble) return;
  renderMarkdown(_streamBubble, _streamText);
  document.getElementById('chat-scroll').scrollTop = 9e9;
}

window.api.on('reply-chunk', delta => {
  if (!_streamBubble) {
    document.getElementById('typing').classList.remove('show');
    // Build a fresh assistant message with an empty bubble that we'll fill
    addMessage('aria', '');
    // The newest .mg.aria .bubble belongs to the message we just appended
    const bubbles = document.querySelectorAll('.mg.aria .bubble');
    _streamBubble = bubbles[bubbles.length - 1];
    _streamText = '';
  }
  _streamText += delta;
  // Throttle re-renders so markdown parsing doesn't run on every token
  if (!_streamRenderTimer) {
    _streamRenderTimer = setTimeout(() => {
      _streamRenderTimer = null;
      _renderStreamMarkdown();
    }, 80);
  }
});

window.api.on('reply-end', () => {
  if (_streamRenderTimer) { clearTimeout(_streamRenderTimer); _streamRenderTimer = null; }
  if (_streamBubble) _renderStreamMarkdown();
  // Also update the in-memory conversations array's last entry with the final text
  if (conversations.length && conversations[conversations.length - 1].role === 'aria') {
    conversations[conversations.length - 1].text = _streamText;
  }
  _streamBubble = null;
  _streamText = '';
  updateLastTokens();
});

function updateLastTokens() {
  try {
    const data = window.api.readMemJSON('api_costs.json') || [];
    const last = [...data].reverse().find(r => r.input_tokens != null);
    const tokEl = document.getElementById('st-tokens');
    const divEl = document.getElementById('st-divider');
    if (!tokEl || !last) return;
    tokEl.textContent = `${(last.input_tokens||0).toLocaleString()} → ${(last.output_tokens||0).toLocaleString()} tok`;
    tokEl.hidden = false;
    if (divEl) divEl.hidden = false;
  } catch(_) {}
}
updateLastTokens();

window.api.on('status', state => {
  currentStatus = state;
  const sMap = {
    idle: {txt: 'Waiting for wake word…', dot: '', wave: false},
    thinking: {txt: 'Thinking…', dot: 'vi', wave: false},
    speaking: {txt: 'Speaking', dot: 'cy', wave: false},
    active: {txt: 'Listening…', dot: 'gr', wave: true},
    listening: {txt: 'Listening…', dot: 'gr', wave: true},
    listening_wake: {txt: 'Waiting for wake word…', dot: '', wave: false}
  };
  const s = sMap[state] || {txt: state, dot: '', wave: false};
  document.getElementById('st-txt').textContent = s.txt;
  document.getElementById('st-dot').className = s.dot;
  lastWave = s.wave;
  document.getElementById('waveform').classList.toggle('on', s.wave && activePage === 'chat');
  if(window.miniOrb) window.miniOrb.setState(state === 'listening_wake' ? 'idle' : state);
  // Drive the CSS metaball welcome orb via body class
  ['aria-idle','aria-listening','aria-active','aria-thinking','aria-speaking'].forEach(c => document.body.classList.remove(c));
  const _orbState = state === 'listening_wake' ? 'idle' : state;
  document.body.classList.add('aria-' + _orbState);

  const isListening = state === 'active' || state === 'listening';
  document.getElementById('mic-nav').classList.toggle('mic-active', isListening);

  if (state === 'idle' && _transcribing) {
    _transcribing = false;
    document.getElementById('mic-chat').classList.remove('mic-active');
  }
});

window.api.on('shortcut-listen', () => {
  if(activePage !== 'chat') switchPage('chat');
  toast('Listening...');
});

// Utility
function toast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('on');
  setTimeout(() => t.classList.remove('on'), 2500);
}

function newConversation() {
  document.getElementById('chat-scroll').querySelectorAll('.mg').forEach(n => n.remove());
  msgCount = 0; conversations = [];
  _selectedConvKey = null;
  document.getElementById('welcome').style.display = '';
  window.api.send('user-message', '__new_chat__');
  toast('New Chat Started');
  // Refresh sidebar after Python archives the previous chat
  setTimeout(() => {
    if (document.getElementById('history-toggle')?.classList.contains('open')) {
      loadSidebarHistory();
    }
  }, 350);
}

function loadDashboard(){
  tickClock();
  try {
    const data = window.api.readMemJSON('api_costs.json') || [];
    const today = new Date().toISOString().slice(0,10);
    const tod = data.filter(r => (r.ts||'').startsWith(today));
    document.getElementById('d-cost').textContent = '$'+tod.reduce((s,r)=>s+(r.cost_usd||0),0).toFixed(4);
    document.getElementById('d-calls').textContent = tod.length;
    renderSpendSparkline(data);
  } catch(_){}
  document.getElementById('d-msgs').textContent = msgCount;
  try {
    const hist = window.api.readMemJSON('conversation_history.json') || [];
    const cols = ['vi','cy','gr','am'];
    const ra = document.getElementById('recent-list');
    const recent = hist.slice(-5).reverse();
    if(!recent.length) { ra.innerHTML = `<div class="empty" style="padding:16px; color:var(--text-dim)"><div class="ei" style="font-size:24px; margin-bottom:8px">💬</div>No activity yet</div>`; return; }
    ra.innerHTML = recent.map((m,i)=>`<div class="ra" style="display:flex; align-items:center; gap:12px; padding:10px; background:var(--glass-bg); border:1px solid var(--glass-border); border-radius:var(--r-s); margin-bottom:6px;">
      <div class="ra-dot" style="width:8px; height:8px; border-radius:50%; background:var(--${cols[i%cols.length]})"></div>
      <div class="ra-txt" style="flex:1; font-size:13px; color:var(--text-main); white-space:nowrap; overflow:hidden; text-overflow:ellipsis">${esc((m.role==='assistant'?'JARVIS':'You')+': '+(m.content||'').slice(0,55)+((m.content||'').length>55?'…':''))}</div>
      <div class="ra-t" style="font-size:11px; color:var(--text-muted)">${m.ts?fmt(m.ts):''}</div>
    </div>`).join('');
  } catch(_){}
}

let savedSessions = []; // [{messages, filename, isActive}]
function loadConversations(filter=''){
  const list = document.getElementById('conv-list');

  // Build sessions from archived files (each file = one session)
  const archiveFiles = window.api.listConvFiles ? window.api.listConvFiles() : [];
  const allSessions = archiveFiles.map(filename => {
    const msgs = window.api.readConvFile(filename) || [];
    return { messages: msgs, filename, isActive: false };
  });

  // Add active conversation, split by 30-min gaps
  const active = window.api.readMemJSON('conversation_history.json') || [];
  let cur = [];
  for(let i=0; i<active.length; i++){
    if(cur.length && active[i].ts && cur[cur.length-1].ts && (new Date(active[i].ts)-new Date(cur[cur.length-1].ts))>1800000){
      allSessions.push({ messages: cur, filename: null, isActive: false });
      cur = [];
    }
    cur.push(active[i]);
  }
  if(cur.length) allSessions.push({ messages: cur, filename: null, isActive: true });

  // Sort newest first by first message timestamp
  allSessions.sort((a,b)=>{
    const ta = a.messages[0]&&a.messages[0].ts ? new Date(a.messages[0].ts) : 0;
    const tb = b.messages[0]&&b.messages[0].ts ? new Date(b.messages[0].ts) : 0;
    return tb - ta;
  });
  savedSessions = allSessions;

  const f = filter.toLowerCase();
  const filtered = f ? allSessions.filter(s=>s.messages.some(m=>(m.content||'').toLowerCase().includes(f))) : allSessions;

  if(!filtered.length){
    list.innerHTML = `<div class="empty" style="text-align:center; padding:40px; color:var(--text-dim)"><div class="ei" style="font-size:32px; margin-bottom:12px">💬</div>${filter?'No conversations match "'+esc(filter)+'"':'No conversations yet.<br>Start chatting with ARIA!'}</div>`;
    return;
  }

  list.innerHTML = filtered.map((session,idx)=>{
    const sidx = allSessions.indexOf(session);
    const first = session.messages.find(m=>m.role==='user');
    const lastMsg = session.messages[session.messages.length-1];
    const title = first?(first.content||'').slice(0,60)+((first.content||'').length>60?'…':''):'Conversation';
    const preview = lastMsg&&lastMsg.role==='assistant'?(lastMsg.content||'').slice(0,80)+((lastMsg.content||'').length>80?'…':''):'';
    const ts = session.messages[0]&&session.messages[0].ts?new Date(session.messages[0].ts).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):'';
    const count = session.messages.length;
    const activeBadge = session.isActive ? `<span style="font-size:10px;background:var(--accent-primary);color:#fff;padding:1px 6px;border-radius:8px;margin-left:6px">active</span>` : '';
    const deleteBtn = !session.isActive && session.filename ? `<button class="conv-del" data-sidx="${sidx}" title="Delete" style="background:none;border:none;cursor:pointer;color:var(--text-dim);font-size:14px;padding:2px 4px;margin-left:4px" onclick="event.stopPropagation();deleteConvSession(${sidx})">✕</button>` : '';
    return `<div class="conv-card" data-sidx="${sidx}" style="cursor:pointer">
      <div class="conv-title" style="display:flex;align-items:center">${esc(title)}${activeBadge}</div>
      ${preview?`<div class="conv-preview">${esc(preview)}</div>`:''}
      <div class="conv-meta" style="display:flex;align-items:center;justify-content:space-between">
        <span class="conv-time">${ts}</span>
        <span style="display:flex;align-items:center;gap:4px"><span class="conv-count">${count} msg${count!==1?'s':''}</span>${deleteBtn}</span>
      </div>
    </div>`;
  }).join('');

  list.querySelectorAll('.conv-card').forEach(card=>{
    card.onclick = ()=>{
      const sidx = parseInt(card.dataset.sidx);
      const session = savedSessions[sidx];
      if(!session) return;
      document.getElementById('chat-scroll').querySelectorAll('.mg').forEach(n=>n.remove());
      msgCount = 0; conversations = [];
      document.getElementById('welcome').style.display = 'none';
      session.messages.forEach(m=>{
        const role = m.role==='assistant'?'aria':'user';
        addMessage(role, m.content||'', m.ts?new Date(m.ts).getTime():Date.now());
      });
      switchPage('chat');
      toast('Conversation loaded');
    };
  });
}

function deleteConvSession(sidx){
  const session = savedSessions[sidx];
  if(!session || !session.filename) return;
  if(!confirm('Delete this conversation?')) return;
  window.api.deleteConvFile(session.filename);
  loadConversations(document.getElementById('conv-search')&&document.getElementById('conv-search').value||'');
  toast('Conversation deleted');
}

// ── Sidebar History Dropdown ──────────────────────────────────────────────
function getConvMeta() { return window.api.readMemJSON('conversations_meta.json') || {}; }
function setConvMeta(meta) { window.api.writeMemJSON('conversations_meta.json', meta); }

function defaultConvName(messages) {
  const firstUser = messages.find(m => m.role === 'user');
  if (!firstUser) return 'New conversation';
  const text = (firstUser.content || '').replace(/\s+/g, ' ').trim();
  return text.slice(0, 40) + (text.length > 40 ? '…' : '') || 'New conversation';
}

let _selectedConvKey = null;

function loadSidebarHistory() {
  const container = document.getElementById('sidebar-history');
  if (!container) return;

  const meta = getConvMeta();
  const archiveFiles = (window.api.listConvFiles ? window.api.listConvFiles() : []);

  const items = archiveFiles.map(filename => {
    const messages = window.api.readConvFile(filename) || [];
    const m = meta[filename] || {};
    return {
      key: filename,
      name: m.name || defaultConvName(messages),
      pinned: !!m.pinned,
      ts: messages[0] && messages[0].ts ? new Date(messages[0].ts).getTime() : 0,
    };
  });

  items.sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    return b.ts - a.ts;
  });

  const active = window.api.readMemJSON('conversation_history.json') || [];
  const hasActive = active.length > 0;

  let html = '';
  if (hasActive) {
    const activeName = defaultConvName(active);
    const sel = _selectedConvKey === '_active' ? ' selected' : '';
    html += `<div class="sb-conv${sel}" data-key="_active">
      <span class="sb-conv-name" title="${esc(activeName)}">${esc(activeName)}</span>
      <span class="sb-conv-tag">current</span>
    </div>`;
  }

  for (const item of items) {
    const sel = _selectedConvKey === item.key ? ' selected' : '';
    const pin = item.pinned ? `<span class="sb-conv-pin">📌</span>` : '';
    html += `<div class="sb-conv${sel}" data-key="${esc(item.key)}">
      ${pin}<span class="sb-conv-name" title="${esc(item.name)}">${esc(item.name)}</span>
      <button class="sb-conv-menu" data-key="${esc(item.key)}" title="More">⋯</button>
    </div>`;
  }

  if (!hasActive && !items.length) {
    html = '<div class="sb-conv-empty">No conversations yet</div>';
  }

  container.innerHTML = html;

  container.querySelectorAll('.sb-conv').forEach(elNode => {
    elNode.onclick = e => {
      if (e.target.closest('.sb-conv-menu')) return;
      const key = elNode.dataset.key;
      _selectedConvKey = key;
      if (key === '_active') {
        const activeMsgs = window.api.readMemJSON('conversation_history.json') || [];
        loadConvIntoChat(activeMsgs);
      } else {
        const messages = window.api.readConvFile(key) || [];
        loadConvIntoChat(messages);
      }
      container.querySelectorAll('.sb-conv').forEach(n => n.classList.remove('selected'));
      elNode.classList.add('selected');
    };
  });

  container.querySelectorAll('.sb-conv-menu').forEach(btn => {
    btn.onclick = e => {
      e.stopPropagation();
      openConvMenu(btn, btn.dataset.key);
    };
  });
}

function loadConvIntoChat(messages) {
  document.getElementById('chat-scroll').querySelectorAll('.mg').forEach(n => n.remove());
  msgCount = 0; conversations = [];
  document.getElementById('welcome').style.display = messages.length ? 'none' : '';
  messages.forEach(m => {
    const role = m.role === 'assistant' ? 'aria' : 'user';
    addMessage(role, m.content || '', m.ts ? new Date(m.ts).getTime() : Date.now());
  });
  switchPage('chat');
}

function openConvMenu(anchor, key) {
  document.querySelectorAll('.sb-conv-popup').forEach(p => p.remove());

  const meta = getConvMeta();
  const isPinned = meta[key] && meta[key].pinned;

  const popup = document.createElement('div');
  popup.className = 'sb-conv-popup';
  popup.innerHTML = `
    <button data-act="rename">Rename</button>
    <button data-act="pin">${isPinned ? 'Unpin' : 'Pin'}</button>
    <button data-act="delete">Delete</button>
  `;
  document.body.appendChild(popup);

  const r = anchor.getBoundingClientRect();
  popup.style.top = (r.bottom + 4) + 'px';
  requestAnimationFrame(() => {
    popup.style.left = (r.right - popup.offsetWidth) + 'px';
  });

  popup.onclick = e => {
    const btn = e.target.closest('button[data-act]');
    if (!btn) return;
    const act = btn.dataset.act;
    popup.remove();
    if (act === 'rename') startConvRename(key);
    else if (act === 'pin') toggleConvPin(key);
    else if (act === 'delete') deleteConvFromSidebar(key);
  };

  setTimeout(() => {
    const closer = e => {
      if (!popup.contains(e.target)) {
        popup.remove();
        document.removeEventListener('click', closer);
      }
    };
    document.addEventListener('click', closer);
  }, 0);
}

function startConvRename(key) {
  const item = document.querySelector(`.sb-conv[data-key="${CSS.escape(key)}"] .sb-conv-name`);
  if (!item) return;
  const oldText = item.textContent || '';
  const input = document.createElement('input');
  input.type = 'text'; input.value = oldText; input.className = 'sb-conv-edit';
  item.replaceWith(input);
  input.focus(); input.select();

  const finish = (commit) => {
    const newName = input.value.trim();
    if (commit && newName && newName !== oldText) {
      const meta = getConvMeta();
      if (!meta[key]) meta[key] = {};
      meta[key].name = newName;
      setConvMeta(meta);
    }
    loadSidebarHistory();
  };
  input.onkeydown = e => {
    if (e.key === 'Enter') { e.preventDefault(); finish(true); }
    else if (e.key === 'Escape') { e.preventDefault(); finish(false); }
  };
  input.onblur = () => finish(true);
}

function toggleConvPin(key) {
  const meta = getConvMeta();
  if (!meta[key]) meta[key] = {};
  meta[key].pinned = !meta[key].pinned;
  setConvMeta(meta);
  loadSidebarHistory();
  toast(meta[key].pinned ? 'Pinned' : 'Unpinned');
}

function deleteConvFromSidebar(key) {
  if (!confirm('Delete this conversation?')) return;
  if (key === '_active') {
    window.api.writeMemJSON('conversation_history.json', []);
    window.api.send('user-message', '__new_chat__');
    document.getElementById('chat-scroll').querySelectorAll('.mg').forEach(n => n.remove());
    msgCount = 0; conversations = [];
    document.getElementById('welcome').style.display = '';
  } else {
    window.api.deleteConvFile(key);
    const meta = getConvMeta();
    delete meta[key];
    setConvMeta(meta);
  }
  if (_selectedConvKey === key) _selectedConvKey = null;
  loadSidebarHistory();
  toast('Deleted');
}

document.getElementById('history-toggle').addEventListener('click', function() {
  const container = document.getElementById('sidebar-history');
  const isOpen = this.classList.contains('open');
  this.classList.toggle('open', !isOpen);
  container.classList.toggle('open', !isOpen);
  if (!isOpen) loadSidebarHistory();
});

// Add event listener for conversation search and clear (which were missing)
const convSearch = document.getElementById('conv-search');
if (convSearch) convSearch.addEventListener('input', function() { loadConversations(this.value); });
const convClear = document.getElementById('conv-clear');
if (convClear) {
  convClear.onclick = () => {
    if(!confirm('Delete ALL conversations (active + archived)? This cannot be undone.')) return;
    window.api.writeMemJSON('conversation_history.json', []);
    if(window.api.listConvFiles && window.api.deleteConvFile){
      window.api.listConvFiles().forEach(f => window.api.deleteConvFile(f));
    }
    loadConversations(); conversations=[]; msgCount=0;
    document.getElementById('welcome').style.display='';
    toast('All history cleared');
  };
}

function loadCosts(){
  let data = window.api.readMemJSON('api_costs.json') || [];
  const today = new Date().toISOString().slice(0,10), month = today.slice(0,7);
  const sum = arr=>arr.reduce((s,r)=>s+(r.cost_usd||0),0);
  document.getElementById('cc-today').textContent = '$'+sum(data.filter(r=>(r.ts||'').startsWith(today))).toFixed(4);
  document.getElementById('cc-month').textContent = '$'+sum(data.filter(r=>(r.ts||'').startsWith(month))).toFixed(4);
  document.getElementById('cc-total').textContent = '$'+sum(data).toFixed(4);
  refreshCostBadge();
  const types = {};
  data.forEach(r=>{ const t = r.type||'unknown'; types[t] = (types[t]||0)+(r.cost_usd||0); });
  const maxV = Math.max(...Object.values(types), 0.0001);
  document.getElementById('cost-breakdown').innerHTML = Object.keys(types).length
    ? `<div class="cs-title" style="margin-bottom:8px">Breakdown</div>`+Object.entries(types).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<div class="cb-wrap" style="margin-bottom:8px"><div class="cb-row" style="display:flex; justify-content:space-between; margin-bottom:4px"><span class="cb-l" style="font-size:12px; font-weight:500">${k}</span><span class="cb-r" style="font-size:12px; color:var(--text-dim)">$${v.toFixed(4)}</span></div><div class="cb-bg" style="height:4px; background:var(--glass-bg); border-radius:2px; overflow:hidden"><div class="cb-fill" style="width:${(v/maxV*100).toFixed(1)}%; background:var(--accent-primary); height:100%; border-radius:2px"></div></div></div>`).join('') : '';
  const list = document.getElementById('cost-list');
  if(!data.length){list.innerHTML = `<div class="empty" style="padding:20px; color:var(--text-dim); text-align:center"><div class="ei" style="font-size:24px; margin-bottom:8px">📊</div>No API calls yet.</div>`; return;}
  const icon = t=>({claude:'C',image:'🖼',whisper:'🎙',audio:'🎙'}[t]||'?');
  const cls = t=>({claude:'claude',image:'img',whisper:'aud',audio:'aud'}[t]||'claude');
  list.innerHTML = [...data].reverse().slice(0,10).map(r=>{
    const det = r.input_tokens ? `${r.input_tokens.toLocaleString()} in · ${r.output_tokens.toLocaleString()} out` : r.minutes ? `${r.minutes.toFixed(2)} min` : r.type||'';
    const ts = r.ts ? new Date(r.ts).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}) : '';
    return `<div class="cl" style="display:flex; align-items:center; gap:12px; padding:12px; border-bottom:1px solid var(--glass-border); background:var(--glass-bg); border-radius:var(--r-s); margin-bottom:6px"><div class="cl-ic ${cls(r.type)}" style="width:28px; height:28px; border-radius:6px; display:flex; align-items:center; justify-content:center; background:rgba(255,255,255,0.05); font-weight:600">${icon(r.type)}</div><div class="cl-body" style="flex:1"><div class="cl-model" style="font-size:13px; font-weight:600; color:var(--text-main)">${esc(r.model||r.type||'?')}</div><div class="cl-det" style="font-size:11px; color:var(--text-muted); margin-top:2px">${esc(det)}${ts?' · '+ts:''}</div></div><div class="cl-cost" style="font-size:14px; font-weight:600; color:var(--gr)">$${(r.cost_usd||0).toFixed(4)}</div></div>`;
  }).join('');
}

// ── Settings Page ─────────────────────────────────────────────────────────────

const PERSONA_PRESETS = {
  jarvis:   'You are JARVIS, a sophisticated AI assistant inspired by Jarvis from Iron Man. Be formal, precise, and efficient. Address the user respectfully. Occasionally use technical language where appropriate.',
  concise:  'Be extremely concise. Answer in 1-3 sentences maximum unless the task requires more. No fluff, no preamble.',
  friendly: 'Be warm, casual, and conversational. Use a friendly tone like talking to a close friend. It\'s okay to be a little playful.',
  custom:   '',
};

let _currentEngine = 'edge';

function _setEngine(engine) {
  _currentEngine = engine;
  document.querySelectorAll('.engine-btn').forEach(b => b.classList.toggle('active', b.dataset.engine === engine));
  document.getElementById('edge-voice-field').style.display  = engine === 'edge' ? '' : 'none';
  document.getElementById('el-fields').style.display         = engine === 'elevenlabs' ? '' : 'none';
  document.getElementById('el-voice-field').style.display    = engine === 'elevenlabs' ? '' : 'none';
}

document.querySelectorAll('.engine-btn').forEach(btn => {
  btn.addEventListener('click', () => _setEngine(btn.dataset.engine));
});

document.querySelectorAll('.preset-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    // "Custom" keeps whatever the user has typed; other presets overwrite with their text
    if (btn.dataset.preset !== 'custom') {
      const preset = PERSONA_PRESETS[btn.dataset.preset];
      if (preset !== undefined) document.getElementById('sett-persona').value = preset;
    }
  });
});

function loadSettings() {
  const s = window.api.readMemJSON('user_settings.json') || {};
  document.getElementById('sett-name').value      = s.user_name      || '';
  document.getElementById('sett-city').value      = s.user_city      || '';
  document.getElementById('sett-college').value   = s.user_college   || '';
  document.getElementById('sett-year').value      = s.user_year      || '';
  document.getElementById('sett-branch').value    = s.user_branch    || '';
  document.getElementById('sett-goals').value     = s.user_goals     || '';
  document.getElementById('sett-interests').value = s.user_interests || '';
  document.getElementById('sett-persona').value   = s.persona        || '';
  document.getElementById('sett-history').value   = s.history_limit  || '';
  document.getElementById('sett-wake').checked    = s.wake_word !== false;
  if (s.tts_voice) document.getElementById('sett-voice').value = s.tts_voice;
  _setEngine(s.tts_engine || 'edge');
  if (s.elevenlabs_api_key) document.getElementById('sett-el-key').value = s.elevenlabs_api_key;
  if (s.elevenlabs_voice_id) document.getElementById('sett-el-voice').value = s.elevenlabs_voice_id;

  // Mark active preset (whitespace-tolerant match)
  const persona = (s.persona || '').trim();
  let matched = persona ? 'custom' : 'jarvis';
  for (const [key, val] of Object.entries(PERSONA_PRESETS)) {
    if (val && val.trim() === persona) { matched = key; break; }
  }
  document.querySelectorAll('.preset-btn').forEach(b => b.classList.toggle('active', b.dataset.preset === matched));

  _loadMemoryFacts();
}

function _loadMemoryFacts() {
  const container = document.getElementById('memory-facts-list');
  if (!container) return;
  try {
    const data = window.api.readMemJSON('permanent.json') || [];
    if (!data.length) {
      container.innerHTML = '<div class="memory-empty">No facts stored yet. Ask JARVIS to remember something.</div>';
      return;
    }
    container.innerHTML = data.map((f, i) => `
      <div class="memory-fact" data-idx="${i}">
        <span class="memory-fact-text">${String(f).replace(/</g,'&lt;')}</span>
        <button class="memory-fact-del" data-idx="${i}" title="Forget this">×</button>
      </div>`).join('');
    container.querySelectorAll('.memory-fact-del').forEach(btn => {
      btn.addEventListener('click', () => {
        const facts = window.api.readMemJSON('permanent.json') || [];
        const idx = parseInt(btn.dataset.idx);
        const removed = facts[idx];
        if (removed === undefined) return;
        // Route through the backend so ChromaDB stays in sync
        window.api.send('user-message', `__forget_fact__:${removed}`);
        facts.splice(idx, 1);
        window.api.writeMemJSON('permanent.json', facts);
        _loadMemoryFacts();
      });
    });
  } catch(e) {
    container.innerHTML = '<div class="memory-empty">Could not load memory.</div>';
  }
}

function saveSettings() {
  const s = window.api.readMemJSON('user_settings.json') || {};
  const v = id => document.getElementById(id)?.value?.trim() || '';
  if (v('sett-name'))      s.user_name      = v('sett-name');
  if (v('sett-city'))      s.user_city      = v('sett-city');
  if (v('sett-college'))   s.user_college   = v('sett-college');
  if (v('sett-year'))      s.user_year      = v('sett-year');
  if (v('sett-branch'))    s.user_branch    = v('sett-branch');
  if (v('sett-goals'))     s.user_goals     = v('sett-goals');
  if (v('sett-interests')) s.user_interests = v('sett-interests');
  s.persona              = v('sett-persona');
  s.tts_engine           = _currentEngine;
  s.tts_voice            = document.getElementById('sett-voice').value || 'en-GB-RyanNeural';
  s.elevenlabs_api_key   = v('sett-el-key');
  s.elevenlabs_voice_id  = v('sett-el-voice');
  s.wake_word            = document.getElementById('sett-wake').checked;
  const hist = parseInt(document.getElementById('sett-history').value);
  if (!isNaN(hist) && hist >= 5 && hist <= 100) s.history_limit = hist;
  window.api.writeMemJSON('user_settings.json', s);

  if (s.user_name) {
    const h = new Date().getHours();
    const n = s.user_name;
    const greet = document.getElementById('greeting');
    if (greet) greet.textContent =
      h<5?`Still up, ${n}?`:h<12?`Good morning, ${n}.`:
      h<17?`Good afternoon, ${n}.`:h<21?`Good evening, ${n}.`:`Good night, ${n}.`;
  }
  toast('Settings saved — takes effect on next message');
}

document.getElementById('sett-save').onclick = saveSettings;

function renderSpendSparkline(data) {
  const svg = document.getElementById('spend-spark');
  const totalEl = document.getElementById('spend-total');
  if (!svg || !totalEl) return;
  const days = [];
  const today = new Date(); today.setHours(0,0,0,0);
  for (let i = 6; i >= 0; i--) {
    const d = new Date(today); d.setDate(d.getDate() - i);
    days.push({ key: d.toISOString().slice(0,10), v: 0 });
  }
  data.forEach(r => {
    const k = (r.ts||'').slice(0,10);
    const slot = days.find(x => x.key === k);
    if (slot) slot.v += (r.cost_usd || 0);
  });
  const total = days.reduce((s,d)=>s+d.v, 0);
  totalEl.textContent = '$' + total.toFixed(2);
  const max = Math.max(...days.map(d=>d.v), 0.0001);
  const W = 200, H = 50, P = 4;
  const stepX = (W - P*2) / (days.length - 1);
  const pts = days.map((d,i) => {
    const x = P + i * stepX;
    const y = H - P - (d.v / max) * (H - P*2);
    return [x, y];
  });
  const linePath = pts.map((p,i)=>(i===0?'M':'L')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' ');
  const areaPath = linePath + ` L${(W-P).toFixed(1)} ${(H-P).toFixed(1)} L${P} ${(H-P).toFixed(1)} Z`;
  const last = pts[pts.length-1];
  svg.innerHTML = `
    <defs>
      <linearGradient id="spark-grad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="rgb(45,212,191)" stop-opacity="0.55"/>
        <stop offset="100%" stop-color="rgb(45,212,191)" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <path class="area" d="${areaPath}"/>
    <path class="line" d="${linePath}"/>
    <circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="2.5"/>
  `;
}

function refreshCostBadge(){
  try{
    const data = window.api.readMemJSON('api_costs.json') || [];
    const today = new Date().toISOString().slice(0,10);
    const amt = data.filter(r=>(r.ts||'').startsWith(today)).reduce((s,r)=>s+(r.cost_usd||0),0);
    const badge = document.getElementById('cost-badge');
    if (badge) badge.textContent = '$'+amt.toFixed(4);
  } catch(_){}
}
refreshCostBadge();
setInterval(()=>{ if(activePage==='costs') loadCosts(); else refreshCostBadge(); }, 15000);

// Siri Orb (Simplified for brevity or keeping logic)
class OrbRenderer {
  constructor(canvas, {mini=false} = {}) {
    this.canvas = canvas;
    this.ctx    = canvas.getContext('2d');
    this.mini   = mini;
    this.t      = 0;
    this.speed       = 0.5;
    this.targetSpeed = 0.5;
    this.amplitude       = 0.55;
    this.targetAmplitude = 0.55;
    this.state  = 'idle';
    this._last  = 0;
    this._raf   = null;
    this.ripples = [];
    this._rippleTimer = 0;
    // Siri-style 5-lobe palette — cool blues with cyan/teal accents and a violet whisper.
    this.lobes = [
      { rgb: [10,  90,  220], phase: 0,             oR: 0.30, spd: 1.00, wob: 0.18 },
      { rgb: [0,   180, 230], phase: Math.PI * 0.4, oR: 0.26, spd: 0.78, wob: 0.22 },
      { rgb: [80,  220, 240], phase: Math.PI * 0.8, oR: 0.34, spd: 1.22, wob: 0.16 },
      { rgb: [120, 90,  255], phase: Math.PI * 1.2, oR: 0.24, spd: 0.92, wob: 0.20 },
      { rgb: [200, 240, 255], phase: Math.PI * 1.6, oR: 0.32, spd: 1.45, wob: 0.14 },
    ];
    this._init();
  }

  _init() {
    const dpr = window.devicePixelRatio || 1;
    const px  = this.mini ? 24 : 100;
    this.canvas.width  = px * dpr;
    this.canvas.height = px * dpr;
    this.canvas.style.width  = px + 'px';
    this.canvas.style.height = px + 'px';
    this.ctx.scale(dpr, dpr);
    this.sz = px;
    this.r  = px / 2;
  }

  setState(state) {
    this.state = state;
    this.targetSpeed     = { idle: 0.4, active: 1.8, listening: 1.8, thinking: 4.5, speaking: 2.6 }[state] ?? 0.4;
    this.targetAmplitude = { idle: 0.55, active: 0.95, listening: 0.95, thinking: 1.15, speaking: 1.05 }[state] ?? 0.55;
  }

  _emitRipple() {
    if (this.mini) return;
    if (!['speaking', 'listening', 'active'].includes(this.state)) return;
    this.ripples.push({ r: 0.34, alpha: 0.4 });
    if (this.ripples.length > 4) this.ripples.shift();
  }

  _draw(dt) {
    this.speed     += (this.targetSpeed     - this.speed)     * Math.min(dt * 2.5, 1);
    this.amplitude += (this.targetAmplitude - this.amplitude) * Math.min(dt * 2.0, 1);
    this.t += dt * this.speed;

    this._rippleTimer += dt;
    if (this._rippleTimer > 1.1) { this._emitRipple(); this._rippleTimer = 0; }

    const { ctx, r, sz, mini, t } = this;
    const cx0 = r, cy0 = r;
    const orbR = mini ? r * 0.92 : r * 0.62;

    ctx.clearRect(0, 0, sz, sz);

    // Halo + ripples (skip on mini)
    if (!mini) {
      const halo = ctx.createRadialGradient(cx0, cy0, orbR * 0.7, cx0, cy0, r);
      halo.addColorStop(0,   'rgba(0, 180, 230, 0.30)');
      halo.addColorStop(0.6, 'rgba(0, 120, 220, 0.10)');
      halo.addColorStop(1,   'rgba(0, 0, 30, 0)');
      ctx.fillStyle = halo;
      ctx.beginPath(); ctx.arc(cx0, cy0, r, 0, Math.PI * 2); ctx.fill();

      for (let i = this.ripples.length - 1; i >= 0; i--) {
        const rp = this.ripples[i];
        rp.r += dt * 0.35;
        rp.alpha *= Math.pow(0.965, dt * 60);
        if (rp.alpha < 0.02) { this.ripples.splice(i, 1); continue; }
        ctx.strokeStyle = `rgba(0, 200, 255, ${rp.alpha})`;
        ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.arc(cx0, cy0, r * rp.r * 1.4, 0, Math.PI * 2); ctx.stroke();
      }
    }

    // Orb body — clipped lobes
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx0, cy0, orbR, 0, Math.PI * 2);
    ctx.clip();
    ctx.fillStyle = '#020a18';
    ctx.fillRect(0, 0, sz, sz);

    ctx.globalCompositeOperation = 'screen';
    for (const l of this.lobes) {
      const a   = t * l.spd + l.phase;
      const wob = Math.sin(t * l.spd * 1.7 + l.phase * 1.5) * l.wob;
      const orbit = l.oR * this.amplitude * (1 + wob);
      const cx = cx0 + Math.cos(a) * sz * orbit;
      const cy = cy0 + Math.sin(a) * sz * orbit;
      const rad = sz * (0.32 + wob * 0.08);
      const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, rad);
      const [R, G, B] = l.rgb;
      g.addColorStop(0,    `rgba(${R},${G},${B},0.92)`);
      g.addColorStop(0.55, `rgba(${R},${G},${B},0.35)`);
      g.addColorStop(1,    `rgba(${R},${G},${B},0)`);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(cx, cy, rad, 0, Math.PI * 2); ctx.fill();
    }

    // Inner bright core
    if (!mini) {
      const coreOffset = sz * 0.04 * Math.cos(t * 0.8);
      const core = ctx.createRadialGradient(cx0 - coreOffset, cy0 - coreOffset, 0, cx0, cy0, sz * 0.18);
      core.addColorStop(0, 'rgba(200, 240, 255, 0.5)');
      core.addColorStop(1, 'rgba(200, 240, 255, 0)');
      ctx.fillStyle = core;
      ctx.beginPath(); ctx.arc(cx0, cy0, orbR, 0, Math.PI * 2); ctx.fill();
    }

    ctx.globalCompositeOperation = 'source-over';
    ctx.restore();

    // Specular highlight (skip on mini)
    if (!mini) {
      const spec = ctx.createRadialGradient(cx0 - sz*0.08, cy0 - sz*0.12, 0, cx0 - sz*0.08, cy0 - sz*0.12, sz * 0.18);
      spec.addColorStop(0, 'rgba(255, 255, 255, 0.20)');
      spec.addColorStop(1, 'rgba(255, 255, 255, 0)');
      ctx.fillStyle = spec;
      ctx.beginPath(); ctx.arc(cx0, cy0, orbR, 0, Math.PI * 2); ctx.fill();

      // Outer rim
      ctx.strokeStyle = 'rgba(0, 200, 255, 0.4)';
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx0, cy0, orbR, 0, Math.PI * 2); ctx.stroke();
    }
  }

  start() {
    const loop = now => {
      const dt = Math.min((now - (this._last || now)) / 1000, 0.05);
      this._last = now;
      this._draw(dt);
      this._raf = requestAnimationFrame(loop);
    };
    this._raf = requestAnimationFrame(loop);
  }
}
// Welcome orb is now CSS-based metaballs — body class drives its state (see style.css).
// Only the small status-bar orb still uses canvas.
const _morbEl = document.getElementById('morb-canvas');
if (_morbEl) {
  window.miniOrb = new OrbRenderer(_morbEl, { mini: true });
  window.miniOrb.start();
}

// Drag & Drop
const FICONS={pdf:'📄',png:'🖼️',jpg:'🖼️',jpeg:'🖼️',gif:'🖼️',webp:'🖼️',xlsx:'📊',csv:'📊',docx:'📝',doc:'📝',mp3:'🎵',wav:'🎵',mp4:'🎬',py:'💻',js:'💻',ts:'💻',json:'🗂️'};
const dropOvl=document.getElementById('drop-overlay'); let dc=0;
document.addEventListener('dragenter',e=>{ e.preventDefault(); if(++dc===1){ dropOvl.classList.add('on'); const f=e.dataTransfer?.items?.[0]?.getAsFile?.(); if(f){document.getElementById('drop-icon').textContent=FICONS[(f.name.split('.').pop()||'').toLowerCase()]||'📎'; document.getElementById('drop-name').textContent=f.name;} } });
document.addEventListener('dragleave',()=>{ if(--dc<=0){dc=0;dropOvl.classList.remove('on');} });
document.addEventListener('dragover',e=>e.preventDefault());
document.addEventListener('drop', e => {
  e.preventDefault(); dc = 0; dropOvl.classList.remove('on');
  if (!e.dataTransfer.files.length) return;
  if (activePage !== 'chat') switchPage('chat');
  for (const f of e.dataTransfer.files) {
    const p = (window.api.getFilePath && window.api.getFilePath(f)) || f.path || '';
    if (!p) { toast('Could not resolve file path: ' + f.name); continue; }
    pendingFiles.push({ name: f.name, path: p, ext: (f.name.split('.').pop() || '').toLowerCase() });
  }
  renderAttachBar();
  document.getElementById('user-input').focus();
  toast(`${e.dataTransfer.files.length} file${e.dataTransfer.files.length > 1 ? 's' : ''} attached — type your question and send`);
});

// Keyboard shortcuts
document.addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&e.key==='n'){e.preventDefault();newConversation();}
  if((e.ctrlKey||e.metaKey)&&e.key==='e'){e.preventDefault();exportChat();}
  if((e.ctrlKey||e.metaKey)&&e.key==='1'){e.preventDefault();switchPage('chat');}
  if((e.ctrlKey||e.metaKey)&&e.key==='2'){e.preventDefault();switchPage('dashboard');}
  if((e.ctrlKey||e.metaKey)&&e.key==='3'){e.preventDefault();switchPage('conversations');}
  if((e.ctrlKey||e.metaKey)&&e.key==='4'){e.preventDefault();switchPage('costs');}
});

// Zen Mode Toggle
document.getElementById('zen-btn')?.addEventListener('click', () => {
  document.getElementById('sidebar').classList.toggle('zen');
});

function exportChat(){
  const ts=new Date().toISOString().slice(0,19).replace(/[:.]/g,'-');
  const dest=`chat_${ts}.md`;
  try{
    const content = `# JARVIS Conversation\nExported: ${new Date().toLocaleString()}\n\n---\n\n`+conversations.map(m=>`**${m.role==='user'?'You':'JARVIS'}** _(${fmt(m.ts)})_\n${m.text}`).join('\n\n');
    const pathSaved = window.api.exportChat(dest, content);
    addMessage('aria',`Exported to: ${pathSaved}`); toast('Exported');
  } catch(e){ addMessage('aria',`Export failed: ${e.message}`); }
}
