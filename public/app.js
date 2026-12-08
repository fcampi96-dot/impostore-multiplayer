const socket = (() => {
  let ws, counter = 0; const listeners = {}, pending = {};
  function connect() {
    if (location.protocol === 'file:') { setTimeout(() => listeners.connect_error?.forEach(fn => fn('Apri il gioco dal server, non dal file HTML.')), 0); return; }
    ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
    ws.onmessage = ({data}) => { const m = JSON.parse(data); if (m.replyTo) { pending[m.replyTo]?.(m.data); delete pending[m.replyTo]; } else listeners[m.event]?.forEach(fn => fn(m.data)); };
    ws.onclose = () => listeners.connect_error?.forEach(fn => fn('Connessione al gioco interrotta. Ricarica la pagina.'));
  }
  connect();
  return { on(event, fn) { (listeners[event] ||= []).push(fn); }, emit(event, data, done) { if (typeof data === 'function') { done=data; data={}; } if (!ws || ws.readyState !== WebSocket.OPEN) return done?.({error:'Il server del gioco non è raggiungibile.'}); const id=String(++counter); if(done) pending[id]=done; ws.send(JSON.stringify({event,data,ack:id})); } };
})();
let state = { room: null, selfId: null, secret: null, result: null, secretHidden: false };
const $ = id => document.getElementById(id);
const screens = ['lobby','secret','discussion','vote','result'];
function show(id) { screens.forEach(x => $(x).hidden = x !== id); }
function err(msg='') { $('error').textContent = msg; }
function isHost() { return state.room?.hostId === state.selfId; }
function roomEntered(data) { state.room=data.room; state.selfId=data.selfId; $('entry').hidden=true; $('game').hidden=false; render(); }
function render() {
  const r=state.room; if(!r) return; $('room-code').textContent=r.code;
  const players = r.players.map(p => `<div class="player"><span>${escapeHtml(p.name)}${p.id===r.hostId?' · host':''}</span>${p.id===state.selfId?'<span>tu</span>':''}</div>`).join('');
  $('players').innerHTML=players;
  $('start').hidden=!isHost() || r.playerCount<3;
  if(r.phase==='lobby') show('lobby');
  if(r.phase==='secret') {
    if(state.secretHidden) { show('discussion'); $('discussion-host').hidden=!isHost(); } else { show('secret'); $('host-discussion').hidden=!isHost(); if(state.secret){const imp=state.secret.role==='impostor';$('secret-title').textContent=imp?'Sei l’impostore':'La tua parola è';$('secret-card').className='secret-card'+(imp?' impostor':'');$('secret-card').textContent=imp?'Indizio: '+state.secret.hint:state.secret.word;} }
  }
  if(r.phase==='vote') { show('vote'); const already=r.players.find(p=>p.id===state.selfId)?.vote; $('vote-status').textContent=already?'Hai votato. Attendi gli altri giocatori.':'Il tuo voto è segreto.'; $('vote-players').innerHTML=r.players.filter(p=>p.id!==state.selfId).map(p=>`<button class="vote-player ${already===p.id?'selected':''}" data-id="${p.id}" ${already?'disabled':''}>${escapeHtml(p.name)}</button>`).join(''); $('reveal').hidden=!isHost(); }
  if(r.phase==='result' && state.result) { show('result'); $('result-title').textContent=state.result.won?'Impostore scoperto!':'L’impostore è fuggito!'; $('result-text').innerHTML=`La parola era <b>${escapeHtml(state.result.word)}</b><br><br>L’impostore era ${escapeHtml(state.result.impostor)}.${state.result.picked?` Avete scelto ${escapeHtml(state.result.picked)}.`:' Nessuno ha ricevuto voti.'}`; $('again').hidden=!isHost(); }
}
function escapeHtml(s){const d=document.createElement('div');d.textContent=s;return d.innerHTML}
$('create').onclick=()=>socket.emit('room:create',{name:$('name').value},d=>d.error?err(d.error):(err(),roomEntered(d)));
$('join').onclick=()=>socket.emit('room:join',{name:$('name').value,code:$('code').value},d=>d.error?err(d.error):(err(),roomEntered(d)));
$('start').onclick=()=>socket.emit('game:start',d=>d?.error&&alert(d.error));
$('hide-secret').onclick=()=>{state.secretHidden=true;render()};
const openVote=()=>socket.emit('game:vote-phase'); $('open-vote').onclick=openVote;$('open-vote-2').onclick=openVote;
$('vote-players').onclick=e=>{const id=e.target.dataset.id;if(id)socket.emit('game:vote',{targetId:id},d=>d?.error&&alert(d.error))};
$('reveal').onclick=()=>socket.emit('game:reveal'); $('again').onclick=()=>socket.emit('game:again');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(`Entra nella stanza ${state.room.code} su ${location.href}`);$('copy').textContent='Invito copiato!';setTimeout(()=>{$('copy').textContent='Copia invito'},1500)}catch{$('copy').textContent='Codice: '+state.room.code}};
socket.on('room:update',room=>{state.room=room;if(room.phase==='lobby')state.secret=null;if(room.phase==='lobby')state.secretHidden=false;render()});
socket.on('game:secret',secret=>{state.secret=secret;state.secretHidden=false;render()}); socket.on('game:result',result=>{state.result=result;render()});
socket.on('connect_error',message=>err(message));
