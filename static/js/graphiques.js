/* =====================================================================
   SuiviSante - graphiques
   ENSAE Sénégal - ISE 2e année - Bases de données 01

   Petite bibliothèque de graphiques en SVG, écrite à la main. Aucune
   dépendance extérieure : ni Chart.js, ni D3. Trois raisons, les mêmes
   que pour la feuille de style :
     - l'application s'ouvre sans telecharger 200 Ko de bibliothèque ;
     - elle fonctionne même si le réseau bloque les CDN ;
     - le code est explicable à la soutenance, ligne par ligne.

   Les couleurs viennent des variables CSS, donc les graphiques suivent
   automatiquement le thème clair ou sombre.

   Utilisation dans un gabarit :
     <figure class="graphique-hote" data-graphique="barres">
       <script type="application/json">
         {"libelles": ["jan","fev"], "séries": [{"nom":"Consultations",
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

  /* Graduations lisibles : 0, 5, 10... plutôt que 0, 7.3, 14.6... */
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

  /* Sur un téléphone, un dessin large rend le texte minuscule une fois
     mis à l'échelle. On réduit donc la largeur du repère, ce qui grossit
     d'autant les libelles. */
  function largeurUtile(hote) {
    var place = hote.clientWidth || 760;
    if (place < 420) { return 380; }
    if (place < 620) { return 500; }
    return 760;
  }

  /* Largeur d'un texte, mesurée une fois pour toutes dans un canevas.
     Sans cette mesure, on tronque les libelles au juge et ils finissent
     par se chevaucher ou être coupes trop tôt. */
  var mesureur = null;
  function largeurTexte(contenu, taille, gras) {
    if (!mesureur) {
      var toile = document.createElement("canvas");
      mesureur = toile.getContext ? toile.getContext("2d") : null;
    }
    if (!mesureur) { return String(contenu).length * taille * 0.55; }
    mesureur.font = (gras ? "600 " : "") + taille + "px " +
      (getComputedStyle(document.body).fontFamily || "sans-serif");
    return mesureur.measureText(String(contenu)).width;
  }

  /* Tronque un libelle pour qu'il tienne dans la place disponible. */
  function tronquer(contenu, place, taille) {
    if (largeurTexte(contenu, taille) <= place) { return contenu; }
    var court = String(contenu);
    while (court.length > 1 &&
           largeurTexte(court + "...", taille) > place) {
      court = court.slice(0, -1);
    }
    return court.replace(/[\s,;:'-]+$/, "") + "...";
  }

  /* Combien de libelles d'axe peut-on afficher sans qu'ils se touchent ?
     On renvoie le pas : 1 = tous, 2 = un sur deux, etc. */
  function pasLibelles(libelles, placeParLibelle, taille) {
    var plusLarge = 0;
    libelles.forEach(function (libelle) {
      var l = largeurTexte(libelle, taille);
      if (l > plusLarge) { plusLarge = l; }
    });
    var pas = Math.ceil((plusLarge + 10) / Math.max(placeParLibelle, 1));
    return Math.max(1, pas);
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
     Barres verticales (une ou deux séries)
     ------------------------------------------------------------------- */
  function barres(hote, donnees) {
    var libelles = donnees.libelles || [];
    var series = donnees.series || [];
    if (!libelles.length) { return messageVide(hote); }

    var L = largeurUtile(hote), H = donnees.hauteur || 260;
    var police = L < 520 ? 12 : 11;

    var maximum = 0;
    series.forEach(function (serie) {
      serie.valeurs.forEach(function (valeur) {
        if (valeur > maximum) { maximum = valeur; }
      });
    });
    var pas = pasAgreable(maximum || 1, 4);
    var plafond = Math.max(pas, Math.ceil((maximum || 1) / pas) * pas);

    /* La marge de gauche dépend de la largeur réelle des graduations :
       "1 500" ne tient pas dans la place réservée a "50". */
    var margeG = 14;
    for (var g = 0; g <= plafond + 0.001; g += pas) {
      margeG = Math.max(margeG, Math.ceil(largeurTexte(formater(g), police)) + 14);
    }
    var margeD = 10, margeH = 14;
    /* La bande du bas appartient aux libelles : aucune barre n'y entre. */
    var margeB = police + 16;
    var largeurTrace = L - margeG - margeD;
    var hauteurTrace = H - margeH - margeB;
    var base = margeH + hauteurTrace;

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Graphique en barres");

    /* grille horizontale et graduations */
    for (var valeur = 0; valeur <= plafond + 0.001; valeur += pas) {
      var y = base - (valeur / plafond) * hauteurTrace;
      svg.appendChild(element("line", {
        "class": valeur === 0 ? "g-axe" : "g-grille",
        x1: margeG, y1: y, x2: L - margeD, y2: y
      }));
      svg.appendChild(texte(formater(valeur), {
        x: margeG - 9, y: y + police * 0.36, "text-anchor": "end",
        "font-size": police
      }));
    }

    var pasX = largeurTrace / libelles.length;
    var nbSeries = series.length;
    /* Un quart du pas reste vide entre deux groupes de barres : sans cet
       espace, les barres se touchent et forment un bloc illisible. */
    var largeurGroupe = Math.min(pasX * 0.72, 40);
    var largeurBarre = Math.max(3, largeurGroupe / nbSeries - (nbSeries > 1 ? 2 : 0));
    var saut = pasLibelles(libelles, pasX, police);

    libelles.forEach(function (libelle, index) {
      var centre = margeG + pasX * index + pasX / 2;
      var totalGroupe = largeurBarre * nbSeries + (nbSeries - 1) * 2;
      series.forEach(function (serie, rang) {
        var v = serie.valeurs[index] || 0;
        var hauteurBarre = plafond ? (v / plafond) * hauteurTrace : 0;
        if (v > 0 && hauteurBarre < 2) { hauteurBarre = 2; }
        var x = centre - totalGroupe / 2 + rang * (largeurBarre + 2);
        var rect = element("rect", {
          "class": rang === 0 ? "g-barre" : "g-barre-2",
          x: x.toFixed(2), y: (base - hauteurBarre).toFixed(2),
          width: largeurBarre.toFixed(2), height: hauteurBarre.toFixed(2),
          rx: Math.min(3, largeurBarre / 2)
        });
        infobulle(rect, serie.nom + " - " + libelle + " : " + v);
        svg.appendChild(rect);
      });
      if (index % saut === 0) {
        svg.appendChild(texte(libelle, {
          x: centre.toFixed(2), y: H - 4, "text-anchor": "middle",
          "font-size": police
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
    var police = L < 520 ? 12 : 11;

    var maximum = Math.max.apply(null, serie.valeurs.concat([1]));
    var pas = pasAgreable(maximum, 4);
    var plafond = Math.max(pas, Math.ceil(maximum / pas) * pas);

    var margeG = 14;
    for (var g = 0; g <= plafond + 0.001; g += pas) {
      margeG = Math.max(margeG, Math.ceil(largeurTexte(formater(g), police)) + 14);
    }
    var margeD = 12, margeH = 16, margeB = police + 16;
    var largeurTrace = L - margeG - margeD;
    var hauteurTrace = H - margeH - margeB;

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Courbe d'évolution");

    for (var valeur = 0; valeur <= plafond + 0.001; valeur += pas) {
      var y = margeH + hauteurTrace - (valeur / plafond) * hauteurTrace;
      svg.appendChild(element("line", {
        "class": valeur === 0 ? "g-axe" : "g-grille",
        x1: margeG, y1: y, x2: L - margeD, y2: y
      }));
      svg.appendChild(texte(formater(valeur), {
        x: margeG - 9, y: y + police * 0.36, "text-anchor": "end",
        "font-size": police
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
        "class": "g-aire",
        d: chemin + " L" + points[points.length - 1][0].toFixed(1) + " " +
           (margeH + hauteurTrace) + " L" + points[0][0].toFixed(1) + " " +
           (margeH + hauteurTrace) + " Z"
      }));
    }
    svg.appendChild(element("path", { "class": "g-ligne", d: chemin }));

    var saut = pasLibelles(libelles, pasX || largeurTrace, police);
    points.forEach(function (point, index) {
      var cercle = element("circle", {
        "class": "g-point", cx: point[0].toFixed(2), cy: point[1].toFixed(2), r: 3.4
      });
      infobulle(cercle, libelles[index] + " : " + serie.valeurs[index]);
      svg.appendChild(cercle);
      if (index % saut === 0) {
        /* Le libelle reste centre sur son point ; on le ramène seulement
           s'il déborde du cadre, pour ne pas creuser l'écart avec le
           libelle voisin. */
        var demi = largeurTexte(libelles[index], police) / 2;
        var x = Math.min(Math.max(point[0], demi + 1), L - demi - 1);
        svg.appendChild(texte(libelles[index], {
          x: x.toFixed(2), y: H - 4, "text-anchor": "middle", "font-size": police
        }));
      }
    });

    hote.appendChild(svg);
  }

  /* -------------------------------------------------------------------
     Barres horizontales (classements : maladies, médicaments)
     ------------------------------------------------------------------- */
  function classement(hote, donnees) {
    var lignesDonnees = donnees.lignes || [];
    if (!lignesDonnees.length) { return messageVide(hote); }

    var L = largeurUtile(hote);
    var etroit = L < 520;
    var police = etroit ? 12 : 12.5;
    var maximum = Math.max.apply(null, lignesDonnees.map(function (l) {
      return l.valeur;
    }).concat([1]));

    /* La colonne des valeurs est calée sur le nombre le plus long, pour
       que les chiffres s'alignent au lieu de flotter. */
    var largeurValeur = 0;
    lignesDonnees.forEach(function (ligne) {
      largeurValeur = Math.max(largeurValeur,
        Math.ceil(largeurTexte(formater(ligne.valeur), police, true)));
    });

    /* En colonne étroite, le libelle passe au-dessus de sa barre : il y
       a la place d'écrire le nom en entier au lieu de le couper. */
    var hauteurBarre = 9;
    var hauteurLigne = etroit ? 42 : 30;
    var H = lignesDonnees.length * hauteurLigne + 4;
    var largeurLibelle = etroit ? 0
      : Math.round(Math.min(donnees.largeurLibelle || 290, L * 0.46));
    var debutPiste = etroit ? 0 : largeurLibelle + 14;
    var largeurPiste = L - debutPiste - largeurValeur - 10;

    var svg = creerSvg(L, H);
    svg.setAttribute("aria-label", donnees.titre || "Classement");

    lignesDonnees.forEach(function (ligne, index) {
      var haut = index * hauteurLigne;
      var yBarre = etroit ? haut + 24 : haut + (hauteurLigne - hauteurBarre) / 2;
      var largeur = Math.max((ligne.valeur / maximum) * largeurPiste, 3);

      svg.appendChild(infobulle(texte(
        etroit ? tronquer(ligne.libelle, L - largeurValeur - 10, police)
               : tronquer(ligne.libelle, largeurLibelle, police), {
          "class": "g-nom",
          x: 0, y: etroit ? haut + 14 : haut + hauteurLigne / 2 + police * 0.36,
          "font-size": police
        }), ligne.libelle));

      svg.appendChild(element("rect", {
        "class": "g-piste",
        x: debutPiste, y: yBarre, width: largeurPiste,
        height: hauteurBarre, rx: hauteurBarre / 2
      }));
      var barre = element("rect", {
        "class": "g-barre", x: debutPiste, y: yBarre,
        width: largeur.toFixed(2), height: hauteurBarre, rx: hauteurBarre / 2
      });
      infobulle(barre, ligne.libelle + " : " + ligne.valeur);
      svg.appendChild(barre);

      svg.appendChild(texte(formater(ligne.valeur), {
        "class": "g-valeur", x: L, y: yBarre + hauteurBarre - 0.5,
        "text-anchor": "end", "font-size": police
      }));
    });

    hote.appendChild(svg);
  }

  /* -------------------------------------------------------------------
     Anneau (répartition par sexe, par statut)
     ------------------------------------------------------------------- */
  function anneau(hote, donnees) {
    var parts = donnees.parts || [];
    var total = parts.reduce(function (somme, part) { return somme + part.valeur; }, 0);
    if (!total) { return messageVide(hote); }

    var taille = 190, rayon = 72, epaisseur = 26, centre = taille / 2;
    var svg = creerSvg(taille, taille);
    svg.setAttribute("aria-label", donnees.titre || "Répartition");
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
    bloc.className = "légende";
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
    bloc.textContent = "Aucune donnée sur la période choisie.";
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
      /* on vide les éventuels dessins precedents, pas la source */
      Array.prototype.forEach.call(hote.querySelectorAll("svg, .légende, p"),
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

  /* Le thème change : on redessine, les couleurs sont lues au trace. */
  document.addEventListener("theme-change", dessiner);

  /* La largeur du repère dépend de la place disponible : on redessine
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
