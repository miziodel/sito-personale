---
title: "Audio fuori dal cloud del vendor"
date: 2026-11-15
---

## Il problema

Una nota audio registrata sul telefono finisce sui server del produttore. Il proprietario vuole
tenerla fuori.

## I tre numeri

| Prima | Dopo | Da dove viene |
|---|---|---|
| Audio nel cloud del vendor | 0 byte al vendor | la rete, durante l'estrazione, la nega il kernel |
| Trascrizione manuale | Trascrizione locale | pipeline sul dispositivo |
| Dati senza copia | Copia verificata | `sha256` dei file |

## Cosa non ha funzionato

La prima versione dipendeva da un'app che aggiornava il formato senza preavviso. Il costo era una
riscrittura del parser.

## La domanda del cliente

"Il mio audio può restare fuori dai server di qualcun altro?"
