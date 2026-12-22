# -*- coding: utf-8 -*-
"""
Point d'entree de l'application SuiviSante.

En local   :  python app.py          (serveur de developpement Flask)
En ligne   :  gunicorn app:app       (commande de demarrage sur Render)
"""
import os

from suivisante import creer_application

app = creer_application()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=app.config["DEBUG"])
