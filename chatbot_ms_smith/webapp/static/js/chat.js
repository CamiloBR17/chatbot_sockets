const chat = document.getElementById('chat');
const input = document.getElementById('msg');
const btn = document.getElementById('sendBtn');

function append(text, who='bot'){
  const div = document.createElement('div');
  div.className = 'message ' + (who === 'me' ? 'user' : 'bot');
  div.innerHTML = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

async function send(){
  const text = input.value.trim();
  if(!text) return;
  append(text,'me');
  input.value = '';
  try{
    const res = await fetch('/api/send', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text})
    });
    const data = await res.json();
    append(data.reply || '...');
    if(data.action === 'open_ttt') window.open('/tres_rayas','_blank');
  }catch(e){
    append('Hubo un error enviando el mensaje.','bot');
    console.error(e);
  }
}

btn.addEventListener('click', send);
input.addEventListener('keydown', e => { if(e.key==='Enter') send(); });
input.focus();
