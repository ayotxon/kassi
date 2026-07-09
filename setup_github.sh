#!/bin/bash
# Script de setup Git + GitHub pour Kassi
# Lance avec : bash setup_github.sh

set -e

echo "🚀 Initialisation du dépôt Kassi..."

# Init git
git init
git add .
git commit -m "feat: MVP Kassi — bot WhatsApp caisse simple"

echo ""
echo "✅ Dépôt git initialisé avec le premier commit."
echo ""
echo "👉 Maintenant :"
echo "   1. Va sur https://github.com/new"
echo "   2. Crée un repo nommé 'kassi' (privé)"
echo "   3. Copie l'URL SSH ou HTTPS du repo"
echo "   4. Lance ces commandes :"
echo ""
echo "      git remote add origin https://github.com/TON_USERNAME/kassi.git"
echo "      git branch -M main"
echo "      git push -u origin main"
