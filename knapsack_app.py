import io
import time
import random
import matplotlib.pyplot as plt
import streamlit as st

import tabu1_search as ts


st.set_page_config(page_title="Knapsack - Tabu Search", page_icon="🎒", layout="wide")

st.title("Knapsack Problem – Tabu Search")
st.caption("Application interactive pour résoudre le problème du sac à dos 0-1.")

st.markdown("""
Chargez une instance au format TXT. La première ligne contient le nombre d'objets
et la capacité, puis chaque ligne contient les données d'un objet.
""")

uploaded_file = st.file_uploader("Choisir un fichier d'instance (.txt)", type=["txt"])

with st.sidebar:
    st.header("Paramètres de l'algorithme")
    max_iter = st.number_input("Maximum iterations", min_value=1, max_value=100000,
                               value=100, step=10)
    max_no_improve = st.number_input("Maximum iterations without improvement",
                                     min_value=1, max_value=100000, value=30, step=5)
    seed = st.number_input("Random seed (pour reproduire le test)",
                           min_value=0, max_value=10**9, value=42, step=1)

if uploaded_file is not None:
    raw_text = uploaded_file.getvalue().decode("utf-8-sig")
    st.subheader("Contenu de l'instance")
    with st.expander("Afficher le fichier chargé"):
        st.code(raw_text, language="text")

    if st.button("Run Tabu Search", type="primary"):
        try:
            # Reproduit le format accepté par load_instance() dans tabu1_search.py
            lines = raw_text.splitlines()
            if not lines:
                raise ValueError("Le fichier est vide.")

            header = lines[0].split("#")[0].split()
            if len(header) < 2:
                raise ValueError("La première ligne doit contenir : nombre_objets capacité.")

            n = int(float(header[0]))
            capacity = float(header[1])
            profits, weights = [], []

            for line in lines[1:]:
                line = line.split("#")[0].strip()
                if not line:
                    continue
                try:
                    values = list(map(float, line.split()))
                except ValueError:
                    continue

                if len(values) >= 3:
                    profit, weight = values[-2], values[-1]
                elif len(values) == 2:
                    profit, weight = values[0], values[1]
                else:
                    continue

                if weight <= 0:
                    raise ValueError("Les poids doivent être strictement positifs.")
                profits.append(profit)
                weights.append(weight)
                if len(profits) == n:
                    break

            if n <= 0:
                raise ValueError("Le nombre d'objets doit être positif.")
            if len(profits) != n:
                raise ValueError(f"{n} objets attendus, mais {len(profits)} trouvés.")
            if capacity <= 0:
                raise ValueError("La capacité doit être strictement positive.")

            random.seed(int(seed))
            start = time.perf_counter()
            (best_solution, best_profit, iterations,
             tabu_list, best_history) = ts.tabu_search(
                profits, weights, capacity, int(max_iter), int(max_no_improve)
            )
            execution_time = time.perf_counter() - start
            total_profit, total_weight = ts.calculate_solution(
                best_solution, profits, weights
            )
            selected_objects = [i + 1 for i, x in enumerate(best_solution) if x == 1]

            st.success("Exécution terminée.")
            st.subheader("Caractéristiques de l'instance")
            c1, c2, c3 = st.columns(3)
            c1.metric("Nombre d'objets", n)
            c2.metric("Capacité", f"{capacity:g}")
            c3.metric("Itérations effectuées", iterations)

            st.subheader("Meilleure solution trouvée")
            c1, c2, c3 = st.columns(3)
            c1.metric("Profit total", f"{total_profit:g}")
            c2.metric("Poids total", f"{total_weight:g}")
            c3.metric("Temps d'exécution", f"{execution_time:.6f} s")

            st.write("**Vecteur solution :**")
            st.code(str(best_solution))
            st.write("**Objets sélectionnés (numérotation à partir de 1) :**")
            st.write(selected_objects if selected_objects else "Aucun objet sélectionné.")
            st.write(f"**Utilisation de la capacité :** {total_weight / capacity * 100:.2f}%")
            st.write(f"**Taille de la liste Tabou :** {len(tabu_list)}")

            st.subheader("Évolution du meilleur profit")
            if best_history:
                fig, ax = plt.subplots(figsize=(9, 4))
                ax.plot(range(1, len(best_history) + 1), best_history,
                        marker="o", markersize=3, linewidth=1.5)
                ax.set_xlabel("Itérations")
                ax.set_ylabel("Meilleur profit")
                ax.set_title("Évolution du meilleur profit – Tabu Search")
                ax.grid(True, alpha=0.3)
                st.pyplot(fig)
                plt.close(fig)
            else:
                st.info("Aucune itération n'a été effectuée.")

            with st.expander("Détails numériques"):
                st.write({"profits": profits, "weights": weights,
                          "capacity": capacity, "tabu_list": sorted(map(str, tabu_list))})

        except Exception as error:
            st.error(f"Erreur pendant l'exécution : {error}")
            st.info("Vérifiez le format du fichier TXT et les paramètres.")
else:
    st.info("Chargez un fichier TXT pour commencer.")
