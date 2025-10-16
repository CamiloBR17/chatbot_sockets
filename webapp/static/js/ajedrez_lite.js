// Ajedrez Lite 2.0 – sin dependencias externas
// Reglas: sin enroque ni en-passant; promoción automática a dama.

const AJE = (() => {
  // ===== Estado =====
  const EMPTY = null;
  let B = [];                         // tablero 8x8
  let turn = 'w';                     // 'w' / 'b'
  let human = 'w';                    // lado humano
  let depthAI = 3;
  let history = [];                   // stack de {B, turn}
  let ui = { boardEl: null, statusEl: null };
  let selected = null;                // {r,c}
  let legalForSelected = [];          // [{r,c,r2,c2,promo}]

  const UPIECES = {
    w: { p:'♙', n:'♘', b:'♗', r:'♖', q:'♕', k:'♔' },
    b: { p:'♟', n:'♞', b:'♝', r:'♜', q:'♛', k:'♚' }
  };
  const VALUE = { p:1, n:3, b:3, r:5, q:9, k:0 };

  // ===== Util =====
  const inside = (r,c)=> r>=0 && r<8 && c>=0 && c<8;
  const opp = c => (c==='w'?'b':'w');
  const deepCopy = (board)=> board.map(row=>row.map(p=> p? {...p}: EMPTY ));

  function saveSnapshot(){ history.push({B: deepCopy(B), turn}); }
  function restoreSnapshot(){
    if(!history.length) return;
    const {B:prev, turn:tprev} = history.pop();
    B = prev; turn = tprev;
    selected = null; legalForSelected = [];
    draw(); updateStatus();
  }

  function startPosition(){
    B = Array.from({length:8}, _=> Array(8).fill(EMPTY));
    const back = ['r','n','b','q','k','b','n','r'];
    for(let c=0;c<8;c++){
      B[7][c] = {type:back[c], color:'w'};
      B[6][c] = {type:'p', color:'w'};
      B[1][c] = {type:'p', color:'b'};
      B[0][c] = {type:back[c], color:'b'};
    }
    turn = 'w'; history = [];
    selected = null; legalForSelected = [];
  }

  // ===== Motor: generación de movimientos =====
  function kingSq(color, board=B){
    for(let r=0;r<8;r++) for(let c=0;c<8;c++){
      const p = board[r][c];
      if(p && p.type==='k' && p.color===color) return [r,c];
    }
    return null;
  }

  function movesFor(r,c, board=B){
    const p = board[r][c]; if(!p) return [];
    const color = p.color;
    const res = [];
    const push = (r2,c2,promo=false)=>{
      // filtra movimientos que dejan al propio rey en jaque
      const snap = deepCopy(board);
      applyMoveOn(snap, {r,c,r2,c2,promo});
      if(!inCheck(color, snap)) res.push({r,c,r2,c2,promo});
    };

    const dir = (color==='w' ? -1 : 1);
    if(p.type==='p'){
      // avance 1
      if(inside(r+dir,c) && !board[r+dir][c]){
        if((color==='w' && r+dir===0) || (color==='b' && r+dir===7)) push(r+dir,c,true);
        else push(r+dir,c,false);
        // avance 2
        const startRow = (color==='w') ? 6 : 1;
        if(r===startRow && !board[r+2*dir][c] && !board[r+dir][c]) push(r+2*dir,c,false);
      }
      // capturas
      for(const dc of [-1,1]){
        const rr=r+dir, cc=c+dc;
        if(inside(rr,cc) && board[rr][cc] && board[rr][cc].color!==color){
          if((color==='w' && rr===0) || (color==='b' && rr===7)) push(rr,cc,true);
          else push(rr,cc,false);
        }
      }
    }
    if(p.type==='n'){
      for(const [dr,dc] of [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]]){
        const rr=r+dr, cc=c+dc;
        if(inside(rr,cc) && (!board[rr][cc] || board[rr][cc].color!==color)) push(rr,cc,false);
      }
    }
    if(p.type==='b' || p.type==='r' || p.type==='q'){
      const dirs=[];
      if(p.type!=='b') dirs.push([1,0],[-1,0],[0,1],[0,-1]);
      if(p.type!=='r') dirs.push([1,1],[1,-1],[-1,1],[-1,-1]);
      for(const [dr,dc] of dirs){
        let rr=r+dr, cc=c+dc;
        while(inside(rr,cc)){
          if(!board[rr][cc]) push(rr,cc,false);
          else{
            if(board[rr][cc].color!==color) push(rr,cc,false);
            break;
          }
          rr+=dr; cc+=dc;
        }
      }
    }
    if(p.type==='k'){
      for(const dr of [-1,0,1]){
        for(const dc of [-1,0,1]){
          if(!dr && !dc) continue;
          const rr=r+dr, cc=c+dc;
          if(inside(rr,cc) && (!board[rr][cc] || board[rr][cc].color!==color)) push(rr,cc,false);
        }
      }
      // sin enroque
    }
    return res;
  }

  function allMoves(color, board=B){
    const out=[];
    for(let r=0;r<8;r++) for(let c=0;c<8;c++){
      const p = board[r][c];
      if(p && p.color===color) out.push(...movesFor(r,c,board));
    }
    return out;
  }

  function inCheck(color, board=B){
    const k = kingSq(color, board); if(!k) return false;
    const enemy = opp(color);
    const em = allMoves(enemy, board);
    return em.some(m => m.r2===k[0] && m.c2===k[1]);
  }

  function applyMoveOn(board, m){
    const src = board[m.r][m.c];
    board[m.r2][m.c2] = {type: m.promo?'q':src.type, color: src.color};
    board[m.r][m.c] = EMPTY;
  }
  function applyMove(m){
    saveSnapshot();
    applyMoveOn(B, m);
    turn = opp(turn);
  }

  // ===== Evaluación + Minimax =====
  function evaluate(board=B){
    let score = 0;
    for(let r=0;r<8;r++) for(let c=0;c<8;c++){
      const p = board[r][c]; if(!p) continue;
      const base = VALUE[p.type];
      const mob = movesFor(r,c,board).length * 0.01;
      score += (p.color==='w' ? (base+mob) : -(base+mob));
    }
    return score;
  }

  function minimax(board, side, depth, alpha, beta){
    // mate/tablas o profundidad
    const ms = allMoves(side, board);
    if(depth===0 || ms.length===0){
      if(ms.length===0){
        if(inCheck(side, board)) return [ side==='w' ? -999 : 999, null ]; // mate
        return [0, null]; // tablas
      }
      return [evaluate(board), null];
    }

    let bestMove = null;
    if(side==='w'){ // max
      let maxEval = -Infinity;
      for(const m of ms){
        const snap = deepCopy(board);
        applyMoveOn(snap, m);
        const [ev] = minimax(snap, 'b', depth-1, alpha, beta);
        if(ev > maxEval){ maxEval = ev; bestMove = m; }
        alpha = Math.max(alpha, ev);
        if(beta <= alpha) break;
      }
      return [maxEval, bestMove];
    }else{ // min
      let minEval = Infinity;
      for(const m of ms){
        const snap = deepCopy(board);
        applyMoveOn(snap, m);
        const [ev] = minimax(snap, 'w', depth-1, alpha, beta);
        if(ev < minEval){ minEval = ev; bestMove = m; }
        beta = Math.min(beta, ev);
        if(beta <= alpha) break;
      }
      return [minEval, bestMove];
    }
  }

  function aiStep(){
    const aiSide = opp(human);
    if(turn !== aiSide) return;
    const [ , best ] = minimax(B, aiSide, depthAI, -Infinity, Infinity);
    if(best){ applyMove(best); draw(); updateStatus(); }
  }

  // ===== UI =====
  function draw(){
    const el = ui.boardEl;
    el.innerHTML = '';
    for(let r=0;r<8;r++){
      for(let c=0;c<8;c++){
        const div = document.createElement('div');
        div.className = 'sq ' + ((r+c)%2 ? 'dark' : 'light');
        div.dataset.r = r; div.dataset.c = c;

        const p = B[r][c];
        if(p) div.textContent = UPIECES[p.color][p.type];

        if(selected && selected.r===r && selected.c===c) div.classList.add('sel');
        if(legalForSelected.some(m => m.r2===r && m.c2===c)) div.classList.add('move');

        div.addEventListener('click', onSquare);
        el.appendChild(div);
      }
    }
  }

  function onSquare(e){
    const r = +e.currentTarget.dataset.r;
    const c = +e.currentTarget.dataset.c;
    const p = B[r][c];

    // Si no hay selección, selecciona pieza propia si es turno del humano
    if(!selected){
      if(p && p.color===human && turn===human){
        selected = {r,c};
        legalForSelected = movesFor(r,c);
        draw();
      }
      return;
    }

    // Si hay selección, intenta mover
    const mv = legalForSelected.find(m => m.r2===r && m.c2===c);
    if(mv){
      applyMove(mv);
      selected = null; legalForSelected = [];
      draw(); updateStatus();
      setTimeout(aiStep, 100);
      return;
    }

    // Cambiar selección a otra pieza propia
    if(p && p.color===human && turn===human){
      selected = {r,c};
      legalForSelected = movesFor(r,c);
      draw();
    }else{
      selected = null; legalForSelected = [];
      draw();
    }
  }

  function updateStatus(){
    const ms = allMoves(turn);
    let txt = "Tu turno con " + (turn==='w'?'blancas.':'negras.');
    if(ms.length===0){
      txt = inCheck(turn) ? ("Jaque mate. " + (turn==='w'?'Ganan negras.':'Ganan blancas.'))
                          : "Tablas.";
    }
    ui.statusEl.textContent = txt;
  }

  // ===== API pública =====
  function init({boardEl, statusEl}){
    ui.boardEl = boardEl; ui.statusEl = statusEl;
    startPosition(); draw(); updateStatus();
  }
  function reset(){ startPosition(); draw(); updateStatus(); }
  function setDepth(v){ depthAI = parseInt(v,10)||3; }
  function humanPlays(color){
    human = (color==='b'?'b':'w');
    reset();
    if(human==='b') setTimeout(aiStep, 120); // si humano negras, mueve IA primero
  }

  return {
    init, reset,
    setDepth, humanPlays,
    undo: restoreSnapshot
  };
})();
