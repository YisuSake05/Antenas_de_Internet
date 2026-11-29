import math
import random
import time

R_DEFECTO = 2          # alcance de cada antena (en cuadras)
INF = float("inf")


# ---------------------------------------------------------------
# 1. LECTURA DE DATOS
# ---------------------------------------------------------------
def leer_numero(mensaje, tipo=int, minimo=0):
    while True:
        try:
            valor = tipo(input(mensaje))
            if valor < minimo:
                print(f"  El valor debe ser >= {minimo}.")
                continue
            return valor
        except ValueError:
            print("  Entrada inválida, intenta de nuevo.")


def leer_manual():
    m = leer_numero("Cantidad de cuadras (m): ", int, 1)
    n = leer_numero("Cantidad de candidatas (n): ", int, 1)
    R = leer_numero(f"Cobertura R en cuadras [{R_DEFECTO}]: ", float, 0)
    cuadras, candidatas = [], []
    print("\n-- Coordenadas de cada cuadra --")
    for i in range(m):
        x = leer_numero(f"  Cuadra {i} - x: ", float, -10**9)
        y = leer_numero(f"  Cuadra {i} - y: ", float, -10**9)
        cuadras.append((x, y))
    print("\n-- Candidatas (x, y, costo) --")
    for j in range(n):
        x = leer_numero(f"  Candidata {j} - x: ", float, -10**9)
        y = leer_numero(f"  Candidata {j} - y: ", float, -10**9)
        c = leer_numero(f"  Candidata {j} - costo: ", float, 1)
        candidatas.append((x, y, c))
    return cuadras, candidatas, R


def generar_demo(m=16, n=30, R=R_DEFECTO, semilla=7):
    """Barrio en cuadrícula (16 cuadras = 4x4) con 30 candidatas aleatorias."""
    random.seed(semilla)
    lado = int(math.sqrt(m))
    cuadras = [(i % lado, i // lado) for i in range(m)]
    candidatas = [(random.randint(0, lado - 1), random.randint(0, lado - 1),
                   random.randint(100, 500)) for _ in range(n)]
    return cuadras, candidatas, R


def generar_sin_solucion():
    """Una cuadra queda lejos de todas las candidatas."""
    cuadras = [(0, 0), (1, 0), (0, 1), (9, 9)]
    candidatas = [(0, 0, 200), (1, 1, 150), (0, 1, 120)]
    return cuadras, candidatas, R_DEFECTO


# ---------------------------------------------------------------
# 2. COBERTURA  (matriz m x n  ->  máscara de bits por candidata)
# ---------------------------------------------------------------
def calcular_cobertura(cuadras, candidatas, R):
    cob_mascara = []      # entero: bit i = 1 si cubre la cuadra i
    cob_dict = {}         # cobertura[j] = {cuadras que cubre}
    for j, (cx, cy, _) in enumerate(candidatas):
        mascara, conjunto = 0, set()
        for i, (x, y) in enumerate(cuadras):
            if math.hypot(x - cx, y - cy) <= R:
                mascara |= 1 << i
                conjunto.add(i)
        cob_mascara.append(mascara)
        cob_dict[j] = conjunto
    return cob_mascara, cob_dict


# ---------------------------------------------------------------
# 3. PROGRAMACIÓN DINÁMICA
# ---------------------------------------------------------------
def resolver_dp(m, candidatas, cob_mascara):
    n = len(candidatas)
    total = 1 << m                 # 2^m estados
    completa = total - 1           # todas las cuadras cubiertas

    dp = [INF] * total             # dp[mask] = costo mínimo para cubrir 'mask'
    padre_mask = [-1] * total      # estado anterior
    padre_cand = [-1] * total      # candidata que se agregó
    dp[0] = 0

    estados_usados = 0
    for mask in range(total):
        if dp[mask] == INF:
            continue
        estados_usados += 1
        if mask == completa:
            continue
        for j in range(n):
            nuevo = mask | cob_mascara[j]
            if nuevo == mask:      # la antena no aporta nada nuevo
                continue
            costo = dp[mask] + candidatas[j][2]
            if costo < dp[nuevo]:
                dp[nuevo] = costo
                padre_mask[nuevo] = mask
                padre_cand[nuevo] = j

    if dp[completa] == INF:
        return None, INF, estados_usados

    # reconstrucción
    elegidas, mask = [], completa
    while mask != 0:
        elegidas.append(padre_cand[mask])
        mask = padre_mask[mask]
    elegidas.reverse()
    return elegidas, dp[completa], estados_usados


# ---------------------------------------------------------------
# 4. GREEDY (solo para comparar en la sección 11)
# ---------------------------------------------------------------
def resolver_greedy(m, candidatas, cob_mascara):
    cubierto, elegidas, costo_total = 0, [], 0
    completa = (1 << m) - 1
    while cubierto != completa:
        mejor, mejor_ratio = -1, INF
        for j, (_, _, c) in enumerate(candidatas):
            nuevas = bin(cob_mascara[j] & ~cubierto).count("1")
            if nuevas > 0 and c / nuevas < mejor_ratio:
                mejor, mejor_ratio = j, c / nuevas
        if mejor == -1:
            return None, INF
        elegidas.append(mejor)
        costo_total += candidatas[mejor][2]
        cubierto |= cob_mascara[mejor]
    return elegidas, costo_total


# ---------------------------------------------------------------
# 5. SALIDA
# ---------------------------------------------------------------
def mostrar_resultado(m, candidatas, cob_dict, elegidas, costo):
    print("\n===== RESULTADO (Programación dinámica) =====")
    cubiertas = set()
    for j in elegidas:
        x, y, c = candidatas[j]
        nuevas = sorted(cob_dict[j])
        cubiertas |= cob_dict[j]
        print(f"Antena en candidata {j} ({x}, {y}) | costo {c} | cubre cuadras {nuevas}")
    print(f"Antenas instaladas : {len(elegidas)}")
    print(f"Cobertura          : {len(cubiertas)}/{m} cuadras ({100*len(cubiertas)/m:.0f}%)")
    print(f"COSTO TOTAL MÍNIMO : {costo}")


def ejecutar(cuadras, candidatas, R):
    m, n = len(cuadras), len(candidatas)
    print(f"\nDatos: m = {m} cuadras, n = {n} candidatas, R = {R}")
    cob_mascara, cob_dict = calcular_cobertura(cuadras, candidatas, R)

    # Validación: cuadras que ninguna candidata alcanza
    union = 0
    for mk in cob_mascara:
        union |= mk
    sin_cobertura = [i for i in range(m) if not (union >> i) & 1]
    if sin_cobertura:
        print("\nNO EXISTE SOLUCIÓN COMPLETA.")
        print(f"Cuadras fuera del alcance de todas las candidatas: {sin_cobertura}")
        return

    if m > 22:
        print("m demasiado grande: la tabla de 2^m estados no entra en memoria.")
        return

    t0 = time.perf_counter()
    elegidas, costo, estados = resolver_dp(m, candidatas, cob_mascara)
    t_dp = time.perf_counter() - t0
    mostrar_resultado(m, candidatas, cob_dict, elegidas, costo)
    print(f"Estados alcanzados : {estados} de {1 << m}")
    print(f"Tiempo DP          : {t_dp:.4f} s")

    t0 = time.perf_counter()
    g_elegidas, g_costo = resolver_greedy(m, candidatas, cob_mascara)
    t_g = time.perf_counter() - t0
    print(f"\n[Comparación] Greedy: costo {g_costo} con {len(g_elegidas)} antenas, {t_g:.6f} s")


def main():
    while True:
        print("\n===== OPTIMIZADOR DE ANTENAS DE INTERNET =====")
        print("1. Ingresar datos manualmente")
        print("2. Demo: 16 cuadras y 30 candidatas")
        print("3. Caso sin solución")
        print("4. Salir")
        op = input("Opción: ").strip()
        if op == "1":
            ejecutar(*leer_manual())
        elif op == "2":
            ejecutar(*generar_demo())
        elif op == "3":
            ejecutar(*generar_sin_solucion())
        elif op == "4":
            print("Fin del programa.")
            break
        else:
            print("Opción inválida.")


if __name__ == "__main__":
    main()