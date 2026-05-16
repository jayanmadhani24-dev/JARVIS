// Overlay renderer — no canvas. The orb is a CSS metaball animation;
// this file only manages state classes, text streaming, and show/dismiss.

const statusLine = document.getElementById('status-line');
const replyLine  = document.getElementById('reply-line');
const card       = document.getElementById('card');

let _hideTimer  = null;
let _hadContent = false;
let _buffer     = '';

const STATUS_LABEL = {
  idle:           'Ready',
  active:         'Listening…',
  listening:      'Listening…',
  listening_wake: 'Waiting…',
  thinking:       'Thinking…',
  speaking:       'Speaking',
};

const STATE_CLASS_MAP = {
  idle:           'state-idle',
  active:         'state-active',
  listening:      'state-listening',
  listening_wake: 'state-idle',
  thinking:       'state-thinking',
  speaking:       'state-speaking',
};
const ALL_STATE_CLASSES = Object.values(STATE_CLASS_MAP).filter((v, i, a) => a.indexOf(v) === i);

function setStateClass(state) {
  ALL_STATE_CLASSES.forEach(c => card.classList.remove(c));
  card.classList.add(STATE_CLASS_MAP[state] || 'state-idle');
}

function cancelHide() {
  if (_hideTimer) { clearTimeout(_hideTimer); _hideTimer = null; }
  card.classList.remove('dismissing');
}

function _replayShowAnimation() {
  card.classList.remove('dismissing');
  card.classList.remove('appearing');
  void card.offsetWidth;
  card.classList.add('appearing');
}

function dismiss(delay = 2600) {
  cancelHide();
  _hideTimer = setTimeout(() => {
    card.classList.add('dismissing');
    setTimeout(() => window.api.send('hide-overlay'), 320);
  }, delay);
}

window.api.on('show-overlay', () => {
  cancelHide();
  replyLine.textContent = '';
  _buffer      = '';
  _hadContent  = false;
  _replayShowAnimation();
});

window.api.on('status', state => {
  statusLine.textContent = STATUS_LABEL[state] || state;
  setStateClass(state);

  if (state === 'active' || state === 'listening') {
    cancelHide();
    replyLine.textContent = '';
    _buffer      = '';
    _hadContent  = false;
  }

  if (state === 'idle') {
    dismiss(_hadContent ? 2600 : 700);
  }
});

window.api.on('reply-chunk', delta => {
  cancelHide();
  _hadContent = true;
  _buffer += delta;
  replyLine.textContent = _buffer;
});

window.api.on('reply', text => {
  cancelHide();
  _hadContent = true;
  replyLine.textContent = text;
});

window.api.on('reply-end', () => {
  /* keep visible until idle status arrives */
});

document.getElementById('btn-expand').addEventListener('click', () => {
  window.api.send('expand-to-full');
});

document.getElementById('btn-stop').addEventListener('click', () => {
  window.api.send('stop-speaking');
  cancelHide();
  card.classList.add('dismissing');
  setTimeout(() => window.api.send('hide-overlay'), 320);
});

document.getElementById('btn-close').addEventListener('click', () => {
  cancelHide();
  card.classList.add('dismissing');
  setTimeout(() => window.api.send('hide-overlay'), 320);
});

// Initial appearance
_replayShowAnimation();
