#!/bin/sh
# Compose le document de presentation et le depose dans docs/.
# Usage :  sh latex/construire.sh      (depuis la racine du projet)
set -e
cd "$(dirname "$0")"
NOM=EQUIPE_07_SuiviSante_Conception-base-de-donnees-suivi-consultations-patients
pdflatex -interaction=nonstopmode "$NOM.tex" >/dev/null
pdflatex -interaction=nonstopmode "$NOM.tex" >/dev/null
PAGES=$(pdfinfo "$NOM.pdf" | awk '/^Pages/ {print $2}')
echo "$NOM.pdf : $PAGES pages"
if [ "$PAGES" -gt 6 ]; then
  echo "ATTENTION : le professeur impose six pages au maximum." >&2
  exit 1
fi
mkdir -p ../docs
cp "$NOM.pdf" ../docs/
echo "copie dans docs/"
