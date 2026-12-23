/* =====================================================================
   SuiviSante - graphiques
   ENSAE Senegal - ISE 2e annee - Bases de donnees 01

   Petite bibliotheque de graphiques en SVG, ecrite a la main. Aucune
   dependance exterieure : ni Chart.js, ni D3. Trois raisons, les memes
   que pour la feuille de style :
     - l'application s'ouvre sans telecharger 200 Ko de bibliotheque ;
     - elle fonctionne meme si le reseau bloque les CDN ;
     - le code est explicable a la soutenance, ligne par ligne.

   Les couleurs viennent des variables CSS, donc les graphiques suivent
   automatiquement le theme clair ou sombre.

   Utilisation dans un gabarit :
     <figure class="graphique-hote" data-graphique="barres">
       <script type="application/json">
         {"libelles": ["jan","fev"], "series": [{"nom":"Consultations",
          "valeurs": [12, 18]}]}
       </script>
     </figure>
   ===================================================================== */
(function () {
  "use strict";

  var SVG = "http://www.w3.org/2000/svg";

  function element(nom, attributs) {
    var noeud = document.createElementNS(SVG, nom);
    for (var cle in attributs || {}) {
      if (Object.prototype.hasOwnProperty.call(attributs, cle)) {
        noeud.setAttribute(cle, attributs[cle]);
      }
    }
    return noeud;
  }

  function texte(contenu, attributs) {
    var noeud = element("text", attributs);
    noeud.textContent = contenu;
    return noeud;
  }

  function infobulle(noeud, contenu) {
    var titre = element("title");
    titre.textContent = contenu;
    noeud.appendChild(titre);
    return noeud;
  }

  /* Graduations lisibles : 0, 5, 10... plutot que 0, 7.3, 14.6... */
  function pasAgreable(maximum, nbGraduations) {
    if (maximum <= 0) { return 1; }
    var brut = maximum / nbGraduations;
    var magnitude = Math.pow(10, Math.floor(Math.log(brut) / Math.LN10));
    var normalise = brut / magnitude;
    var facteur = normalise <= 1 ? 1 : normalise <= 2 ? 2 : normalise <= 5 ? 5 : 10;
    return facteur * magnitude;
  }

  function formater(valeur) {
    if (valeur >= 1000000) { return (valeur / 1000000).toFixed(1) + " M"; }
    if (valeur >= 1000) { return (valeur / 1000).toFixed(valeur % 1000 ? 1 : 0) + " k"; }
    return String(Math.round(valeur * 10) / 10);
  }

  /* Sur un telephone, un dessin large rend le texte minuscule une fois
     mis a l'echelle. On reduit donc la largeur du repere, ce qui grossit
     d'autant les libelles. */
  function largeurUtile(hote) {
    var place = hote.clientWidth || 760;
    if (place < 420) { return 380; }
    if (place < 620) { return 500; }
    return 760;
  }

  function creerSvg(largeur, hauteur) {
    var svg = element("svg", {
      "class": "graphique",
      viewBox: "0 0 " + largeur + " " + hauteur,
      role: "img",
      preserveAspectRatio: "xMidYMid meet"
    });
    return svg;
  }

  /* -------------------------------------------------------------------
     Barres verticales (une ou deux series)
     ------------------------------------------------------------------- */
  function barres(hote, donnees) {
    var libelles = donnees.libelles || [];
    var series = donnees.series || [];
    if (!libelles.length) { return messageVide(hote); }

    var L = largeurUtile(hote), H = donnees.hauteur || 260;
    var margeG = 46, margeD = 12, margeH = 16, margeB = 38;
    var largeurTrace = L - margeG - margeD;
    var hauteurTrace = H - margeH - margeB;

    var maximum = 0;
    series.forEach(function (serie) {
      serie.valeurs.forEach(function (valeur) {
        if (valeur > maximum) { maximum = valeur; }
      });
    });
    var pas = pasAgreable(maximum || 1, 4);
    var plafond = Math.max(pas, Math.ceil((maximum || 1) / pas) * pas);

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Graphique en barres");

    /* grille horizontale et graduations */
    for (var valeur = 0; valeur <= plafond + 0.001; valeur += pas) {
      var y = margeH + hauteurTrace - (valeur / plafond) * hauteurTrace;
      svg.appendChild(element("line", {
        "class": valeur === 0 ? "axe" : "grille-ligne",
        x1: margeG, y1: y, x2: L - margeD, y2: y
      }));
      svg.appendChild(texte(formater(valeur), {
        x: margeG - 8, y: y + 4, "text-anchor": "end", "font-size": "11"
      }));
    }

    var pasX = largeurTrace / libelles.length;
    var nbSeries = series.length;
    var largeurBarre = Math.max(4, Math.min(34, (pasX - 8) / nbSeries));

    libelles.forEach(function (libelle, index) {
      var centre = margeG + pasX * index + pasX / 2;
      series.forEach(function (serie, rang) {
        var v = serie.valeurs[index] || 0;
        var hauteurBarre = plafond ? (v / plafond) * hauteurTrace : 0;
        var x = centre - (largeurBarre * nbSeries) / 2 + rang * largeurBarre;
        var rect = element("rect", {
          "class": rang === 0 ? "barre" : "barre-secondaire",
          x: x, y: margeH + hauteurTrace - hauteurBarre,
          width: largeurBarre - 1.5,
          height: Math.max(hauteurBarre, v > 0 ? 1.5 : 0),
          rx: 2
        });
        infobulle(rect, serie.nom + " - " + libelle + " : " + v);
        svg.appendChild(rect);
      });
      /* un libelle sur deux quand il y en a beaucoup */
      var pas1 = L < 520 ? 3 : (L < 700 ? 2 : 1);
      if (libelles.length <= 8 || index % pas1 === 0) {
        svg.appendChild(texte(libelle, {
          x: centre, y: H - margeB + 20, "text-anchor": "middle", "font-size": "11"
        }));
      }
    });

    hote.appendChild(svg);
    if (nbSeries > 1) { hote.appendChild(legende(series)); }
  }

  /* -------------------------------------------------------------------
     Courbe avec aire
     ------------------------------------------------------------------- */
  function lignes(hote, donnees) {
    var libelles = donnees.libelles || [];
    var serie = (donnees.series || [])[0];
    if (!libelles.length || !serie) { return messageVide(hote); }

    var L = largeurUtile(hote), H = donnees.hauteur || 240;
    var margeG = 46, margeD = 14, margeH = 18, margeB = 34;
    var largeurTrace = L - margeG - margeD;
    var hauteurTrace = H - margeH - margeB;

    var maximum = Math.max.apply(null, serie.valeurs.concat([1]));
    var pas = pasAgreable(maximum, 4);
    var plafond = Math.max(pas, Math.ceil(maximum / pas) * pas);

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Courbe d'evolution");

    for (var valeur = 0; valeur <= plafond + 0.001; valeur += pas) {
      var y = margeH + hauteurTrace - (valeur / plafond) * hauteurTrace;
      svg.appendChild(element("line", {
        "class": valeur === 0 ? "axe" : "grille-ligne",
        x1: margeG, y1: y, x2: L - margeD, y2: y
      }));
      svg.appendChild(texte(formater(valeur), {
        x: margeG - 8, y: y + 4, "text-anchor": "end", "font-size": "11"
      }));
    }

    var pasX = libelles.length > 1 ? largeurTrace / (libelles.length - 1) : 0;
    var points = serie.valeurs.map(function (v, index) {
      return [
        margeG + (libelles.length > 1 ? pasX * index : largeurTrace / 2),
        margeH + hauteurTrace - (plafond ? (v / plafond) * hauteurTrace : 0)
      ];
    });

    var chemin = points.map(function (point, index) {
      return (index ? "L" : "M") + point[0].toFixed(1) + " " + point[1].toFixed(1);
    }).join(" ");

    if (points.length > 1) {
      svg.appendChild(element("path", {
        "class": "aire",
        d: chemin + " L" + points[points.length - 1][0].toFixed(1) + " " +
           (margeH + hauteurTrace) + " L" + points[0][0].toFixed(1) + " " +
           (margeH + hauteurTrace) + " Z"
      }));
    }
    svg.appendChild(element("path", { "class": "ligne", d: chemin }));

    points.forEach(function (point, index) {
      var cercle = element("circle", {
        "class": "point", cx: point[0], cy: point[1], r: 3.4
      });
      infobulle(cercle, libelles[index] + " : " + serie.valeurs[index]);
      svg.appendChild(cercle);
      var pas2 = L < 520 ? 3 : (L < 700 ? 2 : 1);
      if (libelles.length <= 8 || index % pas2 === 0) {
        svg.appendChild(texte(libelles[index], {
          x: point[0], y: H - margeB + 18, "text-anchor": "middle", "font-size": "11"
        }));
      }
    });

    hote.appendChild(svg);
  }

  /* -------------------------------------------------------------------
     Barres horizontales (classements : maladies, medicaments)
     ------------------------------------------------------------------- */
  function classement(hote, donnees) {
    var lignesDonnees = donnees.lignes || [];
    if (!lignesDonnees.length) { return messageVide(hote); }

    var hauteurLigne = 30;
    var L = largeurUtile(hote);
    var H = lignesDonnees.length * hauteurLigne + 12;
    var largeurLibelle = Math.round(
      Math.min(donnees.largeurLibelle || 290, L * 0.52));
    var largeurBarre = L - largeurLibelle - 56;
    var maximum = Math.max.apply(null, lignesDonnees.map(function (l) {
      return l.valeur;
    }).concat([1]));

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Classement");

    lignesDonnees.forEach(function (ligne, index) {
      var y = index * hauteurLigne + 6;
      var largeur = (ligne.valeur / maximum) * largeurBarre;

      var maxi = Math.max(12, Math.floor(largeurLibelle / 6.4));
      var libelle = ligne.libelle.length > maxi
        ? ligne.libelle.slice(0, maxi - 2) + "..." : ligne.libelle;
      svg.appendChild(infobulle(texte(libelle, {
        x: 0, y: y + 15, "font-size": "12", fill: "currentColor"
      }), ligne.libelle));

      svg.appendChild(element("rect", {
        x: largeurLibelle, y: y + 4, width: largeurBarre, height: 15, rx: 3,
        fill: "var(--surface-3)"
      }));
      var barre = element("rect", {
        "class": "barre", x: largeurLibelle, y: y + 4,
        width: Math.max(largeur, 2), height: 15, rx: 3
      });
      infobulle(barre, ligne.libelle + " : " + ligne.valeur);
      svg.appendChild(barre);

      svg.appendChild(texte(formater(ligne.valeur), {
        "class": "etiquette-valeur",
        x: largeurLibelle + largeurBarre + 7, y: y + 16, "font-size": "12"
      }));
    });

    hote.appendChild(svg);
  }

  /* -------------------------------------------------------------------
     Anneau (repartition par sexe, par statut)
     ------------------------------------------------------------------- */
  function anneau(hote, donnees) {
    var parts = donnees.parts || [];
    var total = parts.reduce(function (somme, part) { return somme + part.valeur; }, 0);
    if (!total) { return messageVide(hote); }

    var taille = 190, rayon = 72, epaisseur = 26, centre = taille / 2;
    var svg = creerSvg(taille, taille);
    svg.setAttribute("aria-label", donnees.titre || "Repartition");
    svg.style.maxWidth = taille + "px";

    var teintes = ["var(--primaire)", "var(--alerte)", "var(--info)",
                   "var(--vert-300)", "var(--danger)", "var(--texte-faible)"];
    var angle = -Math.PI / 2;

    parts.forEach(function (part, index) {
      var portion = part.valeur / total;
      var fin = angle + portion * 2 * Math.PI;
      var grand = portion > 0.5 ? 1 : 0;
      var x1 = centre + rayon * Math.cos(angle);
      var y1 = centre + rayon * Math.sin(angle);
      var x2 = centre + rayon * Math.cos(fin);
      var y2 = centre + rayon * Math.sin(fin);
      var arc = element("path", {
        d: "M" + x1.toFixed(2) + " " + y1.toFixed(2) +
           " A" + rayon + " " + rayon + " 0 " + grand + " 1 " +
           x2.toFixed(2) + " " + y2.toFixed(2),
        fill: "none",
        stroke: part.couleur || teintes[index % teintes.length],
        "stroke-width": epaisseur
      });
      infobulle(arc, part.libelle + " : " + part.valeur +
                " (" + Math.round(portion * 100) + " %)");
      svg.appendChild(arc);
      angle = fin;
    });

    svg.appendChild(texte(formater(total), {
      x: centre, y: centre + 2, "text-anchor": "middle",
      "font-size": "22", "font-weight": "650", fill: "var(--texte)"
    }));
    svg.appendChild(texte(donnees.unite || "total", {
      x: centre, y: centre + 19, "text-anchor": "middle", "font-size": "11"
    }));

    hote.appendChild(svg);
    hote.appendChild(legende(parts.map(function (part, index) {
      return { nom: part.libelle + " (" + part.valeur + ")",
               couleur: part.couleur || teintes[index % teintes.length] };
    })));
  }

  /* ------------------------------------------------------------- outils */
  function legende(entrees) {
    var bloc = document.createElement("div");
    bloc.className = "legende";
    entrees.forEach(function (entree, index) {
      var item = document.createElement("span");
      item.className = "legende-item";
      var pastille = document.createElement("span");
      pastille.className = "legende-pastille";
      pastille.style.background = entree.couleur ||
        (index === 0 ? "var(--primaire)" : "var(--alerte)");
      item.appendChild(pastille);
      item.appendChild(document.createTextNode(entree.nom));
      bloc.appendChild(item);
    });
    return bloc;
  }

  function messageVide(hote) {
    var bloc = document.createElement("p");
    bloc.className = "faible petit";
    bloc.textContent = "Aucune donnee sur la periode choisie.";
    hote.appendChild(bloc);
  }

  var TRACEURS = {
    barres: barres,
    lignes: lignes,
    classement: classement,
    anneau: anneau
  };

  function dessiner() {
    var hotes = document.querySelectorAll("[data-graphique]");
    Array.prototype.forEach.call(hotes, function (hote) {
      var type = hote.getAttribute("data-graphique");
      var source = hote.querySelector('script[type="application/json"]');
      if (!TRACEURS[type] || !source) { return; }
      var donnees;
      try {
        donnees = JSON.parse(source.textContent);
      } catch (erreur) {
        return;
      }
      /* on vide les eventuels dessins precedents, pas la source */
      Array.prototype.forEach.call(hote.querySelectorAll("svg, .legende, p"),
        function (noeud) { noeud.remove(); });
      TRACEURS[type](hote, donnees);
    });
  }

  window.Graphiques = { dessiner: dessiner };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", dessiner);
  } else {
    dessiner();
  }

  /* Le theme change : on redessine, les couleurs sont lues au trace. */
  document.addEventListener("theme-change", dessiner);

  /* La largeur du repere depend de la place disponible : on redessine
     quand elle change vraiment, pas a chaque pixel. */
  var largeurPrecedente = window.innerWidth;
  var minuteur = null;
  window.addEventListener("resize", function () {
    if (Math.abs(window.innerWidth - largeurPrecedente) < 60) { return; }
    largeurPrecedente = window.innerWidth;
    window.clearTimeout(minuteur);
    minuteur = window.setTimeout(dessiner, 180);
  });
})();
