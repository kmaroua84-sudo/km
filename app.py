import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import random

from collections import deque


# ==========================================
# 1. PARAMETRES GENERAUX
# ==========================================

NB_PERSONNES = 150
TEMPS_MAX = 600
NB_REPETITIONS = 40

PROBABILITE_BASE = 0.95
EFFET_ENCOMBREMENT = 0.18

LIGNES = 55
COLONNES = 105

GRAINE = 42


# ==========================================
# 2. INTERFACE
# ==========================================

st.set_page_config(
    page_title="Simulation d'évacuation",
    layout="wide"
)

st.title("Simulation de l'évacuation d'un bâtiment")

st.write(
    "Étude de l'influence de différentes situations "
    "sur le déroulement de l'évacuation."
)

st.info(
    "Trois scénarios sont étudiés : situation normale, "
    "sortie indisponible et forte concentration de personnes."
)


# ==========================================
# 3. CONSTRUCTION DU PLAN
# ==========================================

def creer_plan():

    plan = np.zeros((LIGNES, COLONNES), dtype=int)

    plan[10:43, 5:30] = 1
    plan[10:43, 38:63] = 1
    plan[10:43, 71:96] = 1

    plan[24:29, 29:39] = 1
    plan[24:29, 62:72] = 1

    sorties = (
        [(y, 5) for y in range(15, 18)] +
        [(y, 5) for y in range(35, 38)] +

        [(10, x) for x in range(48, 51)] +
        [(42, x) for x in range(50, 53)] +

        [(y, 95) for y in range(15, 18)] +
        [(y, 95) for y in range(35, 38)]
    )

    return plan, set(sorties)


# ==========================================
# 4. CALCUL DES DISTANCES
# ==========================================

def calculer_distances(plan, sorties):

    distances = np.full(plan.shape, np.inf)

    file = deque()

    for y, x in sorties:

        distances[y, x] = 0
        file.append((y, x))

    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    while file:

        y, x = file.popleft()

        for dy, dx in directions:

            ny = y + dy
            nx = x + dx

            if (
                0 <= ny < LIGNES
                and 0 <= nx < COLONNES
                and plan[ny, nx] == 1
                and distances[ny, nx] == np.inf
            ):

                distances[ny, nx] = distances[y, x] + 1

                file.append((ny, nx))

    return distances


# ==========================================
# 5. VOISINAGE
# ==========================================

def voisins(y, x):

    return [
        (y - 1, x),
        (y + 1, x),
        (y, x - 1),
        (y, x + 1)
    ]


# ==========================================
# 6. CREATION DES SCENARIOS
# ==========================================

def creer_scenario(nom):

    plan, sorties = creer_plan()

    sorties_fermees = set()

    # Scenario 2 : une sortie devient indisponible

    if nom == "Sortie indisponible":

        sorties_fermees = {
            (y, 95)
            for y in list(range(15, 18)) + list(range(35, 38))
        }

        sorties = sorties - sorties_fermees

        for y, x in sorties_fermees:
            plan[y, x] = 0

    distances = calculer_distances(plan, sorties)

    return plan, sorties, sorties_fermees, distances


# ==========================================
# 7. POSITIONS INITIALES
# ==========================================

def generer_positions(plan, sorties, nom, rng):

    cases = [
        (y, x)
        for y in range(LIGNES)
        for x in range(COLONNES)
        if plan[y, x] == 1
        and (y, x) not in sorties
    ]

    # Scenario 3 : concentration dans la zone centrale

    if nom == "Forte concentration":

        cases = [
            (y, x)
            for y in range(18, 36)
            for x in range(43, 59)
            if plan[y, x] == 1
            and (y, x) not in sorties
        ]

    return rng.sample(cases, NB_PERSONNES)


# ==========================================
# 8. SIMULATION D'UNE EVACUATION
# ==========================================

def simuler(nom, graine, suivre=False):

    rng = random.Random(graine)

    plan, sorties, sorties_fermees, distances = (
        creer_scenario(nom)
    )

    positions = generer_positions(
        plan, sorties, nom, rng
    )

    personnes = {
        i: position
        for i, position in enumerate(positions)
    }

    historique = [0]

    temps_evacuation = []

    # Suivi de quelques personnes

    trajectoires = {
        i: [personnes[i]]
        for i in range(min(8, NB_PERSONNES))
    }

    temps = 0

    for temps in range(1, TEMPS_MAX + 1):

        ordre = list(personnes.keys())

        rng.shuffle(ordre)

        occupees = set(personnes.values())

        for identifiant in ordre:

            if identifiant not in personnes:
                continue

            y, x = personnes[identifiant]

            distance_actuelle = distances[y, x]

            candidats = []

            for ny, nx in voisins(y, x):

                if (
                    0 <= ny < LIGNES
                    and 0 <= nx < COLONNES
                    and plan[ny, nx] == 1
                    and distances[ny, nx] < distance_actuelle
                    and (ny, nx) not in occupees
                ):

                    candidats.append((ny, nx))

            if not candidats:
                continue

            meilleure_distance = min(
                distances[case[0], case[1]]
                for case in candidats
            )

            meilleurs = [
                case for case in candidats
                if distances[case[0], case[1]]
                == meilleure_distance
            ]

            destination = rng.choice(meilleurs)

            # Influence de l'encombrement local

            densite = sum(
                1 for case in voisins(y, x)
                if case in occupees
            )

            probabilite = max(
                0.15,
                PROBABILITE_BASE
                - EFFET_ENCOMBREMENT * densite
            )

            if rng.random() <= probabilite:

                occupees.remove((y, x))

                personnes[identifiant] = destination

                if destination in sorties:

                    del personnes[identifiant]

                    temps_evacuation.append(temps)

                else:

                    occupees.add(destination)

                if identifiant in trajectoires:

                    trajectoires[identifiant].append(
                        destination
                    )

        nombre_evacuees = NB_PERSONNES - len(personnes)

        historique.append(nombre_evacuees)

        if len(personnes) == 0:
            break

    resultat = {

        "historique": historique,

        "evacuees": NB_PERSONNES - len(personnes),

        "restantes": len(personnes),

        "temps_moyen": (
            np.mean(temps_evacuation)
            if temps_evacuation else np.nan
        ),

        "temps_maximal": (
            max(temps_evacuation)
            if temps_evacuation else np.nan
        ),

        "trajectoires": trajectoires,

        "plan": plan,

        "sorties": sorties,

        "sorties_fermees": sorties_fermees

    }

    return resultat


# ==========================================
# 9. SIMULATION DES TROIS SCENARIOS
# ==========================================

@st.cache_data(show_spinner=False)
def executer_simulations():

    scenarios = [
        "Situation normale",
        "Sortie indisponible",
        "Forte concentration"
    ]

    resultats = {}

    for nom in scenarios:

        repetitions = []

        for r in range(NB_REPETITIONS):

            resultat = simuler(
                nom,
                GRAINE + r,
                suivre=(r == 0)
            )

            repetitions.append(resultat)

        resultats[nom] = repetitions

    return resultats


# ==========================================
# 10. BOUTON DE LANCEMENT
# ==========================================

if st.button("Lancer la simulation", type="primary"):

    with st.spinner("Simulation en cours..."):

        resultats = executer_simulations()

    st.success("Simulation terminée avec succès !")

    st.session_state["resultats"] = resultats


# ==========================================
# 11. AFFICHAGE DES RESULTATS
# ==========================================

if "resultats" in st.session_state:

    resultats = st.session_state["resultats"]

    st.header("1. Comparaison de l'évolution de l'évacuation")

    fig, ax = plt.subplots(figsize=(11, 5))

    couleurs = [
        "blue",
        "red",
        "green"
    ]

    maximum_temps = 0

    courbes = {}

    for nom, repetitions in resultats.items():

        historiques = []

        for resultat in repetitions:

            h = resultat["historique"]

            h = h + [h[-1]] * (TEMPS_MAX + 1 - len(h))

            historiques.append(h)

        moyenne = np.mean(historiques, axis=0)

        courbes[nom] = moyenne

        maximum_temps = max(
            maximum_temps,
            max(
                r["temps_maximal"]
                if not np.isnan(r["temps_maximal"])
                else TEMPS_MAX
                for r in repetitions
            )
        )

    for (nom, moyenne), couleur in zip(
        courbes.items(), couleurs
    ):

        ax.plot(
            range(TEMPS_MAX + 1),
            moyenne,
            linewidth=2.5,
            color=couleur,
            label=nom
        )

    ax.set_title(
        "Évolution moyenne de l'évacuation selon le scénario"
    )

    ax.set_xlabel("Temps (pas de simulation)")

    ax.set_ylabel("Nombre moyen de personnes évacuées")

    ax.set_xlim(0, min(TEMPS_MAX, max(30, maximum_temps + 10)))

    ax.set_ylim(0, NB_PERSONNES + 15)

    ax.grid(True, alpha=0.3)

    ax.legend()

    fig.tight_layout()

    st.pyplot(fig)

    plt.close(fig)


    # ======================================
    # 12. SYNTHESE DES INDICATEURS
    # ======================================

    st.header("2. Synthèse des indicateurs")

    tableau = []

    for nom, repetitions in resultats.items():

        moyenne_evacuees = np.mean([
            r["evacuees"] for r in repetitions
        ])

        moyenne_restantes = np.mean([
            r["restantes"] for r in repetitions
        ])

        taux = (
            moyenne_evacuees / NB_PERSONNES
        ) * 100

        temps_moyen = np.nanmean([
            r["temps_moyen"] for r in repetitions
        ])

        temps_maximal = np.nanmean([
            r["temps_maximal"] for r in repetitions
        ])

        tableau.append({

            "Scénario": nom,

            "Évacués moyens": round(moyenne_evacuees, 2),

            "Personnes restantes": round(moyenne_restantes, 2),

            "Taux d'évacuation (%)": round(taux, 2),

            "Temps moyen": round(temps_moyen, 2),

            "Temps maximal moyen": round(temps_maximal, 2)

        })

    df = pd.DataFrame(tableau)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


    # ======================================
    # 13. TRAJECTOIRES DES PERSONNES
    # ======================================

    st.header("3. Trajectoires des personnes")

    for nom, repetitions in resultats.items():

        resultat = repetitions[0]

        st.subheader(nom)

        fig, ax = plt.subplots(figsize=(11, 5))

        ax.imshow(
            resultat["plan"],
            cmap="Greys",
            origin="upper"
        )

        for identifiant, trajet in resultat["trajectoires"].items():

            if len(trajet) > 1:

                yy = [p[0] for p in trajet]

                xx = [p[1] for p in trajet]

                ax.plot(
                    xx,
                    yy,
                    linewidth=1.5,
                    alpha=0.8
                )

                ax.scatter(
                    xx[0],
                    yy[0],
                    s=35,
                    marker="o",
                    label="Départ" if identifiant == 0 else None
                )

                if trajet[-1] in resultat["sorties"]:

                    ax.scatter(
                        xx[-1],
                        yy[-1],
                        s=55,
                        marker="*",
                        label="Arrivée" if identifiant == 0 else None
                    )

        # Sorties actives

        ys = [p[0] for p in resultat["sorties"]]

        xs = [p[1] for p in resultat["sorties"]]

        ax.scatter(
            xs,
            ys,
            s=65,
            color="deeppink",
            marker="s",
            label="Sorties actives"
        )

        # Sorties fermées

        fermees = resultat["sorties_fermees"]

        if fermees:

            yf = [p[0] for p in fermees]

            xf = [p[1] for p in fermees]

            ax.scatter(
                xf,
                yf,
                s=65,
                color="red",
                marker="x",
                label="Sorties indisponibles"
            )

        ax.set_title("Trajectoires — " + nom)

        ax.set_xlabel("Coordonnée x")

        ax.set_ylabel("Coordonnée y")

        ax.legend()

        fig.tight_layout()

        st.pyplot(fig)

        plt.close(fig)


    # ======================================
    # 14. ANALYSE DES RESULTATS
    # ======================================

    st.header("4. Analyse des résultats")

    st.write(
        "Les résultats permettent d'étudier l'influence "
        "des conditions initiales et de la disponibilité "
        "des sorties sur le déroulement de l'évacuation."
    )

    st.write(
        "La situation normale représente le cas de référence. "
        "Le scénario de sortie indisponible permet d'observer "
        "les conséquences de la fermeture de certaines sorties."
    )

    st.write(
        "Le scénario de forte concentration permet d'étudier "
        "l'influence du regroupement initial des personnes "
        "sur leur déplacement et sur le temps d'évacuation."
    )

    st.write(
        "Les résultats sont calculés à partir de "
        f"{NB_REPETITIONS} répétitions pour chaque scénario."
    )

    st.success("Toutes les analyses ont été affichées.")