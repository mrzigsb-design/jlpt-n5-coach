# 日本語 Coach — JLPT N5 quotidien

Un automate qui, **chaque matin**, génère une micro-leçon de japonais (≈ 10–15 min)
orientée **JLPT N5** et la publie sur un **site qui se met à jour tout seul**.
Pas de serveur à gérer : tout tourne via **GitHub Actions** + **GitHub Pages**.

> Choix d'archi : **le site est l'interface principale** (on consulte la leçon du jour
> quand on veut, sans se faire spammer par email). L'email est **optionnel** et
> désactivé par défaut.

## Comment ça marche

```
[ Cron GitHub Actions, 1×/jour, 07:00 JST ]
        ▼
main.py ── calcule le jour N depuis START_DATE (stateless, pas de base de données)
        ── charge curriculum.json[N]
        ── generator.py : appelle l'API Claude → leçon + exos (JSON validé Pydantic)
        ── publisher.py : écrit docs/days/day-NN.html + régénère docs/index.html
        ── mailer.py    : email optionnel (Resend), désactivé par défaut
        ▼
GitHub Pages sert le site : page d'accueil (leçon du jour + archive) + une page par jour
```

La progression est **calculée** (`jour = (aujourd'hui − START_DATE) + 1`), donc robuste
et sans état à stocker. Le programme N5 est dans [`curriculum.json`](curriculum.json)
(42 jours ≈ 6 semaines), Claude ne fait qu'étoffer chaque entrée.

## Fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | Orchestration du flux quotidien |
| `generator.py` | Appel API Claude → `Lesson` validée |
| `publisher.py` | Publie la page du jour + régénère l'accueil (GitHub Pages) |
| `mailer.py` | Email optionnel via Resend |
| `models.py` | Schémas Pydantic (validation du JSON de Claude) |
| `curriculum.json` | Programme N5 jour par jour |
| `templates/` | Gabarits Jinja2 : `index.html`, `day.html`, `email.html` |
| `docs/` | Sortie publiée (servie par GitHub Pages) |
| `.github/workflows/daily.yml` | Cron quotidien + bouton « Run workflow » |

## Mise en route

1. **Pousser ce dossier dans un repo GitHub.**
2. **GitHub Pages** : Settings → Pages → Source = *Deploy from a branch*, branche `main`,
   dossier `/docs`. URL : `https://<user>.github.io/<repo>/`.
3. **Secrets** (Settings → Secrets and variables → Actions → *Secrets*) :
   - `ANTHROPIC_API_KEY`
   - *(email, optionnel)* `RESEND_API_KEY`, `RECIPIENT_EMAIL`, `SENDER_EMAIL`
4. **Variables** (même écran, onglet *Variables*) :
   - `START_DATE` (ex. `2026-06-18`)
   - `CLAUDE_MODEL` (optionnel, défaut `claude-sonnet-4-6`)
   - `SEND_EMAIL` (`false` par défaut ; `true` pour activer l'email)
5. **Tester** : onglet *Actions* → *Coach Japonais N5* → **Run workflow**.
   Vérifie que `docs/days/day-01.html` est créé et committé, puis ouvre le site.

> Le cron est en **UTC** : `0 22 * * *` = **07:00 à Tokyo** (JST = UTC+9).

## Tester en local

```bash
cd jlpt-n5-coach
python -m pip install -r requirements.txt
cp .env.example .env        # renseigner ANTHROPIC_API_KEY + START_DATE
# charger les variables d'environnement puis :
python main.py
# ouvrir docs/index.html dans un navigateur
```

Sans clé API, `python smoke_test.py` génère une leçon factice pour vérifier le rendu du site.

## Étendre le programme

`curriculum.json` couvre une base N5 (kana, grammaire, ~30 kanji, vocab). Pour viser
l'examen complet, ajoute des entrées (jours 43+) avec plus de kanji et de vocabulaire ;
le format d'une entrée est documenté dans `models.py` (`CurriculumEntry`).
