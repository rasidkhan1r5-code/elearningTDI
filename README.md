# 🎓 Plateforme E-Learning Interne

Plateforme de formation en ligne pour usage interne. Permet aux collaborateurs de se former
sur les produits et services distribués par l'entreprise.

## 🚀 Démarrage rapide

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Lancer l'application
python main.py
```

L'application sera accessible sur **http://localhost:8000**

## 🔐 Identifiants de démonstration

| Rôle | Email | Mot de passe |
|------|-------|-------------|
| Administrateur | `admin@entreprise.fr` | `admin123` |
| Apprenant | `jean@entreprise.fr` | `apprenant123` |
| Apprenant | `sophie@entreprise.fr` | `apprenant123` |
| Apprenant | `lucas@entreprise.fr` | `apprenant123` |

## 📋 Fonctionnalités

### Interface Apprenant
- Tableau de bord avec progression globale
- Catalogue de formations filtrable (Produits / Services / Procédures internes)
- Lecteur de cours avec texte enrichi, images et vidéos
- Navigation séquentielle obligatoire
- Quiz (QCM et Vrai/Faux) avec résultat immédiat
- Certificat de complétion téléchargeable en PDF

### Back-office Administrateur
- Tableau de bord avec statistiques
- Gestion des utilisateurs (CRUD + activation/désactivation)
- Gestion des formations, modules et leçons
- Éditeur de quiz dynamique
- Suivi individuel des apprenants
- Export des résultats en CSV

## 🛠️ Stack Technique

- **Backend** : Python / FastAPI
- **Base de données** : SQLite (fichier local)
- **ORM** : SQLAlchemy
- **Frontend** : HTML5, CSS3, JavaScript vanilla
- **Templates** : Jinja2
- **Certificats PDF** : ReportLab
- **Authentification** : bcrypt via passlib
