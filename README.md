# sito-personale-prototipo

Il sito personale di Maurizio Delmonte. Hugo + Congo (submodule), file markdown, sotto git.
Questo e' il repo del sito pubblicabile: qui stanno i file che generano le pagine, non le decisioni.

## Come si guarda

    hugo server        # http://localhost:1313/

`baseURL` in `config/_default/hugo.toml` e' `http://localhost:1313/`. Aprendo `127.0.0.1` la pagina esce
senza CSS: il foglio di stile e' cross-origin e l'`integrity` lo blocca. Alla pubblicazione `baseURL`
diventa il dominio.

## Dove stanno le decisioni

Fuori da questo repo, in `~/Progetti/personal-brand`:

- `STATO.md` — cosa e' deciso con la data, cosa e' aperto, il prossimo passo, il prompt di riavvio
- `sito/struttura-sito.md` — la home in sette punti, le pagine, l'MVP, la validazione
- `sito/testi/home.md` — il testo della lettera, con i testi sospesi in fondo
- `sito/stile.md` — colori, tipografia, colonna 640, corpo 18, giorno e notte, stampa
- `brand/posizionamento.md` — hero, «chi sono», prima riga del post
- `sito/prototipo/registri/r1-lettera.html` — il prototipo scelto, R1 «la lettera»
- `sito/analisi-bottega19/` — l'analisi dell'unico riferimento concorrente

## Cosa c'e', cosa manca

C'e': `content/_index.md` (la lettera), `content/casi/` (tre casi aziendali), `content/scritti/` (un testo,
fuori menu).

Manca: la scelta dei casi (tre aziendali, sei tecnici, o tre piu' sei dopo), la griglia della pagina,
il dominio, il remote, l'hosting.
