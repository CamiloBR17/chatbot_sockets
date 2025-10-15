// ===== Tres Rayas: minimax + efectos (pop, strike) + sonidos WebAudio =====
(() => {
  let human='X', ai='O', board=Array(9).fill(null), over=false;
  const status=document.getElementById('status');
  const grid=document.getElementById('board');
  const wrap=document.querySelector('.board-wrap');
  const strike=document.getElementById('strike');
  const resetBtn=document.getElementById('reset');
  const xBtn=document.getElementById('playX');
  const oBtn=document.getElementById('playO');
  const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];

  // Sonidos
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  function beep(freq=600, dur=0.06, vol=0.05){
    try{
      const o=ctx.createOscillator(); const g=ctx.createGain();
      o.type='sine'; o.frequency.value=freq; g.gain.value=vol;
      o.connect(g); g.connect(ctx.destination); o.start();
      setTimeout(()=>{ g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime+dur); o.stop(ctx.currentTime+dur); }, dur*1000);
    }catch(e){}
  }
  const clickSound = () => beep(620, .05, .06);
  const winSound   = () => { beep(880,.07,.07); setTimeout(()=>beep(1046,.09,.07),100) };

  function draw(popAt=null){
    const cells = grid.querySelectorAll('.cell');
    board.forEach((v,i)=>{
      const b=cells[i];
      b.textContent=v||'';
      if(v) b.dataset.mark=v; else b.removeAttribute('data-mark');
      b.disabled=!!v||over;
      if(popAt===i&&v){
        b.classList.add('pop');
        b.addEventListener('animationend',()=>b.classList.remove('pop'),{once:true});
      }
    });
  }

  function getWinner(b){
    for(let idx=0; idx<lines.length; idx++){
      const [a,c,d]=lines[idx];
      if(b[a]&&b[a]===b[c]&&b[a]===b[d]) return {player:b[a], line:idx};
    }
    return b.every(Boolean)?{player:'D', line:null}:null;
  }

  function highlightWin(lineIdx){
    if(lineIdx==null) return;
    const cells=[...grid.children];
    for(const i of lines[lineIdx]) cells[i].classList.add('win');

    const rectWrap = wrap.getBoundingClientRect();
    const idxs = lines[lineIdx];
    const a = cells[idxs[0]].getBoundingClientRect();
    const c = cells[idxs[2]].getBoundingClientRect();

    const ax = a.left + a.width/2  - rectWrap.left;
    const ay = a.top  + a.height/2 - rectWrap.top;
    const cx = c.left + c.width/2  - rectWrap.left;
    const cy = c.top  + c.height/2 - rectWrap.top;

    const dx = cx - ax, dy = cy - ay;
    const len = Math.hypot(dx, dy);
    const angle = Math.atan2(dy, dx) * 180 / Math.PI;

    strike.style.width = `${len}px`;
    strike.style.left = `${ax}px`;
    strike.style.top  = `${ay - 3}px`;
    strike.style.transform = `rotate(${angle}deg)`;
    strike.classList.add('show');
  }

  function clearWin(){
    strike.classList.remove('show');
    [...grid.children].forEach(c=>c.classList.remove('win'));
  }

  function humanMove(i){
    if(over||board[i]) return;
    board[i]=human; clickSound();
    const w=getWinner(board);
    draw(i);
    if(w){ return end(w); }

    status.textContent='Turno de la IA…';
    setTimeout(()=>{
      const m=bestMove(board);
      if(m!==-1){ board[m]=ai; clickSound(); }
      const w2=getWinner(board);
      draw(m);
      if(w2){ return end(w2); }
      status.textContent='Tu turno: X';
    },130);
  }

  function end(res){
    over=true;
    if(res.player==='D'){
      status.textContent='¡Empate!'; status.className=''; return;
    }
    highlightWin(res.line);
    if(res.player===human){ status.textContent='¡Ganaste!'; status.className='ok'; }
    else { status.textContent='Gana la IA.'; status.className='bad'; }
    winSound();
  }

  const empties=b=>b.map((v,i)=>v?null:i).filter(i=>i!==null);

  function minimax(b,max,depth,alpha,beta){
    const r=getWinner(b);
    if(r){
      if(r.player==='D') return 0;
      if(r.player===ai) return 10-depth;
      if(r.player===human) return depth-10;
    }
    const moves=empties(b);
    if(max){
      let best=-Infinity;
      for(const m of moves){
        b[m]=ai;
        const val=minimax(b,false,depth+1,alpha,beta);
        b[m]=null; best=Math.max(best,val); alpha=Math.max(alpha,val);
        if(alpha>=beta) break;
      }
      return best;
    }else{
      let best= Infinity;
      for(const m of moves){
        b[m]=human;
        const val=minimax(b,true,depth+1,alpha,beta);
        b[m]=null; best=Math.min(best,val); beta=Math.min(beta,val);
        if(alpha>=beta) break;
      }
      return best;
    }
  }

  function bestMove(b){
    let best=-Infinity,move=-1;
    for(const m of empties(b)){
      b[m]=ai; const s=minimax(b,false,0,-Infinity,Infinity); b[m]=null;
      if(s>best){best=s; move=m;}
    }
    return move;
  }

  function reset(first='X'){
    human=first; ai=(first==='X')?'O':'X'; board=Array(9).fill(null); over=false;
    status.className=''; status.textContent=(first==='X')?'Tu turno: X':'Turno inicial de la IA…';
    clearWin(); draw();
    if(first==='O'){
      setTimeout(()=>{
        const m=bestMove(board); board[m]=ai; clickSound(); draw(m);
        status.textContent='Tu turno: X';
      },120);
    }
  }

  [...grid.children].forEach((btn, i)=> btn.addEventListener('click', ()=>humanMove(i)));
  resetBtn.onclick=()=>reset(human);
  xBtn.onclick=()=>reset('X');
  oBtn.onclick=()=>reset('O');

  draw();
})();
