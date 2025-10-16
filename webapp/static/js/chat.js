const chat = document.getElementById('chat');
const input = document.getElementById('msg');
const btn = document.getElementById('sendBtn');

const KEY = 'ms_smith_history_v1';
function loadHistory(){ try{return JSON.parse(localStorage.getItem(KEY)||'[]')}catch{return []} }
function saveHistory(h){ localStorage.setItem(KEY, JSON.stringify(h)); }
let history = loadHistory();

function renderHistory(){
  chat.innerHTML = '';
  for(const item of history){ append(item.text, item.who); }
}
function append(text, who='bot'){
  const row = document.createElement('div');
  row.className = 'message ' + (who==='me' ? 'user':'bot');
  const b = document.createElement('div');
  b.className = 'bubble';
  b.innerText = text;
  row.appendChild(b);
  chat.appendChild(row);
  chat.scrollTop = chat.scrollHeight;
}
renderHistory();

async function send(){
  const text = input.value.trim();
  if(!text) return;
  input.value = '';

  append(text, 'me'); history.push({who:'me', text}); saveHistory(history);

  try{
    const res = await fetch('/api/send', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({msg:text})
    });
    const data = await res.json();
    append(data.reply || '…', 'bot');
    history.push({who:'bot', text:(data.reply||'…')}); saveHistory(history);

    if(data.action === 'open_ttt')   window.open('/tres_rayas','_blank');
    if(data.action === 'open_chess') window.open('/ajedrez','_blank');
  }catch(e){
    const err = 'Hubo un problema contactando al backend.';
    append(err,'bot'); history.push({who:'bot', text:err}); saveHistory(history);
  }
}

btn.addEventListener('click', send);
input.addEventListener('keydown', e => { if(e.key==='Enter') send(); });
input.focus();
