// Variables globales del módulo
let board = null;
let game = null; // Chess()
let statusEl = null;

// ---- Evaluación y minimax ----
function pieceValue(t){
  const map = { p:1, n:3, b:3, r:5, q:9, k:0 };
  return map[t] || 0;
}
function evaluateBoard(){
  let score = 0;
  for(const row of game.board()){
    for(const p of row){
      if(!p) continue;
      const v = pieceValue(p.type);
      score += (p.color === 'w' ? v : -v);
    }
  }
  const mobility = game.moves().length * (game.turn()==='w' ? 1 : -1);
  return score + mobility/100;
}
function minimax(depth, alpha, beta, maximizing){
  if(depth === 0 || game.game_over()){
    return [evaluateBoard(), null];
  }
  const moves = game.moves();
  let bestMove = null;

  if(maximizing){
    let maxEval = -Infinity;
    for(const mv of moves){
      game.move(mv);
      const [evalScore] = minimax(depth-1, alpha, beta, false);
      game.undo();
      if(evalScore > maxEval){ maxEval = evalScore; bestMove = mv; }
      alpha = Math.max(alpha, evalScore);
      if(beta <= alpha) break;
    }
    return [maxEval, bestMove];
  }else{
    let minEval = Infinity;
    for(const mv of moves){
      game.move(mv);
      const [evalScore] = minimax(depth-1, alpha, beta, true);
      game.undo();
      if(evalScore < minEval){ minEval = evalScore; bestMove = mv; }
      beta = Math.min(beta, evalScore);
      if(beta <= alpha) break;
    }
    return [minEval, bestMove];
  }
}
function makeAIMove(){
  const d = parseInt(document.getElementById('depth').value, 10);
  const maximizing = (game.turn()==='w'); // si turno blancas, max; si negras, min
  const [, move] = minimax(d, -Infinity, Infinity, maximizing);
  if(move){
    game.move(move);
    board.position(game.fen());
  }
  updateStatus();
}

// ---- UI & callbacks ----
function updateStatus(){
  if(game.in_checkmate()){ statusEl.textContent = "Jaque mate. " + (game.turn()==='w' ? "Ganan negras.":"Ganan blancas."); return; }
  if(game.in_draw()){ statusEl.textContent = "Tablas."; return; }
  statusEl.textContent = "Turno de " + (game.turn()==='w' ? "blancas.":"negras.");
}
function onDrop(source, target){
  const move = game.move({from:source, to:target, promotion:'q'});
  if(move === null) return 'snapback';
  setTimeout(makeAIMove, 150);
  updateStatus();
}
function onSnapEnd(){ board.position(game.fen()); }

function resetBoard(){ game.reset(); board.start(); updateStatus(); }
function undoMove(){ game.undo(); game.undo(); board.position(game.fen()); updateStatus(); }
function playWhite(){ game.reset(); board.start(); updateStatus(); }
function playBlack(){ game.reset(); makeAIMove(); updateStatus(); }

// ---- Punto de entrada invocado desde el HTML cuando cargan las libs ----
window.__AJEDREZ_INIT__ = function(){
  const boardEl = document.getElementById('board');
  statusEl = document.getElementById('status');

  if(!window.Chess || !window.Chessboard){
    console.error("Faltan Chess o Chessboard.");
    return;
  }
  game = new Chess();
  board = Chessboard(boardEl, {
    draggable: true,
    position: 'start',
    onDrop,
    onSnapEnd
  });
  updateStatus();

  // Exponer botones
  window.resetBoard = resetBoard;
  window.undoMove  = undoMove;
  window.playWhite = playWhite;
  window.playBlack = playBlack;
};
