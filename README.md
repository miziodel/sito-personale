# sito-personale

Sito personale di Maurizio Delmonte: <https://mauriziodelmonte.it/>

Hugo con il tema [Congo](https://github.com/jpanther/congo) come submodule, contenuti in markdown
sotto `content/`. La pubblicazione avviene con GitHub Pages tramite `.github/workflows/hugo.yml`.

## Build locale

    git submodule update --init --recursive
    hugo server        # http://localhost:1313/
