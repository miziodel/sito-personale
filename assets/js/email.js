/* Indirizzo email composto a runtime: i codici dei caratteri stanno solo qui,
   niente indirizzo intero nel sorgente. Riempie ogni href="mailto:" vuoto
   lasciato dal partial layouts/_partials/email.html o dal menu del footer. */
(function () {
  var c = [109, 97, 117, 114, 105, 122, 105, 111, 64, 109, 97, 117, 114, 105, 122, 105, 111, 100, 101, 108, 109, 111, 110, 116, 101, 46, 105, 116];
  var addr = "";
  for (var i = 0; i < c.length; i++) addr += String.fromCharCode(c[i]);
  var links = document.querySelectorAll('a[href="mailto:"]');
  for (var j = 0; j < links.length; j++) {
    var s = links[j].getAttribute("data-oggetto");
    links[j].href = "mailto:" + addr + (s ? "?subject=" + encodeURIComponent(s) : "");
  }
})();
