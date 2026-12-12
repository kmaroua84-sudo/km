import random
import time
import matplotlib.pyplot as plt


# ==========================================
# 1. LECTURE DE L'INSTANCE
# ==========================================

def load_instance(filename):

    profits = []
    weights = []

    with open(filename, "r") as file:
        lines = file.readlines()

    header = lines[0].split("#")[0].split()

    n = int(float(header[0]))
    capacity = float(header[1])

    for line in lines[1:]:

        line = line.split("#")[0].strip()

        if not line:
            continue

        try:
            values = list(map(float, line.split()))
        except ValueError:
            continue

        if len(values) >= 3:
            profit = values[-2]
            weight = values[-1]

        elif len(values) == 2:
            profit = values[0]
            weight = values[1]

        else:
            continue

        if weight <= 0:
            raise ValueError("Weight must be positive.")

        profits.append(profit)
        weights.append(weight)

        if len(profits) == n:
            break

    if len(profits) != n:
        raise ValueError(
            f"Expected {n} objects, found {len(profits)}."
        )

    return profits, weights, capacity


# ==========================================
# 2. CALCUL DES VALEURS
# ==========================================

def calculate_solution(solution, profits, weights):

    profit = sum(
        solution[i] * profits[i]
        for i in range(len(solution))
    )

    weight = sum(
        solution[i] * weights[i]
        for i in range(len(solution))
    )

    return profit, weight


# ==========================================
# 3. SOLUTION INITIALE
# ==========================================

def initial_solution(profits, weights, capacity):

    n = len(profits)
    solution = [0] * n

    indices = list(range(n))
    random.shuffle(indices)

    current_weight = 0

    for i in indices:

        if current_weight + weights[i] <= capacity:
            solution[i] = 1
            current_weight += weights[i]

    return solution


# ==========================================
# 4. GENERATION DES VOISINS
# ==========================================

def generate_neighbors(solution, profits, weights, capacity):

    n = len(solution)
    neighbors = []

    _, current_weight = calculate_solution(
        solution, profits, weights
    )

    # ADD
    for i in range(n):

        if solution[i] == 0:

            if current_weight + weights[i] <= capacity:

                new_solution = solution.copy()
                new_solution[i] = 1

                neighbors.append(
                    (new_solution, ("ADD", i))
                )

    # REMOVE
    for i in range(n):

        if solution[i] == 1:

            new_solution = solution.copy()
            new_solution[i] = 0

            neighbors.append(
                (new_solution, ("REMOVE", i))
            )

    # SWAP
    selected = [
        i for i in range(n) if solution[i] == 1
    ]

    not_selected = [
        i for i in range(n) if solution[i] == 0
    ]

    for i in selected:

        for j in not_selected:

            new_weight = (
                current_weight - weights[i] + weights[j]
            )

            if new_weight <= capacity:

                new_solution = solution.copy()
                new_solution[i] = 0
                new_solution[j] = 1

                neighbors.append(
                    (new_solution, ("SWAP", i, j))
                )

    return neighbors


# ==========================================
# 5. MOUVEMENT INVERSE
# ==========================================

def reverse_move(move):

    if move[0] == "ADD":
        return ("REMOVE", move[1])

    if move[0] == "REMOVE":
        return ("ADD", move[1])

    if move[0] == "SWAP":
        return ("SWAP", move[2], move[1])


# ==========================================
# 6. TABU SEARCH
# ==========================================

def tabu_search(
    profits, weights, capacity,
    max_iter, max_no_improve
):

    current_solution = initial_solution(
        profits, weights, capacity
    )

    current_profit, _ = calculate_solution(
        current_solution, profits, weights
    )

    best_solution = current_solution.copy()
    best_profit = current_profit

    # Liste Tabu permanente
    tabu_list = set()

    best_history = []

    no_improve = 0
    iterations = 0

    for iteration in range(max_iter):

        neighbors = generate_neighbors(
            current_solution, profits, weights, capacity
        )

        best_neighbor = None
        best_neighbor_profit = float("-inf")
        selected_move = None

        for neighbor, move in neighbors:

            neighbor_profit, _ = calculate_solution(
                neighbor, profits, weights
            )

            reverse = reverse_move(move)

            is_tabu = reverse in tabu_list

            # Critère d'aspiration
            if is_tabu and neighbor_profit <= best_profit:
                continue

            if neighbor_profit > best_neighbor_profit:

                best_neighbor = neighbor
                best_neighbor_profit = neighbor_profit
                selected_move = move

        if best_neighbor is None:
            break

        current_solution = best_neighbor

        # Ajouter le mouvement inverse à la liste Tabu
        tabu_list.add(reverse_move(selected_move))

        if best_neighbor_profit > best_profit:

            best_profit = best_neighbor_profit
            best_solution = current_solution.copy()
            no_improve = 0

        else:
            no_improve += 1

        best_history.append(best_profit)
        iterations = iteration + 1

        if no_improve >= max_no_improve:
            break

    return (
        best_solution,
        best_profit,
        iterations,
        tabu_list,
        best_history
    )


# ==========================================
# 7. TRAITEMENT D'UNE INSTANCE
# ==========================================

def run_instance(filename, max_iter, max_no_improve):

    profits, weights, capacity = load_instance(filename)

    print("\nInstance loaded successfully.")
    print("Number of objects:", len(profits))
    print("Capacity:", capacity)

    start_time = time.perf_counter()

    (
        best_solution,
        best_profit,
        iterations,
        tabu_list,
        best_history
    ) = tabu_search(
        profits, weights, capacity,
        max_iter, max_no_improve
    )

    execution_time = time.perf_counter() - start_time

    total_profit, total_weight = calculate_solution(
        best_solution, profits, weights
    )

    selected_objects = [
        i + 1
        for i in range(len(best_solution))
        if best_solution[i] == 1
    ]

    print("\n========== FINAL RESULTS ==========")
    print("Best solution:", best_solution)
    print("Selected objects:", selected_objects)
    print("Total profit:", total_profit)
    print("Total weight:", total_weight)
    print("Capacity:", capacity)

    print(
        "Capacity utilization:",
        round(total_weight / capacity * 100, 2), "%"
    )

    print("Number of iterations:", iterations)
    print("Tabu List size:", len(tabu_list))
    print("Execution time:", round(execution_time, 6), "seconds")
    print("===================================")

    # Valeur optimale facultative pour la comparaison
    optimal_input = input(
        "\nEnter Branch and Bound optimal profit "
        "(or press Enter to skip): "
    )

    plt.figure(figsize=(10, 6))

    iteration_points = list(
        range(1, len(best_history) + 1)
    )

    plt.plot(
        iteration_points,
        best_history,
        marker='o',
        markersize=4,
        linewidth=1.5,
        label='Tabu Search'
    )

    if optimal_input.strip():

        optimal_profit = float(optimal_input)

        plt.axhline(
            y=optimal_profit,
            linestyle='--',
            linewidth=1.5,
            label='Optimum Branch and Bound'
        )

    plt.title("Evaluation du meilleur profit")
    plt.xlabel("Iterations")
    plt.ylabel("Profit")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.show()


# ==========================================
# 8. PROGRAMME PRINCIPAL
# ==========================================

if __name__ == "__main__":
    print("====================================")
    print("       KNAPSACK - TABU SEARCH")
    print("          GENERAL VERSION")
    print("====================================")

    max_iter = int(input("Maximum iterations: "))

    max_no_improve = int(
    input("Maximum iterations without improvement: ")
)

    while True:

        print("\n------------------------------------")

        filename = input(
        "Enter instance file name (or exit): "
    ).strip()

        if filename.lower() == "exit":
            print("\nProgram terminated.")
            break

        if not filename:
            continue

        try:
            run_instance(
                filename,
                max_iter,
                max_no_improve
            )

        except Exception as error:
            print("\nError:", error)
            print("Please check the instance file.")
