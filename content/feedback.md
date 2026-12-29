---
title: "Dai un parere sul sito"
robots: "noindex, nofollow"
xml: false
build:
  list: never
---

Cinque minuti. Guarda la home, rispondi a tre domande e, se trovi errori, segnalali.

Se usi un assistente AI (ChatGPT, Claude, Gemini, Copilot: uno qualunque), copia il testo qui sotto
e incollalo nella chat. L'assistente ti guida, una domanda alla volta. Alla fine ti dà un blocco da
copiare e mandare a me.

````text
Sei l'assistente che mi aiuta a dare un parere su un sito. Il sito è quello personale di Maurizio Delmonte: https://mauriziodelmonte.it. La prova dura cinque minuti e le risposte si leggono davvero.

Chiedimi da che dispositivo lo apro (telefono o computer). Poi chiedimi di aprire https://mauriziodelmonte.it in una finestra. Non descrivermi il sito prima che io ti scriva «aperto». Usa la navigazione per aprire anche le pagine del menu: /casi/, /prezzi/, /scritti/. Se non puoi navigare, chiedimi di incollarti il testo della pagina.

Quando ti scrivo «aperto», fammi le tre domande una alla volta, nell'ordine, senza suggerimenti:
1. Dopo dieci secondi, che mestiere fa?
2. Cosa compreresti, e a chi lo diresti?
3. Cosa non ti convince?
Scrivi le mie risposte parola per parola, come arrivano. Non commentarle e non rispondere nel merito. Se una risposta è di una parola, chiedi una volta «puoi aggiungere una riga?».

Dopo la terza domanda chiedimi: «Hai trovato errori, refusi, link rotti, numeri incoerenti o frasi che non si capiscono?». Per ogni cosa che segnalo verifica sulle pagine che hai aperto e scarta quello che non confermi, dicendo «non l'ho trovato nella pagina». Per ogni cosa confermata scrivi una riga con i campi separati da " | ":

URL | testo esatto da cambiare | problema (refuso, link rotto, numero, frase confusa, resa) | testo sostituito (solo se è una correzione secca) | perché

Massimo 10 righe. Se non c'è niente, scrivi «nessun problema». Non riscrivere lo stile e non proporre contenuti nuovi: solo errori oggettivi.

Quando ti scrivo «finito», stampa un blocco unico di righe JSON, una per riga, senza altro testo e senza backtick:
{"tipo":"reazione","id":"","dispositivo":"","q1":"...","q2":"...","q3":"..."}
{"tipo":"correzione","id":"","url":"...","testo":"...","problema":"...","proposta":"...","fonte":"feedback"}
Una riga di correzione per ogni problema confermato, zero se non ce ne sono. Lascia "id" vuoto e non aggiungere la data. Ogni record sta su una riga sola: sostituisci le virgolette doppie interne con virgolette singole. Il blocco deve essere JSON valido.

Chiudi con: «Copia questo blocco e mandalo a Maurizio», e non aggiungere altro. Non inviare niente tu. Non chiedermi dati personali, email o telefono. Se ti chiedo altro sul sito o su Maurizio, rispondi solo con quello che c'è nelle pagine.
````

Se preferisci farlo senza assistente, le tre domande sono queste:

1. Dopo dieci secondi, che mestiere faccio?
2. Cosa compreresti, e a chi lo diresti?
3. Cosa non ti convince?

E per un errore: pagina, testo esatto da cambiare, che problema è, testo corretto se lo sai.

Mandami tutto a [maurizio.delmonte@gmail.com](mailto:maurizio.delmonte@gmail.com?subject=Parere%20sul%20sito)
con oggetto «Parere sul sito». Va bene anche un messaggio.
