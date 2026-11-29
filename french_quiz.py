#!/usr/bin/env python3
"""
French A1–B1 practice quiz  ·  version 4
----------------------------------------
Grammar questions are GENERATED from verb tables and word lists, so you get
new sentences every session instead of memorising the same ones.
Option 2 (B1 grammar) drills si clauses, participle agreement, y/en, dont,
the plus-que-parfait, basic subjunctive and venir de / il y a.
Vocabulary questions come in two styles (fill the gap / English → French),
and the words you've practised least come first.

Run it with:   python3 french_quiz.py      (Windows: python french_quiz.py)
Type  q  at any question to stop early and see your report.

- Accents: right except for accents = counted correct, but flagged.
- Each answer is timed; anything over 40 seconds is noted as slow.
- Every wrong answer gets a mistake type (wrong tense, COD/COI mix-up, spelling…).
- Each report is saved in the "reports" folder next to this file,
  so you can upload it to Claude for a review.
"""

import json
import os
import random
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

# ===========================================================================
# GRAMMAR QUESTION GENERATORS
# Each generator returns a question dict:
#   {"id", "prompt", "answers": [...], "topic", "level", "kind": "G", "alt": {form: [type, why]}}
# ===========================================================================

VOWELS = "aeiouyàâäéèêëîïôöûùüœh"


def starts_vowel(w):
    return bool(w) and w[0].lower() in VOWELS


# ---------------------------------------------------------------------------
# Verbs
# ---------------------------------------------------------------------------
# person index: 0 je, 1 tu, 2 il/elle, 3 nous, 4 vous, 5 ils/elles

IRREGULAR_PRESENT = {
    "être": ["suis", "es", "est", "sommes", "êtes", "sont"],
    "avoir": ["ai", "as", "a", "avons", "avez", "ont"],
    "aller": ["vais", "vas", "va", "allons", "allez", "vont"],
    "faire": ["fais", "fais", "fait", "faisons", "faites", "font"],
    "venir": ["viens", "viens", "vient", "venons", "venez", "viennent"],
    "prendre": ["prends", "prends", "prend", "prenons", "prenez", "prennent"],
    "pouvoir": ["peux", "peux", "peut", "pouvons", "pouvez", "peuvent"],
    "vouloir": ["veux", "veux", "veut", "voulons", "voulez", "veulent"],
    "dire": ["dis", "dis", "dit", "disons", "dites", "disent"],
    "voir": ["vois", "vois", "voit", "voyons", "voyez", "voient"],
    "sortir": ["sors", "sors", "sort", "sortons", "sortez", "sortent"],
    "partir": ["pars", "pars", "part", "partons", "partez", "partent"],
    "lire": ["lis", "lis", "lit", "lisons", "lisez", "lisent"],
    "écrire": ["écris", "écris", "écrit", "écrivons", "écrivez", "écrivent"],
    "boire": ["bois", "bois", "boit", "buvons", "buvez", "boivent"],
    "mettre": ["mets", "mets", "met", "mettons", "mettez", "mettent"],
    "finir": ["finis", "finis", "finit", "finissons", "finissez", "finissent"],
    "choisir": ["choisis", "choisis", "choisit", "choisissons", "choisissez", "choisissent"],
}
FUTURE_STEMS = {
    "être": "ser", "avoir": "aur", "aller": "ir", "faire": "fer", "venir": "viendr",
    "pouvoir": "pourr", "vouloir": "voudr", "voir": "verr",
}
PARTICIPLES = {
    "être": "été", "avoir": "eu", "aller": "allé", "faire": "fait", "venir": "venu", "prendre": "pris",
    "pouvoir": "pu", "vouloir": "voulu", "dire": "dit", "voir": "vu", "sortir": "sorti", "partir": "parti",
    "lire": "lu", "écrire": "écrit", "boire": "bu", "mettre": "mis", "finir": "fini", "choisir": "choisi",
}
ETRE_VERBS = {"aller", "venir", "sortir", "partir", "arriver", "rester", "rentrer"}
EASY_IRREGULARS = {"être", "avoir", "aller", "faire"}

# verb: (complement, tenses it is used in)
ALL_T = ("present", "passé composé", "imparfait", "futur simple", "conditional")
VERBS = {
    "jouer": ("au tennis", ALL_T),
    "parler": ("avec les voisins", ALL_T),
    "travailler": ("dans un café", ALL_T),
    "regarder": ("un film", ALL_T),
    "écouter": ("la radio", ALL_T),
    "préparer": ("le dîner", ALL_T),
    "chercher": ("un appartement", ALL_T),
    "arriver": ("à la gare à 8 heures", ("present", "passé composé", "imparfait", "futur simple")),
    "rester": ("à la maison", ALL_T),
    "rentrer": ("tard", ALL_T),
    "finir": ("le travail à 18 heures", ("present", "passé composé", "imparfait", "futur simple")),
    "choisir": ("un dessert", ALL_T),
    "être": ("à la maison le soir", ("present", "imparfait", "futur simple", "conditional")),
    "avoir": ("beaucoup de travail", ("present", "passé composé", "imparfait", "futur simple")),
    "aller": ("au marché", ALL_T),
    "faire": ("les courses", ALL_T),
    "venir": ("en ville", ALL_T),
    "prendre": ("le bus", ALL_T),
    "pouvoir": ("sortir le soir", ("present", "imparfait", "futur simple", "conditional")),
    "vouloir": ("un café", ("present", "imparfait", "conditional")),
    "dire": ("bonjour aux voisins", ALL_T),
    "voir": ("des amis", ALL_T),
    "sortir": ("avec des amis", ALL_T),
    "partir": ("en vacances", ALL_T),
    "lire": ("le journal", ALL_T),
    "écrire": ("des e-mails", ALL_T),
    "boire": ("un café", ALL_T),
    "mettre": ("un manteau", ALL_T),
}

PRES_ENDINGS_ER = ["e", "es", "e", "ons", "ez", "ent"]
IMP_ENDINGS = ["ais", "ais", "ait", "ions", "iez", "aient"]
FUT_ENDINGS = ["ai", "as", "a", "ons", "ez", "ont"]
AVOIR_P = IRREGULAR_PRESENT["avoir"]
ETRE_P = IRREGULAR_PRESENT["être"]
AVOIR_IMP = ["avais", "avais", "avait", "avions", "aviez", "avaient"]


def present(verb, p):
    if verb in IRREGULAR_PRESENT:
        return IRREGULAR_PRESENT[verb][p]
    return verb[:-2] + PRES_ENDINGS_ER[p]


def imparfait(verb, p):
    stem = "ét" if verb == "être" else present(verb, 3)[:-3]
    return stem + IMP_ENDINGS[p]


def fut_stem(verb):
    if verb in FUTURE_STEMS:
        return FUTURE_STEMS[verb]
    return verb[:-1] if verb.endswith("re") else verb


def futur(verb, p):
    return fut_stem(verb) + FUT_ENDINGS[p]


def conditional(verb, p):
    return fut_stem(verb) + IMP_ENDINGS[p]


def participle(verb):
    return PARTICIPLES.get(verb, verb[:-2] + "é")


def agree(pp, gender, number):
    if pp.endswith("s"):
        return pp + ("e" if gender == "f" else "") + ("s" if gender == "f" and number == "p" else "")
    return pp + ("e" if gender == "f" else "") + ("s" if number == "p" else "")


def passe_compose(verb, p, gender="m", number="s"):
    if verb in ETRE_VERBS:
        return f"{ETRE_P[p]} {agree(participle(verb), gender, number)}"
    return f"{AVOIR_P[p]} {participle(verb)}"


def form(verb, tense, p, gender="m", number="s"):
    return {
        "present": present, "imparfait": imparfait, "futur simple": futur, "conditional": conditional,
    }[tense](verb, p) if tense != "passé composé" else passe_compose(verb, p, gender, number)


# subject text, person, gender options, number options, label
SUBJECTS = [
    ("je", 0, "mf", "s"), ("tu", 1, "mf", "s"), ("il", 2, "m", "s"), ("elle", 2, "f", "s"),
    ("nous", 3, "mf", "p"), ("vous", 4, "mf", "sp"), ("ils", 5, "m", "p"), ("elles", 5, "f", "p"),
    ("Pierre", 2, "m", "s"), ("Marie", 2, "f", "s"), ("mes parents", 5, "m", "p"), ("mes sœurs", 5, "f", "p"),
]
PERSON_NAMES = ["je", "tu", "il/elle", "nous", "vous", "ils/elles"]

CUES = {
    "present": ["D'habitude, ", "Tous les jours, ", "Le samedi, ", "En général, "],
    "passé composé": ["Hier, ", "La semaine dernière, ", "Hier soir, ", "Samedi dernier, "],
    "imparfait": ["Autrefois, ", "Quand j'étais enfant, ", "À cette époque-là, "],
    "futur simple": ["Demain, ", "L'année prochaine, ", "La semaine prochaine, "],
}
TENSE_TOPIC = {
    "present": "Present tense", "passé composé": "Passé composé", "imparfait": "Imparfait",
    "futur simple": "Futur simple", "conditional": "Conditional",
}


def gen_verb(rng, tense=None):
    candidates = [v for v in VERBS if tense is None or tense in VERBS[v][1]]
    verb = rng.choice(candidates)
    comp, tenses = VERBS[verb]
    tense = tense or rng.choice(tenses)
    subj, p, genders, numbers = rng.choice(SUBJECTS)

    answers = []
    for g in genders:
        for n in numbers:
            f_ = form(verb, tense, p, g, n)
            if f_ not in answers:
                answers.append(f_)
    if p == 4 and tense == "passé composé" and verb in ETRE_VERBS:
        pass  # vous: all four agreements already accepted

    first = answers[0]
    if subj == "je" and starts_vowel(first):
        subject_txt = "j'"
        gap = f"j'______ ({verb})"
    else:
        subject_txt = subj
        gap = f"{subj} ______ ({verb})"

    if tense == "conditional":
        avoir_imp = AVOIR_IMP[p]
        si_subj = "j'" if subj == "je" else subj + " "
        si = "S'" if subj in ("il", "ils") else "Si "
        cue = f"{si}{si_subj}{avoir_imp} plus de temps, " if si == "Si " else f"S'{subj} {avoir_imp} plus de temps, "
        tag = ""
        pron = {"Pierre": "il", "Marie": "elle", "mes parents": "ils", "mes sœurs": "elles"}.get(subj)
        if pron:
            gap = f"{pron} ______ ({verb})"
    else:
        cue = rng.choice(CUES[tense])
        tag = "  (futur simple)" if tense == "futur simple" else ""
    prompt = f"{cue}{gap} {comp}.{tag}"
    prompt = prompt[0].upper() + prompt[1:]

    # Alternative forms → precise diagnosis
    alt = {}
    for t in ALL_T:
        if t == tense:
            continue
        for g in genders:
            for n in numbers:
                alt.setdefault(form(verb, t, p, g, n),
                               [f"Wrong tense ({t} instead of {tense})", f"__HINT__{tense}"])
    for q_ in range(6):
        if q_ != p:
            f_ = form(verb, tense, q_)
            alt.setdefault(f_, ["Wrong person (ending)",
                                f"That's the {PERSON_NAMES[q_]} form. The subject here is “{subj}”."])
    alt.setdefault(verb, ["Not conjugated", "You left the verb in the infinitive. Conjugate it for the subject."])
    for a in answers:
        alt.pop(a, None)

    if tense == "passé composé":
        topic = "Passé composé (être)" if verb in ETRE_VERBS else "Passé composé (avoir)"
        level = "A2"
    elif tense == "present":
        topic = "Present tense (-er verbs)" if verb.endswith("er") and verb not in IRREGULAR_PRESENT else "Present tense (irregular)"
        level = "A1" if (verb.endswith("er") and verb != "aller") or verb in EASY_IRREGULARS else "A2"
    elif tense == "conditional":
        topic, level = "Conditional", "B1"
    else:
        topic, level = TENSE_TOPIC[tense], "A2"
    return {"prompt": prompt, "answers": answers, "topic": topic, "level": level, "alt": alt}


# ---------------------------------------------------------------------------
# COD / COI pronouns
# ---------------------------------------------------------------------------
# inf, tu present, je present, participle, extra complement
COD_VERBS = [
    ("voir", "vois", "vois", "vu", ""), ("appeler", "appelles", "appelle", "appelé", ""),
    ("aider", "aides", "aide", "aidé", ""), ("inviter", "invites", "invite", "invité", ""),
    ("attendre", "attends", "attends", "attendu", ""), ("écouter", "écoutes", "écoute", "écouté", ""),
]
COI_VERBS = [
    ("parler", "parles", "parle", "parlé", ""), ("téléphoner", "téléphones", "téléphone", "téléphoné", ""),
    ("écrire", "écris", "écris", "écrit", ""), ("répondre", "réponds", "réponds", "répondu", ""),
    ("envoyer", "envoies", "envoie", "envoyé", "un message"), ("dire", "dis", "dis", "dit", "bonjour"),
]
# text, gender, number, text after à
PERSONS = [
    ("Marie", "f", "s", "à Marie"), ("Paul", "m", "s", "à Paul"), ("ta voisine", "f", "s", "à ta voisine"),
    ("ton frère", "m", "s", "à ton frère"), ("tes parents", "m", "p", "à tes parents"),
    ("tes amies", "f", "p", "à tes amies"), ("les enfants", "m", "p", "aux enfants"),
    ("le professeur", "m", "s", "au professeur"),
]


def gen_pronoun(rng):
    is_cod = rng.random() < 0.5
    inf, tu, je, pp, extra = rng.choice(COD_VERBS if is_cod else COI_VERBS)
    person, g, n, a_person = rng.choice(PERSONS)
    obj = person if is_cod else a_person
    ex = f" {extra}" if extra else ""
    mode = rng.choice(["present", "negative", "pc", "proche"])

    def cod_pron(next_word):
        if n == "p":
            return "les"
        return "l'" if starts_vowel(next_word) else ("la" if g == "f" else "le")

    coi_pron = "leur" if n == "p" else "lui"

    if mode == "present":
        ans = cod_pron(je) if is_cod else coi_pron
        prompt = f"Tu {tu}{ex} {obj} ? — Oui, je ______ {je}{ex}."
    elif mode == "negative":
        ans = cod_pron(je) if is_cod else coi_pron
        neg_ex = (" de " + ex.split(" ", 2)[2]) if ex.startswith((" un ", " une ")) else ex
        prompt = f"Tu {tu}{ex} {obj} ? — Non, je ne ______ {je} pas{neg_ex}."
    elif mode == "pc":
        if is_cod:
            ans = "les" if n == "p" else "l'"
            prompt = f"Tu as {pp} {obj} ? — Oui, je ______ ai {agree(pp, g, n)}."
        else:
            ans = coi_pron
            prompt = f"Tu as {pp}{ex} {obj} ? — Oui, je ______ ai {pp}{ex}."
    else:
        ans = cod_pron(inf) if is_cod else coi_pron
        prompt = f"Tu vas {inf}{ex} {obj} ? — Oui, je vais ______ {inf}{ex}."
    return {"prompt": prompt, "answers": [ans], "topic": "COD / COI pronouns", "level": "A2"}


# ---------------------------------------------------------------------------
# Adjective agreement
# ---------------------------------------------------------------------------
# m, f, mp, fp
PEOPLE_ADJ = [
    ("content", "contente", "contents", "contentes"), ("fatigué", "fatiguée", "fatigués", "fatiguées"),
    ("heureux", "heureuse", "heureux", "heureuses"), ("gentil", "gentille", "gentils", "gentilles"),
    ("sérieux", "sérieuse", "sérieux", "sérieuses"), ("sportif", "sportive", "sportifs", "sportives"),
    ("grand", "grande", "grands", "grandes"), ("occupé", "occupée", "occupés", "occupées"),
    ("prêt", "prête", "prêts", "prêtes"), ("malade", "malade", "malades", "malades"),
]
THING_ADJ = [
    ("ouvert", "ouverte", "ouverts", "ouvertes"), ("fermé", "fermée", "fermés", "fermées"),
    ("vieux", "vieille", "vieux", "vieilles"), ("beau", "belle", "beaux", "belles"),
    ("nouveau", "nouvelle", "nouveaux", "nouvelles"), ("blanc", "blanche", "blancs", "blanches"),
    ("cher", "chère", "chers", "chères"), ("petit", "petite", "petits", "petites"),
]
PEOPLE_N = [("Ma sœur", "f", "s"), ("Mon frère", "m", "s"), ("Mes amies", "f", "p"), ("Mes cousins", "m", "p"),
            ("Ma mère", "f", "s"), ("Mon père", "m", "s"), ("Les étudiantes", "f", "p"), ("Les enfants", "m", "p")]
THING_N = [("La maison", "f", "s"), ("Le magasin", "m", "s"), ("Les fenêtres", "f", "p"), ("Les livres", "m", "p"),
           ("La voiture", "f", "s"), ("Les chaussures", "f", "p"), ("Le musée", "m", "s"), ("Les portes", "f", "p")]


def gen_adjective(rng):
    if rng.random() < 0.5:
        noun, g, n = rng.choice(PEOPLE_N)
        adj = rng.choice(PEOPLE_ADJ)
    else:
        noun, g, n = rng.choice(THING_N)
        adj = rng.choice(THING_ADJ)
    idx = {("m", "s"): 0, ("f", "s"): 1, ("m", "p"): 2, ("f", "p"): 3}[(g, n)]
    ans = adj[idx]
    verb = "est" if n == "s" else "sont"
    regular = adj[1] == adj[0] + "e" or adj[1] == adj[0]
    return {"prompt": f"{noun} {verb} très ______ ({adj[0]}).", "answers": [ans],
            "topic": "Adjective agreement", "level": "A1" if regular else "A2"}


# ---------------------------------------------------------------------------
# Plurals
# ---------------------------------------------------------------------------
PLURALS = [
    ("un", "livre", "livres", "A1"), ("une", "chaise", "chaises", "A1"), ("un", "ami", "amis", "A1"),
    ("un", "prix", "prix", "A2"), ("un", "repas", "repas", "A2"), ("un", "nez", "nez", "A2"),
    ("un", "bras", "bras", "A2"), ("un", "choix", "choix", "A2"), ("un", "pays", "pays", "A2"),
    ("une", "fois", "fois", "A2"), ("un", "gâteau", "gâteaux", "A2"), ("un", "bateau", "bateaux", "A2"),
    ("un", "cadeau", "cadeaux", "A2"), ("un", "chapeau", "chapeaux", "A2"), ("un", "manteau", "manteaux", "A2"),
    ("un", "oiseau", "oiseaux", "A2"), ("un", "journal", "journaux", "A2"), ("un", "animal", "animaux", "A2"),
    ("un", "cheval", "chevaux", "A2"), ("un", "hôpital", "hôpitaux", "A2"), ("un", "jeu", "jeux", "A2"),
    ("un", "cheveu", "cheveux", "A2"), ("un", "neveu", "neveux", "A2"), ("un", "bijou", "bijoux", "B1"),
    ("un", "genou", "genoux", "B1"), ("un", "œil", "yeux", "A2"),
    ("un", "bureau", "bureaux", "A2"), ("un", "tableau", "tableaux", "A2"), ("un", "drapeau", "drapeaux", "A2"),
    ("un", "lieu", "lieux", "A2"), ("un", "feu", "feux", "A2"), ("un", "fils", "fils", "A2"), ("un", "mois", "mois", "A2"),
    ("une", "souris", "souris", "A2"), ("un", "travail", "travaux", "B1"), ("un", "festival", "festivals", "B1"),
    ("un", "pneu", "pneus", "B1"), ("une", "voix", "voix", "A2"), ("un", "repas", "repas", "A2"),
]


def gen_plural(rng):
    art, sg, pl, lvl = rng.choice(PLURALS)
    return {"prompt": f"Plural: {art} {sg} → des ______", "answers": [pl], "topic": "Plurals", "level": lvl}


# ---------------------------------------------------------------------------
# Articles, negation, quantity, likes
# ---------------------------------------------------------------------------
# noun, gender (m/f/p), eat/drink, quantities
FOODS = [
    ("pain", "m", "eat", ["beaucoup", "un peu"]), ("fromage", "m", "eat", ["un kilo", "un peu", "beaucoup"]),
    ("viande", "f", "eat", ["un kilo", "beaucoup", "un peu"]), ("salade", "f", "eat", ["beaucoup", "un peu"]),
    ("soupe", "f", "eat", ["beaucoup", "un peu"]), ("riz", "m", "eat", ["un kilo", "un paquet", "un peu"]),
    ("confiture", "f", "eat", ["un pot", "un peu"]), ("légumes", "p", "eat", ["un kilo", "beaucoup"]),
    ("fruits", "p", "eat", ["un kilo", "beaucoup"]), ("pâtes", "p", "eat", ["un paquet", "beaucoup"]),
    ("eau", "f", "drink", ["une bouteille", "un verre", "beaucoup"]),
    ("lait", "m", "drink", ["une bouteille", "un verre", "un peu"]),
    ("café", "m", "drink", ["une tasse", "beaucoup", "un peu"]), ("thé", "m", "drink", ["une tasse", "beaucoup"]),
    ("jus d'orange", "m", "drink", ["une bouteille", "un verre"]), ("huile", "f", "eat", ["une bouteille", "un peu"]),
]
ACTION = {"eat": ("mange", "mange"), "drink": ("bois", "bois")}


def gen_article(rng):
    noun, g, kind, quants = rng.choice(FOODS)
    v = starts_vowel(noun)
    verb = ACTION[kind][0] if noun != "huile" else "achète"
    mode = rng.choice(["partitive", "negative", "quantity", "likes"])
    if mode == "partitive":
        ans = "de l'" if v and g != "p" else {"m": "du", "f": "de la", "p": "des"}[g]
        return {"prompt": f"Le matin, je {verb} ______ {noun}." if noun != "huile" else f"J'achète ______ {noun}.",
                "answers": [ans], "topic": "Articles (du / de la / des)", "level": "A1",
                "alt": {"de": ["Wrong article", "Only use de alone after a negative or a quantity."]}}
    if mode == "negative":
        ans = "d'" if v else "de"
        tmpl = rng.choice([f"Je ne {verb} pas ______ {noun}." if noun != "huile" else f"Je n'achète pas ______ {noun}.",
                           f"Il n'y a pas ______ {noun} dans la cuisine."])
        return {"prompt": tmpl, "answers": [ans], "topic": "Negation + de", "level": "A2"}
    if mode == "quantity":
        ans = "d'" if v else "de"
        q = rng.choice(quants)
        frame = "Je bois" if q in ("un verre", "une tasse") else "J'achète"
        return {"prompt": f"{frame} {q} ______ {noun}.", "answers": [ans], "topic": "Quantity + de", "level": "A2"}
    ans = "l'" if v and g != "p" else {"m": "le", "f": "la", "p": "les"}[g]
    lv = rng.choice(["J'aime beaucoup", "Je déteste", "Je préfère", "J'adore"])
    return {"prompt": f"{lv} ______ {noun}.", "answers": [ans], "topic": "Articles with likes (le / la / les)", "level": "A2"}


# ---------------------------------------------------------------------------
# Possessive pronouns
# ---------------------------------------------------------------------------
OBJECTS = [("sac", "m", "s"), ("livre", "m", "s"), ("stylo", "m", "s"), ("valise", "f", "s"), ("voiture", "f", "s"),
           ("clé", "f", "s"), ("billets", "m", "p"), ("livres", "m", "p"), ("clés", "f", "p"), ("chaussures", "f", "p")]
POSS = {
    "mien": {("m", "s"): "le mien", ("f", "s"): "la mienne", ("m", "p"): "les miens", ("f", "p"): "les miennes"},
    "tien": {("m", "s"): "le tien", ("f", "s"): "la tienne", ("m", "p"): "les tiens", ("f", "p"): "les tiennes"},
    "sien": {("m", "s"): "le sien", ("f", "s"): "la sienne", ("m", "p"): "les siens", ("f", "p"): "les siennes"},
    "nôtre": {("m", "s"): "le nôtre", ("f", "s"): "la nôtre", ("m", "p"): "les nôtres", ("f", "p"): "les nôtres"},
    "vôtre": {("m", "s"): "le vôtre", ("f", "s"): "la vôtre", ("m", "p"): "les vôtres", ("f", "p"): "les vôtres"},
    "leur": {("m", "s"): "le leur", ("f", "s"): "la leur", ("m", "p"): "les leurs", ("f", "p"): "les leurs"},
}
OWNERS = {"moi": "mien", "toi": "tien", "lui": "sien", "elle": "sien", "nous": "nôtre", "vous": "vôtre",
          "eux": "leur", "elles": "leur"}


def gen_possessive(rng):
    obj, g, n = rng.choice(OBJECTS)
    dem = "Ces" if n == "p" else ("Cette" if g == "f" else "Ce")
    be, cest = ("sont", "ce sont") if n == "p" else ("est", "c'est")
    if rng.random() < 0.35:
        owner = rng.choice(["toi", "vous"])
        answers = [POSS["mien"][(g, n)]] + ([POSS["nôtre"][(g, n)]] if owner == "vous" else [])
        prompt = f"{dem} {obj} {be} à {owner} ? — Oui, {cest} ______ ."
        level = "A2"
    else:
        owner = rng.choice(list(OWNERS))
        answers = [POSS[OWNERS[owner]][(g, n)]]
        prompt = f"{dem} {obj} {be} à {owner} : {cest} ______ ."
        level = "A2" if owner in ("moi", "toi") else "B1"
    return {"prompt": prompt, "answers": answers, "topic": "Possessive pronouns", "level": level}


# ---------------------------------------------------------------------------
# Prepositions
# ---------------------------------------------------------------------------
CITIES = ["Paris", "Caen", "Lyon", "Montréal", "Rome", "Londres", "Bruxelles"]
FEM_COUNTRIES = ["France", "Italie", "Espagne", "Belgique", "Suisse", "Allemagne", "Angleterre", "Chine", "Irlande"]
MASC_COUNTRIES = ["Canada", "Japon", "Portugal", "Mexique", "Maroc", "Brésil"]
PLURAL_COUNTRIES = ["États-Unis", "Pays-Bas"]
CHEZ = [("médecin", "chez le"), ("dentiste", "chez le"), ("coiffeur", "chez le"), ("coiffeuse", "chez la"),
        ("boulanger", "chez le"), ("mes parents", "chez"), ("Marie", "chez")]
PLACES = [("boulangerie", "à la"), ("marché", "au"), ("pharmacie", "à la"), ("hôpital", "à l'"), ("cinéma", "au"),
          ("gare", "à la"), ("université", "à l'"), ("musée", "au")]


def gen_preposition(rng):
    kind = rng.choice(["city", "fem", "masc", "plural", "chez", "place"])
    frame = rng.choice(["J'habite ______ {}.", "L'été prochain, je vais ______ {}.", "Elle travaille ______ {}."])
    if kind == "city":
        place, ans, lvl = rng.choice(CITIES), "à", "A1"
    elif kind == "fem":
        place, ans, lvl = rng.choice(FEM_COUNTRIES), "en", "A1"
    elif kind == "masc":
        place, ans, lvl = rng.choice(MASC_COUNTRIES), "au", "A1"
    elif kind == "plural":
        place, ans, lvl = rng.choice(PLURAL_COUNTRIES), "aux", "A2"
    elif kind == "chez":
        (place, ans), lvl = rng.choice(CHEZ), "A2"
        frame = rng.choice(["Cet après-midi, je vais ______ {}.", "Demain, je dois aller ______ {}."])
    else:
        (place, ans), lvl = rng.choice(PLACES), "A1"
        frame = rng.choice(["Je vais ______ {}.", "Ce matin, il est allé ______ {}."])
    return {"prompt": frame.format(place), "answers": [ans], "topic": "Prepositions (chez / à / en / au)", "level": lvl}


# ---------------------------------------------------------------------------
# Depuis vs pendant
# ---------------------------------------------------------------------------
DEPUIS = [("J'habite à Caen", ["deux ans", "trois mois", "six mois"], "I still live there"),
          ("J'apprends le français", ["un an", "deux ans", "huit mois"], "I'm still learning"),
          ("Elle travaille dans cette entreprise", ["cinq ans", "trois mois"], "she still works there"),
          ("Nous attendons le bus", ["dix minutes", "vingt minutes"], "we're still waiting"),
          ("Il est malade", ["trois jours", "une semaine"], "he's still sick"),
          ("Nous sommes en France", ["deux semaines", "un mois"], "we're still here"),
          ("Je connais Marie", ["dix ans", "longtemps"], "I still know her"),
          ("Il pleut", ["ce matin", "deux heures"], "it's still raining")]
PENDANT = [("J'ai habité à Lyon", ["deux ans", "six mois"], "it's finished"),
           ("Il a travaillé dans un café", ["trois ans", "un an"], "it's finished"),
           ("Nous avons attendu le bus", ["dix minutes", "vingt minutes"], "it's finished"),
           ("Elle a étudié l'anglais", ["quatre ans", "deux ans"], "it's finished"),
           ("J'ai été malade", ["trois jours", "une semaine"], "it's finished"),
           ("Nous avons voyagé en Italie", ["deux semaines", "un mois"], "it's finished"),
           ("Il a plu", ["toute la nuit", "deux heures"], "it's finished"),
           ("J'ai dormi", ["huit heures", "une heure"], "it's finished")]


def gen_depuis(rng):
    if rng.random() < 0.5:
        s, durs, hint = rng.choice(DEPUIS)
        ans = "depuis"
    else:
        s, durs, hint = rng.choice(PENDANT)
        ans = "pendant"
    return {"prompt": f"{s} ______ {rng.choice(durs)}.  ({hint})", "answers": [ans],
            "topic": "Depuis vs pendant", "level": "A2"}


# ---------------------------------------------------------------------------
# Comparatives
# ---------------------------------------------------------------------------
# subject, compared to, adjective, (more, less, as … as) in English
COMP_PAIRS = [
    ("Paul", "Marc", "grand", ("taller", "less tall", "as tall as")),
    ("Marie", "sa sœur", "sportive", ("sportier", "less sporty", "as sporty as")),
    ("Ce livre", "l'autre", "intéressant", ("more interesting", "less interesting", "as interesting as")),
    ("Cette robe", "la verte", "chère", ("more expensive", "less expensive", "as expensive as")),
    ("Le train", "le bus", "rapide", ("faster", "less fast", "as fast as")),
    ("Mon appartement", "le tien", "grand", ("bigger", "smaller / less big", "as big as")),
    ("Ma sœur", "mon frère", "patiente", ("more patient", "less patient", "as patient as")),
    ("Les pommes", "les fraises", "chères", ("more expensive", "cheaper / less expensive", "as expensive as")),
    ("Cet exercice", "le premier", "difficile", ("more difficult", "easier / less difficult", "as difficult as")),
    ("Caen", "Paris", "calme", ("calmer", "less calm", "as calm as")),
]
MEILLEUR = [("Ce gâteau", "meilleur", "le meilleur", "pâtisserie"), ("Cette pizza", "meilleure", "la meilleure", "pizzeria"),
            ("Ces croissants", "meilleurs", "les meilleurs", "boulangerie"),
            ("Ces tartes", "meilleures", "les meilleures", "pâtisserie")]


def gen_comparative(rng):
    r = rng.random()
    if r < 0.6:
        a, b, adj, en = rng.choice(COMP_PAIRS)
        word, cue = rng.choice(list(zip(("plus", "moins", "aussi"), en)))
        be = "sont" if a.startswith("Les ") else "est"
        return {"prompt": f"{a} {be} ______ {adj} que {b}.  ({cue})", "answers": [word],
                "topic": "Comparatives", "level": "A2"}
    noun, comp, sup, shop = rng.choice(MEILLEUR)
    be = "sont" if noun.startswith("Ces") else "est"
    if r < 0.8:
        return {"prompt": f"{noun} {be} ______ que les autres.  (better)", "answers": [comp],
                "topic": "Comparatives", "level": "B1"}
    return {"prompt": f"{noun} {be} ______ de la ville.  (the best)", "answers": [sup],
            "topic": "Comparatives", "level": "B1"}


# ---------------------------------------------------------------------------
# Static grammar items (things that don't generate well)
# ---------------------------------------------------------------------------
STATIC_GRAMMAR = [
    ("G46", "C'est la femme ______ habite à côté de chez moi.", ["qui"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G47", "C'est le film ______ j'ai vu hier.", ["que"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G48", "C'est la ville ______ je suis née.", ["où"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G62", "Le livre ______ je lis est très intéressant.", ["que"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G63", "Le restaurant ______ nous dînons ce soir est cher.", ["où"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G64", "J'ai un ami ______ parle japonais.", ["qui"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G65", "La robe ______ tu portes est très belle.", ["que"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G66", "Le jour ______ je suis arrivée en France, il pleuvait.", ["où"], "Relative pronouns (qui / que / où / dont)", "B1"),
    ("G67", "C'est un film ______ fait peur.", ["qui"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G68", "La personne ______ tu attends est en retard.", ["que"], "Relative pronouns (qui / que / où / dont)", "A2"),
    ("G45", "Si tu ______ (venir) samedi, on ira au cinéma.", ["viens"], "Si clauses", "B1"),
    ("G69", "S'il ______ (pleuvoir) demain, je resterai à la maison.", ["pleut"], "Si clauses", "B1"),
    ("G70", "Si nous ______ (avoir) plus d'argent, nous voyagerions.", ["avions"], "Si clauses", "B1"),
    ("G71", "Si tu ______ (être) libre ce soir, appelle-moi !", ["es"], "Si clauses", "B1"),
    ("G72", "Si j'______ (avoir) le temps, j'apprendrais l'italien.", ["avais"], "Si clauses", "B1"),
    ("G20", "Ce matin, je me ______ (se lever) à 7 heures.  (passé composé)", ["suis levé", "suis levée"],
     "Passé composé (être)", "A2"),
    ("G73", "Hier soir, elle s'______ (se coucher) tard.  (passé composé)", ["est couchée"], "Passé composé (être)", "A2"),
    ("G74", "Demain, je ______ (aller) partir tôt.  (futur proche)", ["vais"], "Futur proche", "A1"),
    ("G75", "Ce soir, nous ______ (aller) regarder un film.  (futur proche)", ["allons"], "Futur proche", "A1"),
]


def static_q(item, kind="G"):
    qid, prompt, answers, topic, level = item
    return {"id": qid, "prompt": prompt, "answers": list(answers), "topic": topic, "level": level, "kind": kind}


# ---------------------------------------------------------------------------
# Topic menu → generators (weight = how often in a mixed grammar quiz)
# ---------------------------------------------------------------------------
GRAMMAR_TOPICS = [
    ("Verb tenses (all tenses mixed)", lambda r: gen_verb(r), 30),
    ("COD / COI pronouns", gen_pronoun, 14),
    ("Adjective agreement", gen_adjective, 8),
    ("Plurals", gen_plural, 6),
    ("Articles, negation & quantity", gen_article, 12),
    ("Possessive pronouns", gen_possessive, 6),
    ("Prepositions (chez / à / en / au)", gen_preposition, 7),
    ("Depuis vs pendant", gen_depuis, 4),
    ("Comparatives", gen_comparative, 4),
    ("Relative pronouns, si clauses & more (fixed set)", None, 9),
]
TENSE_TOPICS = [
    ("Present tense", "present"), ("Passé composé", "passé composé"), ("Imparfait", "imparfait"),
    ("Futur simple", "futur simple"), ("Conditional", "conditional"),
]
# ===========================================================================
# B1 GRAMMAR GENERATORS
# ===========================================================================

IRREGULAR_PRESENT["devoir"] = ["dois", "dois", "doit", "devons", "devez", "doivent"]
IRREGULAR_PRESENT["savoir"] = ["sais", "sais", "sait", "savons", "savez", "savent"]
FUTURE_STEMS["devoir"] = "devr"
FUTURE_STEMS["savoir"] = "saur"
PARTICIPLES["devoir"] = "dû"
PARTICIPLES["savoir"] = "su"

SUBJ_IRREGULAR = {
    "être": ["sois", "sois", "soit", "soyons", "soyez", "soient"],
    "avoir": ["aie", "aies", "ait", "ayons", "ayez", "aient"],
    "aller": ["aille", "ailles", "aille", "allions", "alliez", "aillent"],
    "faire": ["fasse", "fasses", "fasse", "fassions", "fassiez", "fassent"],
    "pouvoir": ["puisse", "puisses", "puisse", "puissions", "puissiez", "puissent"],
    "vouloir": ["veuille", "veuilles", "veuille", "voulions", "vouliez", "veuillent"],
    "savoir": ["sache", "saches", "sache", "sachions", "sachiez", "sachent"],
}
SUBJ_ENDINGS = ["e", "es", "e", "", "", "ent"]


def subjunctive(verb, p):
    if verb in SUBJ_IRREGULAR:
        return SUBJ_IRREGULAR[verb][p]
    if p in (3, 4):
        return imparfait(verb, p)
    return present(verb, 5)[:-3] + SUBJ_ENDINGS[p]


def plus_que_parfait(verb, p, g="m", n="s"):
    if verb in ETRE_VERBS:
        return f"{imparfait('être', p)} {agree(participle(verb), g, n)}"
    return f"{imparfait('avoir', p)} {participle(verb)}"


# Subjects that can follow "que" / "si" (no je after "je veux que")
B1_SUBJECTS = [("tu", 1, "mf", "s"), ("il", 2, "m", "s"), ("elle", 2, "f", "s"), ("nous", 3, "mf", "p"),
               ("vous", 4, "mf", "sp"), ("ils", 5, "m", "p"), ("elles", 5, "f", "p")]


def que_subj(subj):
    return f"qu'{subj}" if starts_vowel(subj) else f"que {subj}"


def gap_after(subj, answer):
    """Subject + gap, eliding je → j' when the answer starts with a vowel."""
    if subj == "je" and starts_vowel(answer):
        return "j'______"
    return f"{subj} ______"


# ---------------------------------------------------------------------------
# Si clauses (type 1: si + present → futur; type 2: si + imparfait → conditional)
# ---------------------------------------------------------------------------
SI_CONDITIONS = [("avoir", "le temps"), ("être", "libre"), ("avoir", "assez d'argent"), ("être", "en forme")]
SI_WEATHER = [("faire", "beau", ["fait", "faisait"]), ("pleuvoir", "", ["pleut", "pleuvait"])]
SI_ACTIONS = [v for v in VERBS if "conditional" in VERBS[v][1] and "futur simple" in VERBS[v][1]
              and v not in ("être", "vouloir", "pouvoir")]
SI_MSG = {
    ("si", "futur simple"): "Never the future right after si. si + present → future.",
    ("si", "conditional"): "Never the conditional right after si. si + imparfait → conditional.",
    ("si", 1): "The other half is in the future, so this is si + present.",
    ("si", 2): "The other half is in the conditional, so this is si + imparfait.",
    ("main", 1): "si + present → the other half goes in the future (or a command).",
    ("main", 2): "si + imparfait → the other half goes in the conditional (-rais, -rait, -raient…).",
}


def _si_lead(subj, verb_form):
    """'Si tu as…', 'S'il a…', 'Si j'ai…'"""
    if subj in ("il", "ils"):
        return f"S'{subj} {verb_form}"
    if subj == "je" and starts_vowel(verb_form):
        return f"Si j'{verb_form}"
    return f"Si {subj} {verb_form}"


def _subj_verb(subj, verb_form):
    if subj == "je" and starts_vowel(verb_form):
        return f"j'{verb_form}"
    return f"{subj} {verb_form}"


def gen_si_clause(rng):
    kind = rng.choice([1, 2])
    subj, p, _, _ = rng.choice(B1_SUBJECTS + [("je", 0, "mf", "s")])
    act = rng.choice(SI_ACTIONS)
    comp = VERBS[act][0]
    main_tense = "futur simple" if kind == 1 else "conditional"
    main_form = form(act, main_tense, p)
    side = rng.choice(["si", "main"])
    when = " demain" if kind == 1 and rng.random() < 0.5 else ""

    if rng.random() < 0.25:                       # weather: S'il fait beau / S'il pleut
        si_verb, si_comp, forms_ = rng.choice(SI_WEATHER)
        si_form = forms_[0] if kind == 1 else forms_[1]
        si_subj = "il"
        wrong_si = {"faire": {"fut": "fera", "cond": "ferait", "pres": "fait", "imp": "faisait"},
                    "pleuvoir": {"fut": "pleuvra", "cond": "pleuvrait", "pres": "pleut", "imp": "pleuvait"}}[si_verb]
    else:
        si_verb, si_comp = rng.choice(SI_CONDITIONS)
        si_form = present(si_verb, p) if kind == 1 else imparfait(si_verb, p)
        si_subj = subj
        wrong_si = {"fut": futur(si_verb, p), "cond": conditional(si_verb, p),
                    "pres": present(si_verb, p), "imp": imparfait(si_verb, p)}
    si_tail = f" {si_comp}" if si_comp else ""

    alt = {}
    if side == "si":
        if si_subj in ("il", "ils"):
            first = f"S'{si_subj} ______ ({si_verb}){si_tail}{when}"
        elif si_subj == "je" and starts_vowel(si_form):
            first = f"Si j'______ ({si_verb}){si_tail}{when}"
        else:
            first = f"Si {si_subj} ______ ({si_verb}){si_tail}{when}"
        prompt = f"{first}, {_subj_verb(subj, main_form)} {comp}."
        answers = [si_form]
        alt[wrong_si["fut"]] = ["Wrong tense after si", SI_MSG[("si", "futur simple")]]
        alt[wrong_si["cond"]] = ["Wrong tense after si", SI_MSG[("si", "conditional")]]
        alt[wrong_si["imp" if kind == 1 else "pres"]] = ["Wrong si pattern", SI_MSG[("si", kind)]]
    else:
        first = _si_lead(si_subj, si_form) + si_tail + when
        prompt = f"{first}, {gap_after(subj, main_form)} ({act}) {comp}."
        answers = [main_form]
        other = "conditional" if kind == 1 else "futur simple"
        alt[form(act, other, p)] = ["Wrong si pattern", SI_MSG[("main", kind)]]
        alt[imparfait(act, p)] = ["Copied the imparfait" if kind == 2 else "Wrong si pattern", SI_MSG[("main", kind)]]
        alt[present(act, p)] = ["Wrong si pattern", SI_MSG[("main", kind)]]
    for a in answers:
        alt.pop(a, None)
    return {"prompt": prompt, "answers": answers, "topic": "Si clauses", "level": "B1", "alt": alt}


# ---------------------------------------------------------------------------
# Past participle agreement
# ---------------------------------------------------------------------------
AGREE_VERBS = [("perdre", "perdu"), ("trouver", "trouvé"), ("acheter", "acheté"), ("prendre", "pris"),
               ("mettre", "mis"), ("écrire", "écrit"), ("lire", "lu"), ("voir", "vu"), ("oublier", "oublié"),
               ("ouvrir", "ouvert"), ("faire", "fait")]
AGREE_OBJECTS = {
    "perdre": [("les clés", "f", "p"), ("la carte", "f", "s"), ("les billets", "m", "p")],
    "trouver": [("les clés", "f", "p"), ("la valise", "f", "s"), ("le stylo", "m", "s")],
    "acheter": [("la robe", "f", "s"), ("les chaussures", "f", "p"), ("les livres", "m", "p")],
    "prendre": [("les photos", "f", "p"), ("la voiture", "f", "s"), ("le bus", "m", "s")],
    "mettre": [("la veste", "f", "s"), ("les lunettes", "f", "p"), ("le manteau", "m", "s")],
    "écrire": [("la lettre", "f", "s"), ("les cartes postales", "f", "p"), ("les e-mails", "m", "p")],
    "lire": [("la lettre", "f", "s"), ("les instructions", "f", "p"), ("le journal", "m", "s")],
    "voir": [("les filles", "f", "p"), ("la voisine", "f", "s"), ("les enfants", "m", "p")],
    "oublier": [("la date", "f", "s"), ("les clés", "f", "p"), ("le parapluie", "m", "s")],
    "ouvrir": [("la fenêtre", "f", "s"), ("les portes", "f", "p")],
    "faire": [("la vaisselle", "f", "s"), ("les courses", "f", "p")],
}
ETRE_AGREE = [("partir", "parti", "hier"), ("arriver", "arrivé", "en retard"), ("venir", "venu", "à la fête"),
              ("sortir", "sorti", "samedi soir"), ("rentrer", "rentré", "tard"), ("tomber", "tombé", "dans la rue"),
              ("aller", "allé", "à Paris"), ("rester", "resté", "à la maison")]
ETRE_SUBJ = [("Ma sœur", "f", "s"), ("Mes parents", "m", "p"), ("Mes amies", "f", "p"), ("Mon frère", "m", "s"),
             ("Marie et Julie", "f", "p"), ("Paul et Marie", "m", "p"), ("Les filles", "f", "p")]
REFLEXIVE = [("se lever", "levé", "tôt"), ("se coucher", "couché", "tard"), ("se réveiller", "réveillé", "à 6 heures"),
             ("se promener", "promené", "dans le parc"), ("s'habiller", "habillé", "rapidement")]


def gen_agreement(rng):
    mode = rng.choice(["pronoun", "relative", "after", "etre", "reflexive"])
    no_agree = ["Agreement needed", ""]
    if mode in ("pronoun", "relative", "after"):
        inf, pp = rng.choice(AGREE_VERBS)
        obj, g, n = rng.choice(AGREE_OBJECTS[inf])
        agreed = agree(pp, g, n)
        if mode == "pronoun":
            pron = "les" if n == "p" else "l'"
            je_pron = "Je les ai" if n == "p" else "Je l'ai"
            prompt = f"{obj[0].upper() + obj[1:]} ? {je_pron} ______ ({inf}) hier."
            ans = agreed
            why = f"The COD ({pron} = {obj}) comes BEFORE avoir, so the participle agrees with it."
            alt = {pp: ["Participle agreement (avoir + COD before)", why]} if pp != agreed else {}
            level = "B1"
        elif mode == "relative":
            be = "sont" if n == "p" else "est"
            where = rng.choice(["sur la table", "dans mon sac", "ici"])
            prompt = f"{obj[0].upper() + obj[1:]} que j'ai ______ ({inf}) {be} {where}."
            ans = agreed
            why = f"que = {obj}, a COD placed BEFORE avoir, so the participle agrees with it."
            alt = {pp: ["Participle agreement (avoir + COD before)", why]} if pp != agreed else {}
            level = "B1"
        else:
            prompt = f"Hier, j'ai ______ ({inf}) {obj}."
            ans = pp
            why = "The COD comes AFTER the verb, so no agreement with avoir."
            alt = {agreed: ["Agreement not needed", why]} if pp != agreed else {}
            level = "A2"
        return {"prompt": prompt, "answers": [ans], "topic": "Past participle agreement", "level": level, "alt": alt}
    if mode == "etre":
        inf, pp, comp = rng.choice(ETRE_AGREE)
        subj, g, n = rng.choice(ETRE_SUBJ)
        be = "est" if n == "s" else "sont"
        ans = agree(pp, g, n)
        alt = {}
        for g2 in "mf":
            for n2 in "sp":
                f_ = agree(pp, g2, n2)
                if f_ != ans:
                    alt[f_] = ["Participle agreement (être)", f"With être, the participle agrees with the subject: {subj} → {ans}."]
        return {"prompt": f"{subj} {be} ______ ({inf}) {comp}.", "answers": [ans],
                "topic": "Past participle agreement", "level": "A2", "alt": alt}
    inf, pp, comp = rng.choice(REFLEXIVE)
    subj, g, n = rng.choice(ETRE_SUBJ)
    refl = "s'est" if n == "s" else "se sont"
    ans = agree(pp, g, n)
    alt = {}
    for g2 in "mf":
        for n2 in "sp":
            f_ = agree(pp, g2, n2)
            if f_ != ans:
                alt[f_] = ["Participle agreement (reflexive)", f"Reflexive verbs use être, so the participle agrees: {subj} → {ans}."]
    return {"prompt": f"{subj} {refl} ______ ({inf}) {comp}.", "answers": [ans],
            "topic": "Past participle agreement", "level": "B1", "alt": alt}


# ---------------------------------------------------------------------------
# Pronouns y and en
# ---------------------------------------------------------------------------
# tu verb, je verb (first word), rest after the verb in the answer, object, tail (affirmative only)
Y_ITEMS = [("vas", "vais", "", "à Paris demain", ""), ("vas", "vais", "", "au marché", ""),
           ("vas", "vais", "", "chez le médecin", ""), ("habites", "habite", "", "en France", " depuis un an"),
           ("restes", "reste", "", "à la maison ce soir", ""), ("penses", "pense", "", "à ton examen", " souvent"),
           ("réponds", "réponds", "", "à cette lettre", " demain"), ("travailles", "travaille", "", "dans ce bureau", ""),
           ("es allée", "suis allée", "", "à la plage hier", ""), ("joues", "joue", "", "au tennis", " le samedi")]
EN_ITEMS = [("veux", "veux", "", "du café", " bien"), ("manges", "mange", "", "de la viande", " souvent"),
            ("as", "ai", "", "des frères", " deux"), ("achètes", "achète", "", "des pommes", " un kilo"),
            ("parles", "parle", "", "de ton travail", " souvent"), ("reviens", "reviens", "", "de Lyon", " ce soir"),
            ("as", "ai", " besoin", "besoin de ton passeport", ""), ("bois", "bois", "", "de l'eau", " beaucoup"),
            ("fais", "fais", "", "du sport", " le week-end"), ("as", "ai", " peur", "peur des chiens", "")]
Y_WHY = "y replaces a place (à Paris, en France, chez…) or à + a thing (penser à, répondre à)."
EN_WHY = "en replaces de + a thing: du / de la / des, a quantity (deux, un kilo), or a verb with de (parler de, avoir besoin de)."


def gen_y_en(rng):
    if rng.random() < 0.2:
        return gen_pronoun(rng)
    is_y = rng.random() < 0.5
    tu, je, rest, obj, tail = rng.choice(Y_ITEMS if is_y else EN_ITEMS)
    ans = "y" if is_y else "en"
    q = f"Tu {tu} {obj} ?"
    if rng.random() < 0.65:
        prompt = f"{q} — Oui, j'______ {je}{rest}{tail}."
    else:
        if je.startswith("suis "):
            prompt = f"{q} — Non, je n'______ suis pas {je.split(' ', 1)[1]}."
        else:
            prompt = f"{q} — Non, je n'______ {je} pas{rest}."
    other = "en" if is_y else "y"
    alt = {other: ["y / en mix-up", Y_WHY if is_y else EN_WHY]}
    for w in ("le", "la", "les", "l'", "lui", "leur"):
        alt[w] = ["Wrong pronoun (y / en)", Y_WHY if is_y else EN_WHY]
    return {"prompt": prompt, "answers": [ans], "topic": "Pronouns y / en", "level": "B1", "alt": alt}


# ---------------------------------------------------------------------------
# Relative pronouns with dont
# ---------------------------------------------------------------------------
REL_ITEMS = [
    ("dont", "je t'ai parlé", ["le livre", "le film", "la personne", "le restaurant"]),
    ("dont", "j'ai besoin", ["le livre", "la clé", "le document", "l'information"]),
    ("dont", "je me souviens", ["la chanson", "le film", "le jour"]),
    ("dont", "tu rêves", ["la maison", "la voiture", "le voyage"]),
    ("dont", "on parle beaucoup", ["le film", "le livre", "le restaurant"]),
    ("dont", "je suis fière", ["le travail", "le projet"]),
    ("que", "je lis", ["le livre", "le journal"]),
    ("que", "tu portes", ["la robe", "le manteau", "la veste"]),
    ("que", "je cherche", ["le livre", "la clé", "le restaurant", "la rue"]),
    ("que", "nous préférons", ["le restaurant", "la chanson", "le film"]),
    ("qui", "habite à côté", ["la personne", "l'ami", "la femme"]),
    ("qui", "parle japonais", ["l'ami", "la femme", "l'étudiant"]),
    ("qui", "ferme à 19 heures", ["le magasin", "le restaurant", "la pharmacie"]),
    ("qui", "passe à la télé ce soir", ["le film", "l'émission"]),
    ("où", "j'habite", ["la ville", "la maison", "le quartier"]),
    ("où", "nous dînons ce soir", ["le restaurant"]),
    ("où", "je suis arrivée en France", ["le jour", "l'année"]),
]
REL_WHY = {
    "qui": "qui = the subject of the next verb (no other subject follows): la personne qui habite…",
    "que": "que = the object of the next verb (a subject follows: je, tu, nous…): le livre que je lis.",
    "où": "où = a place or a time: la ville où j'habite, le jour où…",
    "dont": "dont replaces de + noun, for verbs with de: parler de, avoir besoin de, se souvenir de, rêver de, être fier de.",
}


def gen_relative(rng):
    rel, clause, nouns = rng.choice(REL_ITEMS)
    noun = rng.choice(nouns)
    frame = rng.choice(["C'est {} ______ {}.", "Voici {} ______ {}."])
    prompt = frame.format(noun, clause)
    alt = {r: [f"Wrong relative pronoun ({r} instead of {rel})", REL_WHY[rel]] for r in REL_WHY if r != rel}
    return {"prompt": prompt, "answers": [rel], "topic": "Relative pronouns (qui / que / où / dont)",
            "level": "B1" if rel == "dont" else "A2", "alt": alt}


# ---------------------------------------------------------------------------
# Plus-que-parfait
# ---------------------------------------------------------------------------
PQP_CUES = ["Quand je suis rentrée hier soir, ", "Quand nous sommes arrivés, ", "Ce matin-là, avant mon réveil, ",
            "Quand je l'ai appelé, "]
PQP_VERBS = [v for v in VERBS if "passé composé" in VERBS[v][1] and v not in ("avoir",)]


def gen_pqp(rng):
    verb = rng.choice(PQP_VERBS)
    comp = VERBS[verb][0]
    subj, p, genders, numbers = rng.choice(SUBJECTS)
    if subj == "je":
        subj, p, genders, numbers = ("elle", 2, "f", "s")
    answers = []
    for g in genders:
        for n in numbers:
            f_ = plus_que_parfait(verb, p, g, n)
            if f_ not in answers:
                answers.append(f_)
    cue = rng.choice(PQP_CUES)
    prompt = f"{cue}{subj} ______ ({verb}) {comp}.  (action before the other one)"
    why = "An action that happened BEFORE another past action → plus-que-parfait: avait / était + participle."
    alt = {}
    for g in genders:
        for n in numbers:
            alt[passe_compose(verb, p, g, n)] = ["Wrong tense (passé composé instead of plus-que-parfait)", why]
    alt[imparfait(verb, p)] = ["Wrong tense (imparfait instead of plus-que-parfait)", why]
    alt[present(verb, p)] = ["Wrong tense (present instead of plus-que-parfait)", why]
    for a in answers:
        alt.pop(a, None)
    return {"prompt": prompt, "answers": answers, "topic": "Plus-que-parfait", "level": "B1", "alt": alt}


# ---------------------------------------------------------------------------
# Subjunctive (basic triggers) vs indicative
# ---------------------------------------------------------------------------
SUBJ_TRIGGERS = ["Il faut", "Je veux", "Il est important", "Je voudrais", "Ma mère veut", "Je ne pense pas"]
INDIC_TRIGGERS = ["Je pense", "Je sais", "Je suis sûre", "Il est certain"]
SUBJ_VERBS = {
    "être": "à l'heure", "avoir": "de la patience", "aller": "chez le médecin", "faire": "les courses",
    "venir": "à la fête", "prendre": "le bus", "pouvoir": "venir ce soir", "savoir": "la réponse",
    "finir": "le travail avant 18 heures", "partir": "tôt", "dire": "la vérité", "écrire": "à ta grand-mère",
    "lire": "ce livre", "mettre": "un manteau", "boire": "de l'eau", "parler": "au professeur",
    "préparer": "le dîner", "choisir": "un dessert", "voir": "le médecin", "attendre": "le bus",
}
IRREGULAR_PRESENT.setdefault("attendre", ["attends", "attends", "attend", "attendons", "attendez", "attendent"])


def gen_subjunctive(rng):
    verb = rng.choice(list(SUBJ_VERBS))
    comp = SUBJ_VERBS[verb]
    subj, p, _, _ = rng.choice(B1_SUBJECTS)
    if rng.random() < 0.75:
        trig = rng.choice(SUBJ_TRIGGERS)
        ans = subjunctive(verb, p)
        why = f"“{trig} que” is a subjunctive trigger (necessity, wish, importance, doubt)."
        alt = {present(verb, p): ["Indicative instead of subjunctive", why],
               futur(verb, p): ["Future instead of subjunctive", why]}
        level = "B1"
        topic = "Subjunctive"
    else:
        trig = rng.choice(INDIC_TRIGGERS)
        ans = present(verb, p)
        why = f"“{trig} que” expresses certainty or opinion → normal indicative, not the subjunctive."
        alt = {subjunctive(verb, p): ["Subjunctive not needed", why]}
        level = "B1"
        topic = "Subjunctive"
    alt.setdefault(verb, ["Not conjugated", "Conjugate the verb for the subject."])
    alt.pop(ans, None)
    prompt = f"{trig} {que_subj(subj)} ______ ({verb}) {comp}."
    return {"prompt": prompt, "answers": [ans], "topic": topic, "level": level, "alt": alt}


# ---------------------------------------------------------------------------
# Venir de + infinitive / il y a / depuis / pendant
# ---------------------------------------------------------------------------
JUST_DONE = ["arriver", "partir", "manger", "rentrer", "terminer le travail", "acheter une voiture",
             "appeler le médecin", "finir le cours", "recevoir une bonne nouvelle", "trouver un appartement"]
ILYA = [("Je suis arrivée en France", ["deux semaines", "un mois"]), ("J'ai commencé le français", ["un an", "huit mois"]),
        ("Il a téléphoné", ["dix minutes", "une heure"]), ("Nous avons déménagé", ["trois ans", "six mois"]),
        ("Elle est partie", ["cinq minutes", "une heure"])]


def gen_time_expr(rng):
    r = rng.random()
    if r < 0.4:
        action = rng.choice(JUST_DONE)
        subj, p, _, _ = rng.choice(SUBJECTS[:8])
        ven = present("venir", p)
        de = "d'" if starts_vowel(action) else "de"
        ans = f"{ven} {de}"
        prompt = f"{gap_after(subj, ven)} {action}.  (has just done it: passé récent)"
        prompt = prompt[0].upper() + prompt[1:]
        alt = {f"{present('venir', q_)} {d_}": ["Wrong person (venir)", f"The subject is “{subj}”: {ans}…"]
               for q_ in range(6) for d_ in ("de", "d'") if present("venir", q_) != ven}
        alt.update({ven: ["Missing word", f"venir de + infinitive: {ven} {de}…"],
               f"{ven} {'de' if de == chr(100) + chr(39) else chr(100) + chr(39)}": ["Elision (de / d')", "Before a vowel, de becomes d'."],
               f"{present('aller', p)}": ["Futur proche instead of passé récent",
                                          "aller + infinitive = going to do; venir de + infinitive = has just done."]})
        return {"prompt": prompt, "answers": [ans], "topic": "Venir de / il y a / depuis", "level": "A2", "alt": alt}
    if r < 0.65:
        s, durs = rng.choice(ILYA)
        why = "il y a + time = ago (with a finished action in the passé composé)."
        return {"prompt": f"{s} ______ {rng.choice(durs)}.  (… ago)", "answers": ["il y a"],
                "topic": "Venir de / il y a / depuis", "level": "A2",
                "alt": {"depuis": ["depuis instead of il y a", why], "pendant": ["pendant instead of il y a", why]}}
    q = gen_depuis(rng)
    q["topic"] = "Venir de / il y a / depuis"
    return q


# ---------------------------------------------------------------------------
# Superlatives and B1 possessives
# ---------------------------------------------------------------------------
SUPERL = [("C'est la ville", "belle", "de France", "f", "s"), ("C'est le restaurant", "cher", "du quartier", "m", "s"),
          ("Ce sont les étudiants", "sérieux", "de la classe", "m", "p"),
          ("C'est la personne", "gentille", "que je connais", "f", "s"),
          ("Ce sont les rues", "calmes", "de la ville", "f", "p"), ("C'est le musée", "intéressant", "de Paris", "m", "s")]


def gen_superlative(rng):
    if rng.random() < 0.4:
        return gen_comparative(rng)
    start, adj, end, g, n = rng.choice(SUPERL)
    art = "les" if n == "p" else ("la" if g == "f" else "le")
    word, en = rng.choice([("plus", "the most"), ("moins", "the least")])
    ans = f"{art} {word}"
    alt = {word: ["Missing article", f"The superlative needs le / la / les: {ans}."]}
    for a in ("le", "la", "les"):
        if a != art:
            alt[f"{a} {word}"] = ["Superlative agreement", f"le / la / les agrees with the noun: {ans}."]
    return {"prompt": f"{start} ______ {adj} {end}.  ({en})", "answers": [ans], "topic": "Comparatives", "level": "B1",
            "alt": alt}


def gen_possessive_b1(rng):
    for _ in range(50):
        q = gen_possessive(rng)
        if q["level"] == "B1":
            return q
    return q


def gen_conditional(rng):
    return gen_verb(rng, "conditional")


B1_TOPICS = [
    ("Si clauses (si + present / si + imparfait)", gen_si_clause, 16),
    ("Past participle agreement", gen_agreement, 14),
    ("Pronouns y / en", gen_y_en, 13),
    ("Relative pronouns (qui / que / où / dont)", gen_relative, 10),
    ("Plus-que-parfait", gen_pqp, 9),
    ("Subjunctive (basic triggers)", gen_subjunctive, 13),
    ("Venir de / il y a / depuis / pendant", gen_time_expr, 8),
    ("Possessive pronouns (all owners)", gen_possessive_b1, 6),
    ("Comparatives & superlatives", gen_superlative, 5),
    ("Conditional", gen_conditional, 6),
]
# ===========================================================================
# ACTIVE VOCABULARY
# (id, sentence with gap, [accepted answers], English for "In French" questions or None, topic, level)
# ===========================================================================

VOCAB = [
    ("V01", "Il n'entend rien : il est ______ .", ["sourd"], "deaf (masc.)", "Health & body", "A2"),
    ("V02", "Il fait sombre. Tu peux ______ la lumière ?", ["allumer"], "to turn on (a light)", "Home & daily life", "A2"),
    ("V03", "Ma voiture est ______ : je dois la laver.", ["sale"], "dirty", "Describing things", "A2"),
    ("V04", "Pardon, pouvez-vous m'______ le chemin de la gare ?", ["indiquer", "montrer"], "to show (the way)", "Directions & travel", "A2"),
    ("V05", "Le 1er mai, on ne travaille pas : c'est un jour ______ .", ["férié"], None, "Time & calendar", "A2"),
    ("V06", "Je ne suis pas d'______ avec toi.", ["accord"], None, "Opinions", "A2"),
    ("V07", "Il n'y a pas de soleil, le ciel est ______ .", ["nuageux", "gris", "couvert"], "cloudy", "Weather", "A2"),
    ("V08", "J'ai mal à la ______ : j'ai du mal à avaler.", ["gorge"], "throat", "Health & body", "A2"),
    ("V09", "Tout le monde est parti. Il est resté tout ______ .", ["seul"], "alone (masc.)", "Describing things", "A2"),
    ("V10", "Il est ______ (13) heures.", ["treize"], "thirteen", "Numbers", "A1"),
    ("V11", "L'avion va ______ à 18 heures.  (opposite of décoller)", ["atterrir"], "to land (a plane)", "Directions & travel", "B1"),
    ("V12", "Jean va s'______ de l'organisation de la fête.  (= se charger de)", ["occuper"], None, "Everyday verbs", "B1"),
    ("V13", "Il a tout mangé, il n'a pas laissé une seule ______ de pain.", ["miette"], "a crumb", "Food & shopping", "B1"),
    ("V14", "Il est très content : il a ______ son but.  (= reached)", ["atteint"], None, "Everyday verbs", "B1"),
    ("V15", "Il fait trop chaud au soleil, je vais m'asseoir à l'______ .", ["ombre"], "shade", "Weather", "A2"),
    ("V16", "Quand il fait froid, je porte des ______ sur les mains.", ["gants"], "gloves", "Clothes", "A2"),
    ("V17", "Dépêche-toi, sinon nous allons ______ le train !", ["rater", "manquer"], "to miss (a train)", "Directions & travel", "B1"),
    ("V18", "Je pense que ce qu'elle dit est vrai : elle a ______ .", ["raison"], None, "Opinions", "A2"),
    ("V19", "Je bois mon café ______ sucre.", ["sans"], "without", "Small words", "A1"),
    ("V20", "Le magasin est ______ le dimanche.", ["fermé"], "closed (masc.)", "Describing things", "A1"),
    ("V21", "Je vais me coucher, je suis très ______ .", ["fatigué", "fatiguée"], "tired", "Feelings & states", "A1"),
    ("V22", "Le 13 septembre, c'est mon ______ : j'aurai 30 ans.", ["anniversaire"], "birthday", "Time & calendar", "A1"),
    ("V23", "Il ne m'a pas dit la vérité : il m'a ______ .", ["menti"], None, "Everyday verbs", "A2"),
    ("V24", "Le petit déjeuner est le premier ______ de la journée.", ["repas"], "a meal", "Food & shopping", "A1"),
    ("V25", "Paul n'aime pas la ville, il habite à la ______ .", ["campagne"], "the countryside", "Places", "A1"),
    ("V26", "Pour le dîner, je vais acheter une ______ de vin.", ["bouteille"], "a bottle", "Food & shopping", "A1"),
    ("V27", "Regarde ______ toi !  (opposite of derrière)", ["devant"], "in front of", "Small words", "A1"),
    ("V28", "Selon la météo, le ______ sera beau demain.", ["temps"], "the weather", "Weather", "A2"),
    ("V29", "Vous payez par carte ou en ______ ?", ["espèces", "liquide"], "cash (to pay in ___)", "Food & shopping", "A2"),
    ("V30", "J'ai perdu mes ______ : je ne peux pas ouvrir la porte.", ["clés", "clefs"], "keys", "Home & daily life", "A1"),
    ("V31", "Le médecin m'a donné une ______ pour acheter des médicaments.", ["ordonnance"], "a prescription", "Health & body", "A2"),
    ("V32", "Je vais à la ______ pour acheter une baguette.", ["boulangerie"], "the bakery", "Places", "A1"),
    ("V33", "Pour envoyer une lettre, il faut mettre un ______ sur l'enveloppe.", ["timbre"], "a stamp", "Everyday objects", "A2"),
    ("V34", "Le train pour Caen part du ______ numéro 3.", ["quai", "voie"], "a (train) platform", "Directions & travel", "A2"),
    ("V35", "À l'hôtel, je voudrais réserver une ______ pour deux personnes.", ["chambre"], "a (hotel) room", "Directions & travel", "A1"),
    ("V36", "Il pleut ! N'oublie pas ton ______ .", ["parapluie"], "an umbrella", "Everyday objects", "A1"),
    ("V37", "Ce sac n'est pas lourd, il est très ______ .", ["léger"], "light (not heavy, masc.)", "Describing things", "A2"),
    ("V38", "Le film commence à 20 heures et va ______ à 22 heures.", ["finir", "terminer", "se terminer"], "to finish / to end", "Everyday verbs", "A2"),
    ("V39", "J'ai fini mes études, maintenant je cherche un ______ .", ["emploi", "travail", "poste", "job", "boulot"], "a job", "Work & study", "A2"),
    ("V40", "Elle est malade : elle a de la ______ , 39 degrés.", ["fièvre"], "a fever", "Health & body", "A2"),
    ("V41", "Avant le dîner, il faut ______ la table.  (put the plates and glasses on it)", ["mettre"], None, "Home & daily life", "A2"),
    ("V42", "Après le repas, je ______ la vaisselle.", ["fais", "lave"], None, "Home & daily life", "A2"),
    ("V43", "Le fils de mon frère, c'est mon ______ .", ["neveu"], "nephew", "Family", "A2"),
    ("V44", "La mère de ma mère, c'est ma ______ .", ["grand-mère"], "grandmother", "Family", "A1"),
    ("V45", "En hiver, il y a souvent de la ______ dans les Alpes.", ["neige"], "snow", "Weather", "A1"),
    ("V46", "J'habite au 6e étage, alors je prends l'______ .", ["ascenseur"], "the lift / elevator", "Home & daily life", "A2"),
    ("V47", "J'ai mal aux dents, je vais chez le ______ .", ["dentiste"], "the dentist", "Health & body", "A1"),
    ("V48", "Je n'ai pas compris. Pouvez-vous ______, s'il vous plaît ?", ["répéter"], "to repeat", "Everyday verbs", "A1"),
    ("V49", "Je ne peux pas te parler maintenant, je suis très ______ .", ["occupé", "occupée"], "busy", "Feelings & states", "A2"),
    ("V50", "Pour entrer à l'université, je dois m'______ avant le 1er septembre.", ["inscrire"], "to register / to enrol (s'___)", "Work & study", "A2"),
    ("V51", "Je prépare le dîner dans la ______ .", ["cuisine"], "the kitchen", "Home & daily life", "A1"),
    ("V52", "Après le dîner, on regarde la télé dans le ______ .", ["salon", "séjour"], "the living room", "Home & daily life", "A1"),
    ("V53", "Le lait est dans le ______ .", ["frigo", "réfrigérateur", "frigidaire"], "the fridge", "Home & daily life", "A1"),
    ("V54", "Ne jette pas tes papiers par terre, mets-les à la ______ .", ["poubelle"], "the bin / trash can", "Home & daily life", "A2"),
    ("V55", "Chaque mois, je paie le ______ de mon appartement.", ["loyer"], "the rent", "Home & daily life", "A2"),
    ("V56", "La personne qui habite à côté de chez moi, c'est mon ______ .", ["voisin", "voisine"], "neighbour", "People", "A1"),
    ("V57", "J'achète des médicaments à la ______ .", ["pharmacie"], "the pharmacy / chemist's", "Places", "A1"),
    ("V58", "Le samedi, j'achète des légumes frais au ______ .", ["marché"], "the market", "Places", "A1"),
    ("V59", "Au restaurant, à la fin du repas, je demande l'______ .", ["addition"], "the bill / check (restaurant)", "Food & shopping", "A2"),
    ("V60", "Le service était excellent, alors j'ai laissé un ______ .", ["pourboire"], "a tip (for a waiter)", "Food & shopping", "B1"),
    ("V61", "Je n'ai pas de ______ : j'ai seulement un billet de 50 euros.", ["monnaie"], "change (coins)", "Food & shopping", "A2"),
    ("V62", "Ce manteau coûte 500 euros, il est très ______ .", ["cher"], "expensive (masc.)", "Food & shopping", "A1"),
    ("V63", "L'entrée du musée est ______ : on ne paie pas.", ["gratuite"], None, "Food & shopping", "A2"),
    ("V64", "Pour prendre le train, il faut acheter un ______ .", ["billet", "ticket"], "a ticket", "Directions & travel", "A1"),
    ("V65", "Le train part de la ______ à 10 heures.", ["gare"], "the train station", "Directions & travel", "A1"),
    ("V66", "Le bus n'est pas à l'heure, il est en ______ .", ["retard"], "late (to be ___)", "Time & calendar", "A2"),
    ("V67", "Je me lève à 5 heures : c'est très ______ .  (opposite of tard)", ["tôt"], "early", "Time & calendar", "A2"),
    ("V68", "Avant le voyage, je fais ma ______ .", ["valise"], "a suitcase", "Directions & travel", "A2"),
    ("V69", "Pour voyager à l'étranger, il faut un ______ .", ["passeport"], "a passport", "Directions & travel", "A1"),
    ("V70", "Au feu rouge, il faut ______ à gauche.", ["tourner"], "to turn", "Directions & travel", "A2"),
    ("V71", "Pour aller à la gare, continuez tout ______ .", ["droit"], "straight ahead (tout ___)", "Directions & travel", "A2"),
    ("V72", "Pour traverser la rivière, on passe sur le ______ .", ["pont"], "a bridge", "Places", "A2"),
    ("V73", "J'ai porté une valise très lourde, maintenant j'ai mal au ______ .", ["dos"], "the back (body)", "Health & body", "A2"),
    ("V74", "J'ai mal à la ______ , je prends une aspirine.", ["tête"], "the head", "Health & body", "A1"),
    ("V75", "J'ai trop mangé, j'ai mal au ______ .", ["ventre"], "the stomach / belly", "Health & body", "A2"),
    ("V76", "Il est enrhumé : il ______ beaucoup.  (coughs)", ["tousse"], None, "Health & body", "A2"),
    ("V77", "Je ne vois pas bien sans mes ______ .", ["lunettes"], "glasses (to see)", "Everyday objects", "A2"),
    ("V78", "Pour le travail, il porte une ______ blanche et une cravate.", ["chemise"], "a shirt", "Clothes", "A2"),
    ("V79", "Il fait froid, mets ton ______ !", ["manteau"], "a coat", "Clothes", "A1"),
    ("V80", "J'ai froid au cou, je mets une ______ .", ["écharpe"], "a scarf", "Clothes", "A2"),
    ("V81", "Je mets mes ______ avant de sortir.  (on my feet)", ["chaussures"], "shoes", "Clothes", "A1"),
    ("V82", "La sœur de mon père, c'est ma ______ .", ["tante"], "aunt", "Family", "A1"),
    ("V83", "Le fils de mon oncle, c'est mon ______ .", ["cousin"], "cousin (masc.)", "Family", "A1"),
    ("V84", "La fille de ma sœur, c'est ma ______ .", ["nièce"], "niece", "Family", "A2"),
    ("V85", "L'homme marié avec ma sœur, c'est son ______ .", ["mari"], "husband", "Family", "A1"),
    ("V86", "Il n'est pas marié : il est ______ .", ["célibataire"], "single (not married)", "People", "A2"),
    ("V87", "Prends ton parapluie, il ______ !", ["pleut"], None, "Weather", "A1"),
    ("V88", "Les arbres bougent beaucoup, il y a du ______ .", ["vent"], "the wind", "Weather", "A2"),
    ("V89", "Les quatre saisons : l'hiver, le ______ , l'été et l'automne.", ["printemps"], "spring (season)", "Time & calendar", "A1"),
    ("V90", "Aujourd'hui, c'est jeudi. ______ , c'était mercredi.", ["hier"], "yesterday", "Time & calendar", "A1"),
    ("V91", "Il y a sept jours dans une ______ .", ["semaine"], "a week", "Time & calendar", "A1"),
    ("V92", "Janvier est le premier ______ de l'année.", ["mois"], "a month", "Time & calendar", "A1"),
    ("V93", "À la fin du mois, je reçois mon ______ .", ["salaire"], "a salary", "Work & study", "A2"),
    ("V94", "En août, je ne travaille pas : je suis en ______ .", ["vacances", "congé"], "on holiday (en ___)", "Work & study", "A1"),
    ("V95", "J'ai beaucoup étudié pour ______ mon examen.", ["réussir"], "to pass (an exam)", "Work & study", "A2"),
    ("V96", "Le ______ de français commence à 9 heures.", ["cours"], "a class / lesson", "Work & study", "A1"),
    ("V97", "Le professeur nous donne des ______ à faire à la maison.", ["devoirs", "exercices"], "homework", "Work & study", "A1"),
    ("V98", "Je vais ______ un livre à la bibliothèque.", ["emprunter"], "to borrow", "Work & study", "A2"),
    ("V99", "Elle est infirmière : c'est un ______ difficile.", ["métier", "travail"], "a profession / trade", "Work & study", "A2"),
    ("V100", "Je ne trouve plus mes clés : je les ai ______ !", ["perdues"], None, "Everyday verbs", "A2"),
    ("V101", "Ce n'est pas loin, on peut y aller à ______ .", ["pied"], "on foot (à ___)", "Directions & travel", "A2"),
    ("V102", "Pour payer, vous pouvez utiliser votre ______ bancaire.", ["carte"], "a card (bank ___)", "Food & shopping", "A1"),
    ("V103", "Je voudrais ______ une table pour quatre personnes ce soir.", ["réserver"], "to book / reserve", "Food & shopping", "A2"),
    ("V104", "Le magasin ______ à 9 heures et ferme à 19 heures.", ["ouvre"], None, "Everyday verbs", "A1"),
]

ARTICLES = ("le ", "la ", "les ", "l'", "un ", "une ", "des ", "du ", "de la ", "s'", "se ")


def strip_article(s):
    for a in ARTICLES:
        if s.startswith(a):
            return s[len(a):]
    return s


def vocab_q(item, rng):
    vid, sentence, answers, english, topic, level = item
    if english and rng.random() < 0.4:
        m = re.search(r"\(([^()]*?)\s*___\)", english)
        return {"id": vid, "prompt": f"In French: {english}", "answers": list(answers), "topic": topic,
                "level": level, "kind": "V", "translate": True, "prefix": m.group(1).strip() if m else ""}
    return {"id": vid, "prompt": sentence, "answers": list(answers), "topic": topic, "level": level, "kind": "V"}
# ===========================================================================
# CHECKING, DIAGNOSIS, REPORT
# ===========================================================================

SLOW_SECONDS = 40
FROZEN = getattr(sys, "frozen", False)          # True when run as a double-click app
HERE = os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__))
HISTORY_FILE = os.path.join(HERE, "quiz_history.json")
REPORT_DIR = os.path.join(HERE, "reports")
LEVEL_ORDER = ["A1", "A2", "B1"]

TIPS = {
    "Present tense (-er verbs)": "Ending follows the subject, never gender: je/il -e, tu -es, nous -ons, vous -ez, ils -ent.",
    "Present tense (irregular)": "Drill the key irregulars: être, avoir, aller, faire, venir, prendre, pouvoir, vouloir, dire, voir, boire.",
    "Passé composé (avoir)": "avoir + past participle. Irregular participles: pris, vu, fait, eu, été, mis, dit, lu, bu, écrit.",
    "Passé composé (être)": "Movement verbs (DR MRS VANDERTRAMP) and reflexives use être, and the participle agrees: elle est partie.",
    "Imparfait": "Stem = nous form minus -ons (prenons → pren-), + -ais, -ais, -ait, -ions, -iez, -aient. Only être is irregular (ét-).",
    "Futur simple": "Infinitive + -ai, -as, -a, -ons, -ez, -ont. Irregular stems: ser-, aur-, ir-, fer-, viendr-, pourr-, voudr-, verr-.",
    "Conditional": "Future stem + imparfait endings: -ais, -ais, -ait, -ions, -iez, -aient. si + imparfait → conditional.",
    "COD / COI pronouns": "Does the verb take à before the person? No → le/la/l'/les. Yes → lui/leur. Pronoun goes before the verb (or before avoir).",
    "Adjective agreement": "Find the noun first, then add -e (feminine) and -s (plural). Irregulars: vieille, belle, nouvelle, gentille, heureuse, blanche, chère.",
    "Plurals": "Most nouns add -s. Ending in -s/-x/-z: no change (prix). -eau/-eu → -x, -al → -aux, œil → yeux.",
    "Articles (du / de la / des)": "Some of something: du (masc.), de la (fem.), de l' (vowel), des (plural).",
    "Negation + de": "After a negative, du/de la/des/un/une all become de (d').",
    "Quantity + de": "After a quantity (un kilo, une bouteille, beaucoup, un peu), use de alone.",
    "Articles with likes (le / la / les)": "With aimer, adorer, préférer, détester → le/la/l'/les.",
    "Possessive pronouns": "The owner picks the word (mien, tien, sien, nôtre, vôtre, leur); the THING owned picks le/la/les. Watch who is speaking.",
    "Prepositions (chez / à / en / au)": "chez + person, à + city, en + feminine country, au + masculine country, aux + plural country; "
                                         "a place: au marché (à + le), à la gare, à l'hôpital.",
    "Depuis vs pendant": "depuis = started in the past and still true (+ present); pendant = a finished period (+ passé composé).",
    "Comparatives": "plus / moins / aussi … que. bon → meilleur(e)(s); the best → le/la/les meilleur(e)(s).",
    "Relative pronouns (qui / que / où)": "qui = subject (followed by a verb), que = object (followed by a subject), où = place or time.",
    "Si clauses": "si + present → future; si + imparfait → conditional. Never the future or conditional right after si.",
    "Futur proche": "aller (present) + infinitive: je vais partir, nous allons manger.",
    "Past participle agreement": "être → agrees with the subject. avoir → agrees only with a COD placed BEFORE "
                                 "(je les ai vues, la robe que j'ai achetée); never with a COD after.",
    "Pronouns y / en": "y = a place or à + thing (j'y vais, j'y pense). en = de + thing, du/de la/des, or a quantity "
                       "(j'en veux, j'en ai deux).",
    "Relative pronouns (qui / que / où / dont)": "qui = subject, que = object, où = place/time, dont = de + noun "
                                                 "(parler de, avoir besoin de, se souvenir de).",
    "Plus-que-parfait": "avait / était (imparfait of the auxiliary) + participle, for an action BEFORE another past action.",
    "Subjunctive": "il faut que, je veux que, il est important que, je ne pense pas que → subjunctive. "
                   "je pense que, je sais que → indicative. Stem = ils form minus -ent (ils prennent → prenne).",
    "Venir de / il y a / depuis": "venir de + infinitive = has just done; il y a = ago; depuis = since/for (still true); "
                                  "pendant = for (finished).",
}
VOCAB_TIP = "Make flashcards English → French and say each word in a sentence out loud."
TENSE_HINTS = {
    "present": "Habits and facts now (d'habitude, tous les jours, le samedi) → present.",
    "passé composé": "A finished action (hier, la semaine dernière, samedi dernier) → passé composé.",
    "imparfait": "Past habits and background (autrefois, quand j'étais enfant, à cette époque-là) → imparfait.",
    "futur simple": "Demain, l'année prochaine → futur simple (one word: je serai, j'irai).",
    "conditional": "si + imparfait → conditional (j'irais, nous ferions).",
}
VERB_TOPICS = {
    "Present tense (-er verbs)", "Present tense (irregular)", "Passé composé (avoir)", "Passé composé (être)",
    "Imparfait", "Futur simple", "Conditional", "Si clauses", "Futur proche", "Plus-que-parfait", "Subjunctive",
}
COD = {"le", "la", "l'", "les"}
COI = {"lui", "leur"}
PARTITIVES = {"du", "de la", "de l'", "des", "un", "une"}
AVOIR_SET = {"ai", "as", "a", "avons", "avez", "ont", "avais", "avait", "avions", "aviez", "avaient"}
ETRE_SET = {"suis", "es", "est", "sommes", "etes", "êtes", "sont", "étais", "était", "étions", "étiez", "étaient",
            "etais", "etait", "etions", "etiez", "etaient"}
POSS_ROOTS = ["mien", "tien", "sien", "notr", "votr", "leur"]


def normalize(s):
    s = s.strip().lower().replace("’", "'").replace("`", "'")
    s = " ".join(s.split())
    s = s.replace("' ", "'")
    return s.strip(" .!?;:,")


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def prepared(q, answer):
    a = normalize(answer)
    norm = [normalize(x) for x in q["answers"]]
    if q.get("translate"):
        pre = normalize(q.get("prefix") or "")
        if pre and a.startswith(pre) and a != pre:
            a = a[len(pre):].strip()
        a = strip_article(a)
        norm = [strip_article(x) for x in norm]
    return a, norm


def check(q, answer):
    a, norm = prepared(q, answer)
    if a in norm:
        return "right"
    if strip_accents(a) in [strip_accents(x) for x in norm]:
        return "accent"
    return "wrong"


def stem(s):
    s = strip_accents(s)
    for end in ("es", "s", "e", "x"):
        if s.endswith(end) and len(s) > len(end) + 1:
            return s[: -len(end)]
    return s


def poss_root(s):
    s = strip_accents(s)
    for r in POSS_ROOTS:
        if r in s:
            return r
    return None


def diagnose(q, answer):
    """Best guess at WHY an answer is wrong: (mistake type, explanation)."""
    topic = q["topic"]
    a, norm = prepared(q, answer)
    if not a:
        return "Blank", "No answer given."

    alt = q.get("alt") or {}
    hit = alt.get(a) or {strip_accents(k): v for k, v in alt.items()}.get(strip_accents(a))
    if hit:
        kind, why = hit
        if why.startswith("__HINT__"):
            why = TENSE_HINTS.get(why[8:], "")
        return kind, why

    c = min(norm, key=lambda x: lev(strip_accents(a), strip_accents(x)))
    sa, sc = strip_accents(a), strip_accents(c)
    dist = lev(sa, sc)
    aw, cw = a.split(), c.split()

    if topic == "COD / COI pronouns":
        if a in COD and c in COI:
            return "COD/COI mix-up", "You used a COD pronoun, but this verb takes à + person → lui / leur."
        if a in COI and c in COD:
            return "COD/COI mix-up", "You used a COI pronoun, but this verb takes a direct object → le / la / l' / les."
        if (a in COD and c in COD) or (a in COI and c in COI):
            if {a, c} <= {"le", "la", "l'"}:
                return "Elision (l')", "Before a vowel, le / la become l'. Look at the first letter of the verb after the gap."
            return "Pronoun gender/number", "Right type of pronoun, but check singular/plural and masculine/feminine."

    if topic in ("Negation + de", "Quantity + de") and a in PARTITIVES:
        return "Article after negative/quantity", "After a negative or a quantity, use de / d' alone."
    if topic in ("Negation + de", "Quantity + de") and {a, c} == {"de", "d'"}:
        return "Elision (d')", "Before a vowel, de becomes d'."
    if topic == "Articles with likes (le / la / les)" and (a in PARTITIVES or a == "de"):
        return "Article after aimer", "With aimer / adorer / préférer / détester, use le / la / l' / les."
    if topic == "Articles (du / de la / des)":
        return "Wrong article", "du = masculine, de la = feminine, de l' = before a vowel, des = plural."

    if topic == "Possessive pronouns":
        if " " not in a and " " in c:
            return "Missing article", "A possessive pronoun always has le / la / les: le mien, la sienne."
        ra, rc = poss_root(a), poss_root(c)
        if ra and rc and ra != rc:
            return "Wrong owner", "The owner chooses the word (mien / tien / sien / nôtre / vôtre / leur). Check who is speaking."
        if ra and ra == rc:
            return "Possessive gender/number", "Right owner. le / la / les and the ending follow the THING owned."

    if topic == "Prepositions (chez / à / en / au)":
        if "chez" in cw and "chez" not in aw:
            return "Wrong preposition", "Use chez + a person: chez le médecin, chez ma mère."
        return "Wrong preposition", TIPS[topic]

    if topic in VERB_TOPICS:
        if len(cw) == 2 and cw[0] in AVOIR_SET | ETRE_SET:
            aux_c, part_c = cw
            if len(aw) == 1 and lev(sa, strip_accents(part_c)) <= 2:
                return "Missing auxiliary", "Passé composé needs avoir or être + past participle."
            if len(aw) == 2 and aw[0] in AVOIR_SET | ETRE_SET:
                aux_a, part_a = aw
                if (aux_a in AVOIR_SET) != (aux_c in AVOIR_SET):
                    return "Wrong auxiliary (avoir/être)", "Movement verbs and reflexives use être; most others use avoir."
                pa, pc = strip_accents(part_a), strip_accents(part_c)
                if stem(part_a) == stem(part_c) or ((pa.startswith(pc) or pc.startswith(pa)) and abs(len(pa) - len(pc)) <= 2):
                    return "Participle agreement", "With être, the participle agrees with the subject (+e, +s)."
                return "Wrong past participle", f"The past participle is “{part_c}”."
        if len(aw) == 2 and aw[0] in ("vais", "vas", "va", "allons", "allez", "vont") and len(cw) == 1:
            return "Futur proche instead of futur simple", "The futur simple is one word: je serai, nous irons."
        if topic == "Futur simple" or topic == "Conditional":
            if sa[-3:] == sc[-3:] or sa[-4:] == sc[-4:]:
                return "Wrong future stem", "Irregular stems: ser-, aur-, ir-, fer-, viendr-, pourr-, voudr-, verr-."
        if dist <= 3 and sa[:2] == sc[:2]:
            return "Conjugation (ending)", "Right verb, wrong ending. Check the subject and the tense."
        return "Wrong verb form or tense", TIPS.get(topic, "")

    if sc.endswith(("re", "ir", "oir")) and sa.endswith("er") and dist <= 2:
        return "Wrong infinitive ending", f"This verb ends in -{'oir' if sc.endswith('oir') else sc[-2:]}, not -er: “{c}”."

    if len(aw) < len(cw) and all(w in cw for w in aw):
        return "Missing word", f"Part of the answer is missing: “{c}”."

    if topic == "Plurals":
        return "Plural form", TIPS["Plurals"]

    longer, shorter = (sc, sa) if len(sc) >= len(sa) else (sa, sc)
    if stem(a) == stem(c) or (longer.startswith(shorter) and 0 < len(longer) - len(shorter) <= 3 and len(shorter) >= 3):
        return "Gender/number agreement", "Right word, wrong ending. Check -e (feminine) and -s (plural)."

    if len(sc) >= 4 and dist <= max(1, round(len(sc) * 0.34)):
        return "Spelling", f"Very close. The spelling is “{c}”."

    if q.get("kind") == "V":
        return "Vocabulary (didn't know the word)", f"The word is “{c}”."
    return "Wrong word/structure", TIPS.get(topic, "")


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

def load_history():
    try:
        with open(HISTORY_FILE, encoding="utf-8") as f:
            h = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        h = {}
    h.setdefault("sessions", [])
    h.setdefault("missed_items", {})
    h.setdefault("seen", {})
    # Older versions stored missed question ids only
    static = {i[0]: static_q(i) for i in STATIC_GRAMMAR}
    static.update({v[0]: vocab_q(v, random.Random(0)) for v in VOCAB})
    for qid, n in h.pop("missed", {}).items():
        if n > 0 and qid in static:
            h["missed_items"].setdefault(static[qid]["prompt"], {"q": static[qid], "count": n})
    return h


def save_history(h):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(h, f, ensure_ascii=False, indent=1)
    except OSError:
        print("  (Could not save your history file.)")


# ---------------------------------------------------------------------------
# Building a session
# ---------------------------------------------------------------------------

def make_grammar_q(rng, topic_index=None, tense=None, topics=None):
    topics = topics or GRAMMAR_TOPICS
    if tense:
        q = gen_verb(rng, tense)
    else:
        if topic_index is None:
            weights = [w for _, _, w in topics]
            topic_index = rng.choices(range(len(topics)), weights=weights)[0]
        name, gen, _ = topics[topic_index]
        q = static_q(rng.choice(STATIC_GRAMMAR)) if gen is None else gen(rng)
    q.setdefault("kind", "G")
    q.setdefault("id", "gen")
    return q


def grammar_session(rng, n, topic_index=None, tense=None, topics=None):
    out, seen = [], set()
    tries = 0
    while len(out) < n and tries < n * 50:
        tries += 1
        if topics == "both":
            t = GRAMMAR_TOPICS if rng.random() < 0.5 else B1_TOPICS
            q = make_grammar_q(rng, topics=t)
        else:
            q = make_grammar_q(rng, topic_index, tense, topics)
        if q["prompt"] in seen:
            continue
        seen.add(q["prompt"])
        out.append(q)
    return out


def vocab_session(rng, n, history):
    seen = history["seen"]
    ranked = sorted(VOCAB, key=lambda v: (seen.get(v[0], 0), rng.random()))
    return [vocab_q(v, rng) for v in ranked[:n]]


def ask_int(prompt, lo, hi):
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and lo <= int(raw) <= hi:
            return int(raw)
        print(f"  Please enter a number from {lo} to {hi}.")


def choose_session(history, rng):
    review = [v["q"] for v in history["missed_items"].values() if v["count"] > 0]
    print()
    print("═" * 64)
    print("  FRENCH PRACTICE QUIZ  ·  A1 – B1")
    print("═" * 64)
    print("  1. Core grammar (A1–A2)  (new sentences every time)")
    print("  2. B1 grammar            (si clauses, agreement, y/en, dont, subjunctive…)")
    print(f"  3. Active vocabulary     ({len(VOCAB)} words, least-practised first)")
    print("  4. Mixed                 (core + B1 grammar + vocabulary)")
    print("  5. Choose a grammar topic")
    print(f"  6. Review my mistakes    ({len(review)} saved)")
    choice = ask_int("\n  Choose 1–6: ", 1, 6)

    if choice == 6 and review:
        n = ask_int(f"  How many questions? (1–{len(review)}): ", 1, len(review))
        return "Review my mistakes", rng.sample(review, n)
    if choice == 6:
        print("\n  No saved mistakes yet, so here's a mixed quiz instead.")
        choice = 4

    if choice == 5:
        print("\n  CORE (A1–A2)")
        options = []
        for name, _, _ in GRAMMAR_TOPICS:
            options.append(("core", name))
            print(f"   {len(options):>2}. {name}")
        for t, _ in TENSE_TOPICS:
            options.append(("tense", t))
            print(f"   {len(options):>2}. Verb tenses: {t}")
        print("\n  B1")
        for name, _, _ in B1_TOPICS:
            options.append(("b1", name))
            print(f"   {len(options):>2}. {name}")
        t = ask_int(f"\n  Topic (1–{len(options)}): ", 1, len(options))
        n = ask_int("  How many questions? (1–100): ", 1, 100)
        kind, name = options[t - 1]
        if kind == "core":
            idx = [x[0] for x in GRAMMAR_TOPICS].index(name)
            return name, grammar_session(rng, n, topic_index=idx)
        if kind == "tense":
            return f"Verb tenses: {name}", grammar_session(rng, n, tense=dict(TENSE_TOPICS)[name])
        idx = [x[0] for x in B1_TOPICS].index(name)
        return name, grammar_session(rng, n, topic_index=idx, topics=B1_TOPICS)

    if choice == 3:
        n = ask_int(f"  How many questions? (1–{len(VOCAB)}): ", 1, len(VOCAB))
        return "Active vocabulary", vocab_session(rng, n, history)

    n = ask_int("  How many questions? (1–100): ", 1, 100)
    if choice == 1:
        return "Core grammar", grammar_session(rng, n)
    if choice == 2:
        return "B1 grammar", grammar_session(rng, n, topics=B1_TOPICS)
    n_v = n // 3
    qs = grammar_session(rng, n - n_v, topics="both") + vocab_session(rng, n_v, history)
    rng.shuffle(qs)
    return "Mixed", qs


# ---------------------------------------------------------------------------
# Running and reporting
# ---------------------------------------------------------------------------

def fmt_time(s):
    s = int(round(s))
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def run_quiz(questions):
    print()
    print("  Type your answer and press Enter. Type q to stop early.")
    print(f"  Each answer is timed. Over {SLOW_SECONDS} seconds is noted as slow.")
    print("  No corrections until the end. Bonne chance !")
    results = []
    for i, q in enumerate(questions, 1):
        print()
        print(f"  Question {i} of {len(questions)}")
        print(f"  {q['prompt']}")
        start = time.monotonic()
        ans = input("  > ")
        secs = time.monotonic() - start
        if ans.strip().lower() == "q":
            break
        results.append({"q": q, "answer": ans.strip(), "result": check(q, ans), "secs": secs})
    return results


def build_report(mode, results):
    out = []
    p = out.append
    total = len(results)
    correct = sum(1 for r in results if r["result"] != "wrong")
    total_time = sum(r["secs"] for r in results)
    slow = [r for r in results if r["secs"] > SLOW_SECONDS]

    p("═" * 64)
    p("  FRENCH QUIZ REPORT")
    p(f"  Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}    Mode: {mode}")
    p(f"  Score: {correct} / {total}  ({round(100 * correct / total)}%)")
    p(f"  Time: {fmt_time(total_time)} total · {fmt_time(total_time / total)} per question"
      f" · {len(slow)} slow (over {SLOW_SECONDS}s)")
    p("═" * 64)

    for i, r in enumerate(results, 1):
        q = r["q"]
        mark = {"right": "✓", "accent": "✓*", "wrong": "✗"}[r["result"]]
        slow_note = "  ⏱ SLOW" if r["secs"] > SLOW_SECONDS else ""
        p("")
        p(f"  {i:>2}. {mark}  [{q['level']}] {q['topic']}   ({fmt_time(r['secs'])}){slow_note}")
        p(f"      {q['prompt']}")
        p(f"      Your answer:    {r['answer'] or '(blank)'}")
        if r["result"] != "right":
            shown = q["answers"][0] + (f"  (also accepted: {', '.join(q['answers'][1:])})" if len(q["answers"]) > 1 else "")
            p(f"      Correct answer: {shown}")
        if r["result"] == "accent":
            p("      Mistake: Accents. Right word, check the accents.")
        elif r["result"] == "wrong":
            kind, why = diagnose(q, r["answer"])
            r["kind"] = kind
            p(f"      Mistake: {kind}. {why}")

    p("")
    p("─" * 64)
    p("  BY LEVEL")
    by_level = defaultdict(lambda: [0, 0])
    for r in results:
        by_level[r["q"]["level"]][1] += 1
        by_level[r["q"]["level"]][0] += r["result"] != "wrong"
    for lvl in LEVEL_ORDER:
        if lvl in by_level:
            c, t = by_level[lvl]
            p(f"    {lvl}:  {c} / {t}")

    wrong = [r for r in results if r["result"] == "wrong"]
    kinds = Counter(r["kind"] for r in wrong)
    accents = [r["q"]["answers"][0] for r in results if r["result"] == "accent"]
    p("")
    p("─" * 64)
    p("  TYPES OF MISTAKES")
    if not wrong and not accents:
        p("    None this session. Excellent !")
    for kind, n in kinds.most_common():
        p(f"    • {kind}: {n}")
    if accents:
        p(f"    • Accents (counted correct): {len(accents)} → {', '.join(accents)}")

    p("")
    p("─" * 64)
    p("  WEAK AREAS (topics)")
    missed = Counter(r["q"]["topic"] for r in wrong)
    seen = Counter(r["q"]["topic"] for r in results)
    if not missed:
        p("    None this session.")
    for topic, n in missed.most_common():
        p(f"    • {topic}  ({n} of {seen[topic]} missed)")
        p(f"      Tip: {TIPS.get(topic, VOCAB_TIP)}")
    vocab_missed = [r["q"]["answers"][0] for r in wrong if r["q"].get("kind") == "V"]
    if vocab_missed:
        p(f"    Words for your flashcards: {', '.join(vocab_missed)}")

    p("")
    p("─" * 64)
    p(f"  SLOW ANSWERS (over {SLOW_SECONDS} seconds)")
    if not slow:
        p("    None. Good pace !")
    else:
        for r in slow:
            status = "right" if r["result"] != "wrong" else "wrong"
            p(f"    • {fmt_time(r['secs'])}  [{r['q']['level']}] {r['q']['topic']}  ({status}): {r['q']['prompt']}")
        slow_topics = Counter(r["q"]["topic"] for r in slow)
        if any(n > 1 for n in slow_topics.values()):
            p("    Topics that slowed you down most: "
              + ", ".join(t for t, n in slow_topics.most_common() if n > 1))
        p("    Slow but right = you know it but it's not automatic yet. Drill these for speed.")

    strong = [t for t in seen if t not in missed and seen[t] >= 2]
    if strong:
        p("")
        p("─" * 64)
        p("  STRONG AREAS")
        for t in strong:
            p(f"    • {t}")
    p("")
    p("═" * 64)
    return out, correct, total, total_time


def save_report(lines):
    os.makedirs(REPORT_DIR, exist_ok=True)
    base = os.path.join(REPORT_DIR, f"French_quiz_report_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}")
    path, i = base + ".txt", 2
    while os.path.exists(path):
        path, i = f"{base}_{i}.txt", i + 1
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def report(mode, results, history):
    if not results:
        print("\n  No questions answered. À bientôt !")
        return
    lines, correct, total, total_time = build_report(mode, results)
    print()
    print("\n".join(lines))

    for r in results:
        q = r["q"]
        if q.get("kind") == "V":
            history["seen"][q["id"]] = history["seen"].get(q["id"], 0) + 1
        key = q["prompt"]
        if r["result"] == "wrong":
            item = history["missed_items"].setdefault(key, {"q": q, "count": 0})
            item["count"] += 1
        elif key in history["missed_items"]:
            history["missed_items"][key]["count"] -= 1
            if history["missed_items"][key]["count"] <= 0:
                del history["missed_items"][key]
    history["sessions"].append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "mode": mode,
        "score": correct, "total": total, "avg_secs": round(total_time / total, 1),
    })
    save_history(history)

    if len(history["sessions"]) > 1:
        print("  RECENT SESSIONS")
        for s in history["sessions"][-5:]:
            avg = f" · {s['avg_secs']}s per question" if "avg_secs" in s else ""
            print(f"    {s['date']}   {s['score']} / {s['total']}{avg}")
        print()
    try:
        path = save_report(lines)
        print(f"  Report saved to: {path}")
        print("  Upload that file to Claude for a review of your mistakes.")
    except OSError:
        print("  (Could not save the report file.)")
    print("  Missed questions are saved. Choose option 5 next time to review them.")


def main():
    history = load_history()
    rng = random.Random()
    while True:
        mode, questions = choose_session(history, rng)
        results = run_quiz(questions)
        report(mode, results, history)
        again = input("\n  Another session? (o/n): ").strip().lower()
        if again not in ("o", "oui", "y", "yes"):
            print("\n  À bientôt !\n")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\n  À bientôt !\n")
    if FROZEN:
        try:
            input("  Press Enter to close this window.")
        except (KeyboardInterrupt, EOFError):
            pass
