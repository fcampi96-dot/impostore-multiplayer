# L'Impostore — multiplayer

Un party game in italiano: ogni giocatore entra con il proprio nome e riceve **solo** il proprio segreto. I giocatori normali ricevono la parola; l'impostore riceve un indizio collegato, senza conoscere la parola.

## Avvio rapido

Richiede solo Python 3 (già incluso su macOS).

**Modo più semplice su Mac:** estrai lo ZIP e fai doppio clic su `Avvia L'Impostore.command`. Si aprirà Terminale e poi il gioco nel browser. Lascia aperta la finestra di Terminale mentre giocate. Con tutti sulla stessa Wi‑Fi, dopo aver creato una stanza usa **Copia invito** e incollalo in WhatsApp.

```bash
python3 server.py
```

Apri `http://localhost:3000`. Chi crea la stanza condivide il codice o usa **Copia invito**.

### Giocare da più dispositivi

- **Stessa rete Wi‑Fi:** avvia il server su un computer e condividi l'indirizzo locale (ad esempio `http://192.168.1.20:3000`), non `localhost`.
- **Da qualsiasi rete:** pubblica il server su un host che supporta Python. Il link pubblico diventa l'invito da condividere.

### Pubblicare gratuitamente su Render

1. Crea un nuovo repository su GitHub e carica il contenuto di questa cartella.
2. Accedi a [Render](https://render.com), scegli **New → Blueprint** e collega il repository.
3. Conferma il servizio proposto e premi **Apply**. Al termine Render mostrerà un indirizzo pubblico, ad esempio `https://impostore-multiplayer.onrender.com`.
4. Apri quell'indirizzo e usa **Copia invito**: funzionerà ovunque, anche fuori dalla tua Wi‑Fi.

Il piano gratuito può sospendere il servizio dopo un periodo di inattività; alla prima apertura successiva potrebbe impiegare circa un minuto per riaccendersi.

## Come si gioca

1. L'host crea una stanza; tutti entrano con nome e codice (minimo 3 giocatori).
2. L'host avvia. A ogni giocatore arriva privatamente la parola oppure, se è impostore, un indizio.
3. Si parla a turno senza dire esplicitamente la parola.
4. L'host apre il voto, poi mostra il risultato.

Le stanze vivono in memoria: riavviando il server le partite in corso vengono chiuse.
