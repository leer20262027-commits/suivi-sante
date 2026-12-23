/* =====================================================================
   SuiviSante - interactions
   ENSAE Sénégal - ISE 2e année - Bases de données 01

   JavaScript sans dépendance. Chaque comportement est une amélioration :
   l'application reste entièrement utilisable si le script ne se charge
   pas (formulaires HTML classiques, navigation par liens).
   ===================================================================== */
(function () {
  "use strict";

  /* -------------------------------------------------------------------
     1. Thème clair / sombre
     Le choix est mémorise dans le navigateur de l'agent. Si rien n'est
     mémorise, on suit le réglage du système d'exploitation.
     ------------------------------------------------------------------- */
  var CLE_THEME = "suivisante.theme";

  function themeMemorise() {
    try { return window.localStorage.getItem(CLE_THEME); } catch (e) { return null; }
  }

  function appliquerTheme(theme) {
    if (theme) {
      document.documentElement.setAttribute("data-theme", theme);
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    var bouton = document.querySelector("[data-bascule-theme]");
    if (bouton) {
      var sombre = theme === "sombre" ||
        (!theme && window.matchMedia("(prefers-color-scheme: dark)").matches);
      bouton.setAttribute("aria-pressed", sombre ? "true" : "false");
      bouton.setAttribute("title", sombre ? "Passer en thème clair"
                                          : "Passer en thème sombre");
    }
    document.dispatchEvent(new CustomEvent("theme-change"));
  }

  function initialiserTheme() {
    appliquerTheme(themeMemorise());
    var bouton = document.querySelector("[data-bascule-theme]");
    if (!bouton) { return; }
    bouton.addEventListener("click", function () {
      var sombreActuel = document.documentElement.getAttribute("data-theme") === "sombre" ||
        (!document.documentElement.getAttribute("data-theme") &&
         window.matchMedia("(prefers-color-scheme: dark)").matches);
      var nouveau = sombreActuel ? "clair" : "sombre";
      try { window.localStorage.setItem(CLE_THEME, nouveau); } catch (e) { /* ignore */ }
      appliquerTheme(nouveau);
    });
  }

  /* -------------------------------------------------------------------
     2. Barre latérale sur téléphone
     ------------------------------------------------------------------- */
  var CLE_BARRE = "suivisante.barre-repliée";

  function initialiserBarre() {
    var bascule = document.querySelector("[data-bascule-barre]");
    var barre = document.querySelector(".barre");
    var application = document.querySelector(".application");
    if (!bascule || !barre || !application) { return; }
    var voile = null;

    function etroit() { return window.matchMedia("(max-width: 960px)").matches; }

    /* --- grand écran : le menu se replie et laisse la place au contenu */
    function replie() { return application.classList.contains("barre-repliee"); }

    function appliquerRepli(valeur) {
      application.classList.toggle("barre-repliee", valeur);
      bascule.setAttribute("aria-expanded", valeur ? "false" : "true");
      bascule.setAttribute("title", valeur ? "Afficher le menu" : "Replier le menu");
      /* Les graphiques sont dessines à la largeur disponible : il faut
         les retracer une fois l'animation terminée. */
      window.setTimeout(function () {
        window.dispatchEvent(new Event("resize"));
      }, 300);
    }

    try {
      if (window.localStorage.getItem(CLE_BARRE) === "oui" && !etroit()) {
        application.classList.add("barre-repliee");
      }
    } catch (e) { /* navigation privée : on garde le menu ouvert */ }

    /* --- petit écran : le menu glisse par-dessus, avec un voile */
    function fermer() {
      barre.classList.remove("ouverte");
      bascule.setAttribute("aria-expanded", "false");
      if (voile) {
        voile.classList.remove("visible");
        var mort = voile;
        voile = null;
        window.setTimeout(function () { mort.remove(); }, 200);
      }
    }

    function ouvrir() {
      barre.classList.add("ouverte");
      bascule.setAttribute("aria-expanded", "true");
      voile = document.createElement("button");
      voile.type = "button";
      voile.className = "voile";
      voile.setAttribute("aria-label", "Fermer le menu");
      voile.addEventListener("click", fermer);
      document.body.appendChild(voile);
      /* le voile apparaît en fondu une fois insère dans la page */
      window.requestAnimationFrame(function () {
        if (voile) { voile.classList.add("visible"); }
      });
      var premier = barre.querySelector("a, button");
      if (premier) { premier.focus({ preventScroll: true }); }
    }

    bascule.addEventListener("click", function () {
      if (etroit()) {
        if (barre.classList.contains("ouverte")) { fermer(); } else { ouvrir(); }
        return;
      }
      var valeur = !replie();
      appliquerRepli(valeur);
      try { window.localStorage.setItem(CLE_BARRE, valeur ? "oui" : "non"); }
      catch (e) { /* ignore */ }
    });

    /* Suivre un lien du menu referme le panneau sur téléphone. */
    barre.addEventListener("click", function (evenement) {
      if (etroit() && evenement.target.closest("a")) { fermer(); }
    });

    document.addEventListener("keydown", function (evenement) {
      if (evenement.key === "Escape" && barre.classList.contains("ouverte")) {
        fermer();
        bascule.focus();
      }
    });

    /* Au passage d'un format à l'autre, on remet chaque mode a zéro. */
    window.addEventListener("resize", function () {
      if (etroit()) {
        application.classList.remove("barre-repliee");
      } else if (barre.classList.contains("ouverte")) {
        fermer();
      }
    });

    bascule.setAttribute("title", replie() ? "Afficher le menu" : "Replier le menu");
  }

  /* -------------------------------------------------------------------
     3. Confirmation avant une action destructrice
     Un formulaire portant data-confirmer demande confirmation. On
     n'utilise pas confirm() : une boite de dialogue native bloque la
     page et n'est pas stylable. On affiche une demande en ligne.
     ------------------------------------------------------------------- */
  function initialiserConfirmations() {
    var formulaires = document.querySelectorAll("form[data-confirmer]");
    Array.prototype.forEach.call(formulaires, function (formulaire) {
      formulaire.addEventListener("submit", function (evenement) {
        if (formulaire.dataset.confirme === "oui") { return; }
        evenement.preventDefault();

        var bouton = formulaire.querySelector("[type=submit]");
        var question = document.createElement("span");
        question.className = "étiquette etiquette-danger sans-point";
        question.style.marginLeft = ".5rem";
        question.textContent = formulaire.dataset.confirmer + " ";

        var oui = document.createElement("button");
        oui.type = "submit";
        oui.className = "bouton bouton-danger bouton-petit";
        oui.textContent = "Oui, confirmer";
        oui.addEventListener("click", function () {
          formulaire.dataset.confirme = "oui";
        });

        var non = document.createElement("button");
        non.type = "button";
        non.className = "bouton bouton-discret bouton-petit";
        non.textContent = "Annuler";
        non.addEventListener("click", function () {
          enveloppe.remove();
          if (bouton) { bouton.hidden = false; bouton.focus(); }
        });

        var enveloppe = document.createElement("span");
        enveloppe.style.display = "inline-flex";
        enveloppe.style.alignItems = "center";
        enveloppe.style.gap = ".35rem";
        enveloppe.appendChild(question);
        enveloppe.appendChild(oui);
        enveloppe.appendChild(non);

        if (bouton) { bouton.hidden = true; bouton.after(enveloppe); }
        else { formulaire.appendChild(enveloppe); }
        oui.focus();
      });
    });
  }

  /* -------------------------------------------------------------------
     4. Indice de masse corporelle calcule à la saisie
     L'IMC n'est PAS stocke en base (règle de gestion RG16) : il est
     calculé, ici pour informer le praticien, et en SQL pour l'affichage.
     ------------------------------------------------------------------- */
  function initialiserImc() {
    var poids = document.getElementById("poids");
    var taille = document.getElementById("taille");
    var sortie = document.getElementById("imc-calcule");
    if (!poids || !taille || !sortie) { return; }

    function calculer() {
      var p = parseFloat(String(poids.value).replace(",", "."));
      var t = parseFloat(String(taille.value).replace(",", "."));
      if (!p || !t || t <= 0) {
        sortie.textContent = "renseignez le poids et la taille";
        sortie.className = "champ-aide";
        return;
      }
      var imc = p / (t * t);
      var lecture = imc < 18.5 ? "insuffisance pondérale"
        : imc < 25 ? "corpulence normale"
        : imc < 30 ? "surpoids" : "obésité";
      sortie.textContent = "IMC " + imc.toFixed(1) + " - " + lecture +
        " (valeur calculée, non stockée)";
      sortie.className = "champ-aide gras";
    }

    poids.addEventListener("input", calculer);
    taille.addEventListener("input", calculer);
    calculer();
  }

  /* -------------------------------------------------------------------
     5. Filtrage instantané d'un tableau
     Un champ portant data-filtre="#identifiant-du-tableau" masque les
     lignes qui ne contiennent pas le texte saisi. Le filtrage est local :
     il ne remplace pas la recherche serveur, il l'affine.
     ------------------------------------------------------------------- */
  function initialiserFiltres() {
    var champs = document.querySelectorAll("[data-filtre]");
    Array.prototype.forEach.call(champs, function (champ) {
      var cible = document.querySelector(champ.getAttribute("data-filtre"));
      if (!cible) { return; }
      var compteur = champ.getAttribute("data-compteur")
        ? document.querySelector(champ.getAttribute("data-compteur")) : null;

      champ.addEventListener("input", function () {
        var recherche = champ.value.trim().toLowerCase();
        var lignes = cible.querySelectorAll("tbody tr");
        var visibles = 0;
        Array.prototype.forEach.call(lignes, function (ligne) {
          var trouve = !recherche ||
            ligne.textContent.toLowerCase().indexOf(recherche) !== -1;
          ligne.hidden = !trouve;
          if (trouve) { visibles += 1; }
        });
        if (compteur) {
          compteur.textContent = visibles + (visibles > 1 ? " lignes" : " ligne");
        }
      });
    });
  }

  /* -------------------------------------------------------------------
     6. Listes liées structure -> service
     ------------------------------------------------------------------- */
  function initialiserListesLiees() {
    var champStructure = document.querySelector("[data-source-services]");
    if (!champStructure) { return; }
    var champService = document.getElementById(
      champStructure.getAttribute("data-source-services"));
    if (!champService) { return; }

    champStructure.addEventListener("change", function () {
      var code = champStructure.value;
      champService.innerHTML = "";
      if (!code) { return; }
      fetch("/administration/services/" + encodeURIComponent(code), {
        headers: { "Accept": "application/json" }
      }).then(function (reponse) {
        return reponse.ok ? reponse.json() : { services: [] };
      }).then(function (donnees) {
        (donnees.services || []).forEach(function (service) {
          var option = document.createElement("option");
          option.value = service.codeService;
          option.textContent = service.libelleService;
          champService.appendChild(option);
        });
      }).catch(function () {
        var option = document.createElement("option");
        option.textContent = "Services indisponibles";
        champService.appendChild(option);
      });
    });
  }

  /* -------------------------------------------------------------------
     7. Rappel de la liste fermée d'interprétations
     Au laboratoire, l'unité attendue guide la saisie.
     ------------------------------------------------------------------- */
  function initialiserAideLaboratoire() {
    var interpretation = document.getElementById("interpretation");
    var aide = document.getElementById("aide-interpretation");
    if (!interpretation || !aide) { return; }
    var messages = {
      POSITIF: "Résultat positif : le diagnostic est confirme par le laboratoire.",
      NEGATIF: "Résultat négatif : la recherche est restée négative.",
      NORMAL: "Valeur dans l'intervalle de référence.",
      ANORMAL: "Valeur hors de l'intervalle de référence.",
      NON_CONCLUANT: "Prelevement inexploitable : l'examen est à refaire."
    };
    function actualiser() {
      aide.textContent = messages[interpretation.value] ||
        "Choisissez une interpretation dans la liste.";
    }
    interpretation.addEventListener("change", actualiser);
    actualiser();
  }

  /* -------------------------------------------------------------------
     9. Fluidité perçue
     L'application rend ses pages sur le serveur : chaque lien provoque un
     aller-retour. Trois mesures rendent l'attente moins visible.
     ------------------------------------------------------------------- */

  /* 9.à Un fil de progression en haut de la fenêtre des le clic, pour que
         l'interface réponde avant même que le serveur ait répondu. */
  function initialiserProgression() {
    var fil = document.createElement("div");
    fil.className = "fil-progression";
    fil.setAttribute("aria-hidden", "true");
    document.body.appendChild(fil);
    var minuteur = null, avancement = 0;

    function demarrerFil() {
      if (minuteur) { return; }
      avancement = 8;
      fil.classList.add("actif");
      fil.style.width = avancement + "%";
      minuteur = window.setInterval(function () {
        /* On approche 90 % sans jamais l'atteindre : la barre avance tant
           que la page charge, et se termine à l'arrivée. */
        avancement += Math.max(0.4, (90 - avancement) / 14);
        fil.style.width = Math.min(avancement, 90) + "%";
      }, 90);
    }

    function terminer() {
      if (!minuteur) { return; }
      window.clearInterval(minuteur);
      minuteur = null;
      fil.style.width = "100%";
      window.setTimeout(function () {
        fil.classList.remove("actif");
        window.setTimeout(function () { fil.style.width = "0"; }, 180);
      }, 160);
    }

    document.addEventListener("click", function (evenement) {
      var lien = evenement.target.closest("a[href]");
      if (!lien || evenement.defaultPrevented) { return; }
      if (lien.target === "_blank" || lien.hasAttribute("download")) { return; }
      if (evenement.metaKey || evenement.ctrlKey || evenement.shiftKey) { return; }
      var adresse = lien.getAttribute("href");
      if (!adresse || adresse.charAt(0) === "#" ||
          adresse.indexOf("mailto:") === 0 || adresse.indexOf("tel:") === 0) {
        return;
      }
      if (lien.host && lien.host !== window.location.host) { return; }
      demarrerFil();
    });

    document.addEventListener("submit", function (evenement) {
      if (!evenement.defaultPrevented) { demarrerFil(); }
    });

    /* Retour par le bouton précédent : la page vient du cache, il faut
       éteindre un fil reste allume. */
    window.addEventListener("pageshow", terminer);
    window.addEventListener("beforeunload", function () {
      if (minuteur) { window.clearInterval(minuteur); minuteur = null; }
    });
  }

  /* 9.b Le bouton d'envoi passe en attente : plus de double soumission,
         et l'utilisateur voit que sa demande est partie. */
  function initialiserEnvois() {
    document.addEventListener("submit", function (evenement) {
      var formulaire = evenement.target;
      if (evenement.defaultPrevented || !formulaire.tagName) { return; }
      var boutons = formulaire.querySelectorAll("button[type=submit]");
      window.setTimeout(function () {
        Array.prototype.forEach.call(boutons, function (bouton) {
          bouton.classList.add("occupe");
          bouton.disabled = true;
        });
      }, 0);
      /* Si la navigation échoue, on rend la main au bout de 8 secondes. */
      window.setTimeout(function () {
        Array.prototype.forEach.call(boutons, function (bouton) {
          bouton.classList.remove("occupe");
          bouton.disabled = false;
        });
      }, 8000);
    });
  }

  /* 9.c La page visée est demandée des le survol du lien : au clic, elle
         est déjà dans le cache du navigateur. */
  function initialiserPrechargement() {
    if (!("connection" in navigator) ||
        !navigator.connection.saveData) { /* respect du mode Économie */ }
    if (navigator.connection && navigator.connection.saveData) { return; }
    var demandes = {};
    function precharger(evenement) {
      var lien = evenement.target.closest ?
        evenement.target.closest("a[href^='/']") : null;
      if (!lien) { return; }
      var adresse = lien.getAttribute("href");
      if (!adresse || demandes[adresse] || adresse.indexOf("/déconnexion") === 0 ||
          adresse.indexOf("export") !== -1) { return; }
      demandes[adresse] = true;
      var balise = document.createElement("link");
      balise.rel = "prefetch";
      balise.href = adresse;
      document.head.appendChild(balise);
    }
    document.addEventListener("mouseover", precharger, { passive: true });
    document.addEventListener("touchstart", precharger, { passive: true });
  }

  /* 9.d L'entete se détache d'un trait d'ombre des que la page défile. */
  function initialiserEntete() {
    var entete = document.querySelector(".entete");
    if (!entete) { return; }
    var enCours = false;
    function evaluer() {
      entete.classList.toggle("detachee", window.scrollY > 4);
      enCours = false;
    }
    window.addEventListener("scroll", function () {
      if (enCours) { return; }
      enCours = true;
      window.requestAnimationFrame(evaluer);
    }, { passive: true });
    evaluer();
  }

  /* ------------------------------------------------------------- départ */
  function demarrer() {
    initialiserTheme();
    initialiserBarre();
    initialiserConfirmations();
    initialiserImc();
    initialiserFiltres();
    initialiserListesLiees();
    initialiserAideLaboratoire();
    initialiserProgression();
    initialiserEnvois();
    initialiserPrechargement();
    initialiserEntete();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", demarrer);
  } else {
    demarrer();
  }
})();
