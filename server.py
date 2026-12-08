"""Server senza dipendenze per L'Impostore. Avvio: python3 server.py"""
import base64, hashlib, json, os, random, socketserver, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "3000"))
ROOT = os.path.join(os.path.dirname(__file__), "public")
DECK = [
    ("Bicicletta", "Ha due ruote e ti porta in giro."), ("Pizza", "Rotonda, calda e spesso condivisa."),
    ("Ombrello", "Si apre quando il cielo non collabora."), ("Astronauta", "Lavora molto lontano da terra."),
    ("Gelato", "È dolce, freddo e si scioglie."), ("Macchina fotografica", "Cattura un momento senza fermare il tempo."),
    ("Pinguino", "Un uccello elegante che non vola."), ("Castello", "Ha mura, torri e tante storie."),
    ("Chitarra", "Ha corde e può accompagnare una canzone."), ("Valigia", "Ti segue quando parti."),
    ("Popcorn", "Scoppia prima di arrivare al cinema."), ("Semaforo", "Tre colori decidono quando muoversi."),
    ("Dinosauro", "Era enorme e oggi vive nei musei."), ("Torta", "Spesso arriva con le candeline."),
    ("Sottomarino", "Viaggia dove le auto non possono andare."), ("Robot", "Può aiutare, ballare o assemblare cose."),
    ("Biblioteca", "Un posto silenzioso pieno di storie."), ("Cactus", "Vive bene con poca acqua e molta pazienza."),
    ("Faro", "Una luce guida le navi di notte."), ("Pianoforte", "Ha tasti bianchi e neri.")]

rooms, lock = {}, threading.RLock()

def send(player, event, data, reply_to=None):
    msg = {"event": event, "data": data}
    if reply_to: msg["replyTo"] = reply_to
    raw = json.dumps(msg, ensure_ascii=False).encode()
    frame = bytes([0x81]) + (bytes([len(raw)]) if len(raw) < 126 else b'\x7e' + len(raw).to_bytes(2, 'big')) + raw
    try:
        with player["write_lock"]: player["conn"].sendall(frame)
    except OSError: pass

def view(room):
    return {"code":room["code"], "hostId":room["host"], "phase":room["phase"], "players":[{"id":p["id"],"name":p["name"]} for p in room["players"].values()], "playerCount":len(room["players"])}

def update(room):
    data=view(room)
    for p in list(room["players"].values()): send(p, "room:update", data)

def new_code():
    alphabet="ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        code=''.join(random.choice(alphabet) for _ in range(5))
        if code not in rooms: return code

def error(player, ack, text): send(player, "reply", {"error":text}, ack)

def process(player, msg):
    event, data, ack = msg.get("event"), msg.get("data") or {}, msg.get("ack")
    with lock:
        room = rooms.get(player.get("room"))
        if event == "room:create":
            name=str(data.get("name", "")).strip()[:24]
            if not name: return error(player, ack, "Inserisci un nome.")
            leave(player); code=new_code(); room={"code":code,"host":player["id"],"phase":"lobby","players":{},"card":None}
            rooms[code]=room; player.update(name=name, room=code, vote=None); room["players"][player["id"]]=player
            send(player,"reply",{"room":view(room),"selfId":player["id"]},ack); update(room); return
        if event == "room:join":
            name=str(data.get("name", "")).strip()[:24]; code=str(data.get("code", "")).strip().upper(); room=rooms.get(code)
            if not name: return error(player, ack, "Inserisci un nome.")
            if not room: return error(player, ack, "Stanza non trovata. Controlla il codice.")
            if room["phase"] != "lobby": return error(player, ack, "La partita è già iniziata.")
            if any(p["name"].lower()==name.lower() for p in room["players"].values()): return error(player, ack, "Questo nome è già nella stanza.")
            leave(player); player.update(name=name, room=code, vote=None); room["players"][player["id"]]=player
            send(player,"reply",{"room":view(room),"selfId":player["id"]},ack); update(room); return
        if not room: return error(player, ack, "Entra prima in una stanza.")
        if event == "game:start":
            if room["host"] != player["id"]: return error(player, ack, "Solo l'host può iniziare.")
            if len(room["players"]) < 3: return error(player, ack, "Servono almeno 3 giocatori.")
            room["phase"]="secret"; room["card"]=random.choice(DECK); impostor=random.choice(list(room["players"].values()))
            for p in room["players"].values():
                p["impostor"]=p is impostor; p["vote"]=None
                send(p,"game:secret", {"role":"impostor","hint":room["card"][1]} if p is impostor else {"role":"player","word":room["card"][0]})
            send(player,"reply",{"ok":True},ack); update(room); return
        if event == "game:vote-phase":
            if room["host"] != player["id"]: return error(player, ack, "Solo l'host può aprire il voto.")
            room["phase"]="vote"
            for p in room["players"].values(): p["vote"]=None
            send(player,"reply",{"ok":True},ack); update(room); return
        if event == "game:vote":
            target=room["players"].get(data.get("targetId"))
            if room["phase"] != "vote": return error(player, ack, "La votazione non è aperta.")
            if not target or target is player: return error(player, ack, "Scegli un altro giocatore.")
            player["vote"]=target["id"]; send(player,"reply",{"ok":True},ack); update(room); return
        if event == "game:reveal":
            if room["host"] != player["id"]: return error(player, ack, "Solo l'host può mostrare il risultato.")
            room["phase"]="result"; count={}
            for p in room["players"].values():
                if p.get("vote"): count[p["vote"]]=count.get(p["vote"],0)+1
            picked=max(count, key=count.get) if count else None; imp=next(p for p in room["players"].values() if p.get("impostor"))
            result={"word":room["card"][0],"impostor":imp["name"],"picked":room["players"][picked]["name"] if picked else None,"won":picked==imp["id"]}
            for p in room["players"].values(): send(p,"game:result",result)
            send(player,"reply",{"ok":True},ack); update(room); return
        if event == "game:again":
            if room["host"] != player["id"]: return error(player, ack, "Solo l'host può riavviare.")
            room["phase"]="lobby"; room["card"]=None
            for p in room["players"].values(): p.pop("impostor",None); p["vote"]=None
            send(player,"reply",{"ok":True},ack); update(room)

def leave(player):
    code=player.get("room"); room=rooms.get(code)
    if not room: return
    room["players"].pop(player["id"],None); player["room"]=None
    if room["host"]==player["id"]: room["host"]=next(iter(room["players"]),None)
    if not room["players"]: rooms.pop(code,None)
    else: update(room)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=ROOT,**kwargs)
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path == "/ws" and self.headers.get("Upgrade", "").lower() == "websocket": return self.websocket()
        return super().do_GET()
    def websocket(self):
        key=self.headers.get("Sec-WebSocket-Key")
        if not key: self.send_error(400); return
        accept=base64.b64encode(hashlib.sha1((key+"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.send_response(101,"Switching Protocols"); self.send_header("Upgrade","websocket"); self.send_header("Connection","Upgrade"); self.send_header("Sec-WebSocket-Accept",accept); self.end_headers()
        player={"id":base64.urlsafe_b64encode(os.urandom(6)).decode(),"conn":self.connection,"write_lock":threading.Lock(),"room":None}
        try:
            while True:
                head=self.rfile.read(2)
                if len(head)<2: break
                opcode=head[0]&15; length=head[1]&127
                if length==126: length=int.from_bytes(self.rfile.read(2),'big')
                elif length==127: length=int.from_bytes(self.rfile.read(8),'big')
                mask=self.rfile.read(4); payload=bytearray(self.rfile.read(length))
                for i in range(length): payload[i]^=mask[i%4]
                if opcode==8: break
                if opcode==1: process(player,json.loads(payload.decode()))
        except (OSError, ValueError, json.JSONDecodeError): pass
        finally:
            with lock: leave(player)

if __name__ == "__main__":
    server=ThreadingHTTPServer(("0.0.0.0",PORT),Handler)
    print(f"L'Impostore è pronto su http://localhost:{PORT}")
    print("Per gli altri dispositivi sulla stessa Wi-Fi usa l'indirizzo IP del computer e questa porta.")
    server.serve_forever()
