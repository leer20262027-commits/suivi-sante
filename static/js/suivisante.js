/* =====================================================================
   SuiviSante - interactions
   ENSAE Senegal - ISE 2e annee - Bases de donnees 01

   JavaScript sans dependance. Chaque comportement est une amelioration :
   l'application reste entierement utilisable si le script ne se charge
   pas (formulaires HTML classiques, navigation par liens).
   ===================================================================== */
(function () {
  "use strict";

  /* -------------------------------------------------------------------
     1. Theme clair / sombre
     Le choix est memorise dans le navigateur de l'agent. Si rien n'est
     memorise, on suit le reglage du systeme d'exploitation.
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
      bouton.setAttribute("title", sombre ? "Passer en theme clair"
                                          : "Passer en theme sombre");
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
     2. Barre laterale sur telephone
     ------------------------------------------------------------------- */
  function initialiserBarre() {
    var bascule = document.querySelector("[data-bascule-barre]");
    var barre = document.querySelector(".barre");
    if (!bascule || !barre) { return; }
    var voile = null;

    function fermer() {
      barre.classList.remove("ouverte");
      bascule.setAttribute("aria-expanded", "false");
      if (voile) { voile.remove(); voile = null; }
    }

    bascule.addEventListener("click", function () {
      var ouverte = barre.classList.toggle("ouverte");
      bascule.setAttribute("aria-expanded", ouverte ? "true" : "false");
      if (ouverte) {
        voile = document.createElement("button");
        voile.className = "voile";
        voile.setAttribute("aria-label", "Fermer le menu");
        voile.addEventListener("click", fermer);
        document.body.appendChild(voile);
      } else {
        fermer();
      }
    });

    document.addEventListener("keydown", function (evenement) {
      if (evenement.key === "Escape" && barre.classList.contains("ouverte")) {
        fermer();
      }
    });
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
        question.className = "etiquette etiquette-danger sans-point";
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
     4. Indice de masse corporelle calcule a la saisie
     L'IMC n'est PAS stocke en base (regle de gestion RG16) : il est
     calcule, ici pour informer le praticien, et en SQL pour l'affichage.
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
      var lecture = imc < 18.5 ? "insuffisance ponderale"
        : imc < 25 ? "corpulence normale"
        : imc < 30 ? "surpoids" : "obesite";
      sortie.textContent = "IMC " + imc.toFixed(1) + " - " + lecture +
        " (valeur calculee, non stockee)";
      sortie.className = "champ-aide gras";
    }

    poids.addEventListener("input", calculer);
    taille.addEventListener("input", calculer);
    calculer();
  }

  /* -------------------------------------------------------------------
     5. Filtrage instantane d'un tableau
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
     6. Listes liees structure -> service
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
     7. Rappel de la liste fermee d'interpretations
     Au laboratoire, l'unite attendue guide la saisie.
     ------------------------------------------------------------------- */
  function initialiserAideLaboratoire() {
    var interpretation = document.getElementById("interpretation");
    var aide = document.getElementById("aide-interpretation");
    if (!interpretation || !aide) { return; }
    var messages = {
      POSITIF: "Resultat positif : le diagnostic est confirme par le laboratoire.",
      NEGATIF: "Resultat negatif : la recherche est restee negative.",
      NORMAL: "Valeur dans l'intervalle de reference.",
      ANORMAL: "Valeur hors de l'intervalle de reference.",
      NON_CONCLUANT: "Prelevement inexploitable : l'examen est a refaire."
    };
    function actualiser() {
      aide.textContent = messages[interpretation.value] ||
        "Choisissez une interpretation dans la liste.";
    }
    interpretation.addEventListener("change", actualiser);
    actualiser();
  }

  /* ------------------------------------------------------------- depart */
  function demarrer() {
    initialiserTheme();
    initialiserBarre();
    initialiserConfirmations();
    initialiserImc();
    initialiserFiltres();
    initialiserListesLiees();
    initialiserAideLaboratoire();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", demarrer);
  } else {
    demarrer();
  }
})();
