# 🎥  Video Generator For Learning Path

**Générateur automatique de vidéos professionnelles à partir de présentations PowerPoint avec narration IA**

Transformez vos présentations PowerPoint en vidéos engageantes avec narration professionnelle utilisant Google Cloud Text-to-Speech.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)

---

## ✨ Fonctionnalités

- 🎤 **Narration IA professionnelle** : Voix naturelles de haute qualité (Google Cloud TTS Neural2)
- 🌍 **Multi-langues** : Français, Anglais (US & UK), et autres langues
- 🎬 **Synchronisation parfaite** : Audio parfaitement synchronisé avec les slides
- ⚡ **Automatisation complète** : Pipeline entièrement automatisé PowerPoint → Vidéo
- 🎨 **Qualité professionnelle** : Export HD optimisé pour web et mobile
- 🔧 **Configuration flexible** : Personnalisation complète (voix, vitesse, qualité)
- 📦 **Gestion moderne** : Utilise `uv` pour une gestion rapide des dépendances

---

## 📋 Table des matières

- [Installation](#-installation)
- [Configuration](#-configuration)
- [Utilisation](#-utilisation)
- [Exemples](#-exemples)
- [Options avancées](#-options-avancées)
- [Structure du projet](#-structure-du-projet)
- [Voix disponibles](#-voix-disponibles)
- [Développement](#-développement)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## 🚀 Installation

### Prérequis

- **Python 3.9+**
- **uv** (gestionnaire de packages) : [Installation](https://github.com/astral-sh/uv)
- **ffmpeg via moviepy** (pour le traitement vidéo)
- **Clé API Google Cloud** (pour Text-to-Speech)

### Installation de ffmpeg

**macOS** :
```bash
brew install ffmpeg
```

**Ubuntu/Debian** :
```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

**Windows** :
```bash
# Avec Chocolatey
choco install ffmpeg

# Ou télécharger depuis : https://ffmpeg.org/download.html
```

### Installation du projet
```bash
# 1. Cloner le repository
git clone https://github.com/yourusername/mlops-video-generator.git
cd mlops-video-generator

# 2. Installer avec uv
uv sync

# 3. Installer en mode éditable (optionnel)
uv pip install -e .
```

---

## ⚙️ Configuration

### 1. Obtenir une clé API Google Cloud

1. Aller sur [Google Cloud Console](https://console.cloud.google.com/)
2. Créer un projet ou sélectionner un projet existant
3. Aller dans **APIs & Services → Credentials**
4. Cliquer sur **CREATE CREDENTIALS → API key**
5. Copier la clé générée
6. **Activer l'API Text-to-Speech** :
   - Menu → **APIs & Services → Library**
   - Rechercher **"Cloud Text-to-Speech API"**
   - Cliquer **ENABLE**

### 2. Configurer la clé API

**Option A : Variable d'environnement (recommandé)**
```bash
export GOOGLE_API_KEY="votre_clé_api_ici"
```

**Option B : Fichier `.env`**
```bash
# Copier le fichier exemple
cp .env.example .env

# Éditer .env et ajouter votre clé
GOOGLE_API_KEY=votre_clé_api_ici
```

**Option C : Ligne de commande**
```bash
mlops-video generate presentation.pdf --api-key "votre_clé_api_ici"
```

---

## 🎯 Utilisation

### Utilisation basique
```bash
# 1. Exporter votre PowerPoint en PDF
# Fichier → Exporter → PDF

# 2. Générer la vidéo (français par défaut)
uv run python -m video_generator generate presentation.pdf
```

### Avec options
```bash
# Vidéo en anglais
uv run python -m video_generator generate presentation.pdf --language en

# Spécifier le fichier de sortie
uv run python -m video_generator generate presentation.pdf -o my_video.mp4

# Utiliser une voix prédéfinie
uv run python -m video_generator generate presentation.pdf --voice en-us-female-1

# Mode verbose pour debug
uv run python -m video_generator generate presentation.pdf --verbose
```

---

## 📚 Exemples

### Exemple 1 : Vidéo française simple
```bash
uv run python -m video_generator generate mlops_presentation.pdf
```

**Résultat** :
- ✅ Fichier : `mlops_presentation.mp4`
- ✅ Langue : Français
- ✅ Voix : fr-FR-Neural2-B (masculine)
- ✅ Durée : ~3 minutes

### Exemple 2 : Vidéo anglaise professionnelle
```bash
uv run python -m video_generator generate presentation.pdf \
    --language en \
    --voice en-us-male-1 \
    --output professional_video.mp4
```

### Exemple 3 : Personnalisation avancée
```bash
uv run python -m video_generator generate presentation.pdf \
    --language en \
    --voice en-gb-female \
    --speaking-rate 1.1 \
    --pitch 2.0 \
    --fps 30 \
    --bitrate 5M \
    --preset slow \
    --keep-temp \
    --verbose
```

### Exemple 4 : Production batch
```bash
# Générer plusieurs vidéos
for file in presentations/*.pdf; do
    uv run python -m video_generator generate "$file" \
        --language en \
        --output "videos/$(basename "$file" .pdf).mp4"
done
```

---

## 🎛️ Options avancées

### Commandes disponibles
```bash
# Aide générale
uv run python -m video_generator --help

# Aide sur une commande
uv run python -m video_generator generate --help

# Lister les voix disponibles
uv run python -m video_generator voices

# Filtrer par langue
uv run python -m video_generator voices -l en

# Valider la configuration
uv run python -m video_generator validate presentation.pdf

# Voir la configuration actuelle
uv run python -m video_generator config
```

### Options de génération

| Option | Description | Valeur par défaut |
|--------|-------------|-------------------|
| `--language, -l` | Langue de narration (fr, en) | `fr` |
| `--output, -o` | Fichier de sortie | `input.mp4` |
| `--voice` | Nom de voix ou preset | Auto selon langue |
| `--api-key` | Clé API Google Cloud | `$GOOGLE_API_KEY` |
| `--speaking-rate` | Vitesse de parole (0.25-4.0) | 0.95 (fr), 1.0 (en) |
| `--pitch` | Hauteur de voix (-20.0-20.0) | `0.0` |
| `--fps` | Images par seconde | `24` |
| `--bitrate` | Débit vidéo | `3000k` |
| `--preset` | Preset ffmpeg | `medium` |
| `--method` | Méthode de création | `sequence` |
| `--keep-temp` | Garder fichiers temporaires | `false` |
| `--verbose, -v` | Mode verbeux | `false` |

---

## 🗂️ Structure du projet
```
mlops-video-generator/
├── src/
│   └── video_generator/
│       ├── __init__.py          # Package principal
│       ├── __main__.py          # Point d'entrée module
│       ├── cli.py               # Interface ligne de commande
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py        # Configuration Pydantic
│       │   ├── converter.py     # Conversion PDF → Images
│       │   ├── audio_generator.py  # Génération audio TTS
│       │   └── video_creator.py    # Création vidéo MoviePy
│       ├── utils/
│       │   ├── __init__.py
│       │   └── logger.py        # Logging avec Rich
│       └── data/
│           ├── __init__.py
│           ├── narrations_fr.py  # Textes français
│           └── narrations_en.py  # Textes anglais
├── tests/                       # Tests unitaires
├── examples/                    # Fichiers d'exemple
├── pyproject.toml              # Configuration projet
├── README.md                   # Ce fichier
├── .env.example                # Exemple configuration
└── .gitignore                  # Fichiers ignorés
```

---

## 🎙️ Voix disponibles

### Voix françaises

| Preset | Voix | Genre | Description |
|--------|------|-------|-------------|
| `fr-male-1` | fr-FR-Neural2-B | Masculin | Professionnel, naturel ⭐ |
| `fr-male-2` | fr-FR-Neural2-D | Masculin | Alternative |
| `fr-female-1` | fr-FR-Neural2-A | Féminin | Naturelle, claire |
| `fr-female-2` | fr-FR-Neural2-C | Féminin | Alternative |

### Voix anglaises (US)

| Preset | Voix | Genre | Description |
|--------|------|-------|-------------|
| `en-us-male-1` | en-US-Neural2-J | Masculin | Professionnel ⭐ |
| `en-us-male-2` | en-US-Neural2-D | Masculin | Voix profonde |
| `en-us-female-1` | en-US-Neural2-C | Féminin | Claire, naturelle |
| `en-us-female-2` | en-US-Neural2-F | Féminin | Chaleureuse |

### Voix anglaises (UK)

| Preset | Voix | Genre | Description |
|--------|------|-------|-------------|
| `en-gb-male` | en-GB-Neural2-B | Masculin | Accent britannique |
| `en-gb-female` | en-GB-Neural2-A | Féminin | Accent britannique |

**Tester les voix** : [Google Cloud TTS Demo](https://cloud.google.com/text-to-speech)

---

## 👨‍💻 Développement

### Installation pour développement
```bash
# Cloner et installer avec dépendances dev
git clone https://github.com/yourusername/mlops-video-generator.git
cd mlops-video-generator
uv sync --dev
```

### Lancer les tests
```bash
# Tests unitaires
uv run pytest

# Avec couverture
uv run pytest --cov=src/video_generator --cov-report=html

# Tests spécifiques
uv run pytest tests/test_converter.py -v
```

### Formatage et linting
```bash
# Formater le code
uv run black src tests

# Vérifier le style
uv run ruff check src tests

# Correction automatique
uv run ruff check src tests --fix

# Type checking
uv run mypy src
```

### Pré-commit hooks
```bash
# Installer les hooks
uv run pre-commit install

# Lancer manuellement
uv run pre-commit run --all-files
```

---

## 🐛 Troubleshooting

### Problème : "No such file or directory: 'ffmpeg'"

**Solution** : Installer ffmpeg
```bash
# macOS
brew install ffmpeg

# Ubuntu
sudo apt-get install ffmpeg
```

### Problème : "API key not configured"

**Solution** : Définir la clé API
```bash
export GOOGLE_API_KEY="votre_clé_ici"
```

### Problème : "Failed to spawn: mlops-video"

**Solution** : Utiliser le module Python directement
```bash
uv run python -m video_generator generate presentation.pdf
```

### Problème : "Input file must be PDF"

**Solution** : Exporter votre PowerPoint en PDF
- PowerPoint : Fichier → Exporter → PDF
- Keynote : Fichier → Exporter vers → PDF

### Problème : Vidéo trop volumineuse

**Solution** : Réduire le bitrate
```bash
uv run python -m video_generator generate presentation.pdf --bitrate 2000k
```

### Problème : Narration trop rapide/lente

**Solution** : Ajuster la vitesse
```bash
# Plus lent (0.8x)
uv run python -m video_generator generate presentation.pdf --speaking-rate 0.8

# Plus rapide (1.2x)
uv run python -m video_generator generate presentation.pdf --speaking-rate 1.2
```

### Logs de debug
```bash
# Mode verbose pour plus d'informations
uv run python -m video_generator generate presentation.pdf --verbose --keep-temp
```

---

## 💰 Coûts Google Cloud

### Text-to-Speech API

- **Gratuit** : 1 million de caractères par mois
- **Après** : 16$ par million de caractères
- **Vidéo moyenne** : ~2,500 caractères = **GRATUIT** ✅

### Optimisation des coûts

- Réutilisez les fichiers audio générés (dossier `temp_*/audio/`)
- Testez vos narrations avant génération finale
- Une vidéo de 3 minutes ≈ 2,500 caractères ≈ **GRATUIT**

---

## 🤝 Contribution

Les contributions sont les bienvenues ! Voici comment contribuer :

1. **Fork** le projet
2. **Créer** une branche (`git checkout -b feature/AmazingFeature`)
3. **Commit** vos changements (`git commit -m 'Add AmazingFeature'`)
4. **Push** vers la branche (`git push origin feature/AmazingFeature`)
5. **Ouvrir** une Pull Request

### Guidelines

- Suivre le style PEP 8
- Ajouter des tests pour les nouvelles fonctionnalités
- Mettre à jour la documentation
- Tester localement avant de soumettre

---

## 📄 License

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

## 👤 Auteur

**Fallou Dieng**
- GitHub: [@yourusername](https://github.com/yourusername)
- Email: fallou.dieng@axa.com

---

## 🙏 Remerciements

- [Google Cloud Text-to-Speech](https://cloud.google.com/text-to-speech) - API de synthèse vocale
- [MoviePy](https://zulko.github.io/moviepy/) - Édition vidéo Python
- [uv](https://github.com/astral-sh/uv) - Gestionnaire de packages rapide
- [Pydantic](https://docs.pydantic.dev/) - Validation de données
- [Rich](https://rich.readthedocs.io/) - Interface CLI élégante

---

## 🔗 Liens utiles

- [Documentation Google Cloud TTS](https://cloud.google.com/text-to-speech/docs)
- [Guide MoviePy](https://zulko.github.io/moviepy/getting_started/quick_presentation.html)
- [Documentation uv](https://github.com/astral-sh/uv)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)

---

## 📈 Roadmap

- [ ] Support de plus de langues (espagnol, allemand, etc.)
- [ ] Interface web (Streamlit/Gradio)
- [ ] Sous-titres automatiques
- [ ] Transitions entre slides
- [ ] Effets visuels (zoom, pan)
- [ ] Support vidéo de fond
- [ ] Musique de fond
- [ ] Templates de présentation
- [ ] Export multi-formats (MP4, WebM, AVI)
- [ ] Intégration CI/CD

---

## ⭐ Star History

Si ce projet vous aide, n'hésitez pas à lui donner une étoile ⭐ !

---

**Made with ❤️ for MLOps Learning Path**