import math
import random
import time

INF = float("inf")   #valor infinito para iniciar en la tabla de PD 
EPS = 1e-9            # tolerancia para comparar distancias con R
MAX_CUADRAS = 22      # Es el limite de cuadras para que la tabla de PD no se agote en memoria 



def pedir_numero(mensaje, tipo=float, positivo=False):
    #Pide un número por consola y repite hasta recibir un valor válido.
    while True:
        texto = input(mensaje).strip().replace(",", ".")
        try:
            valor = tipo(texto)
        except ValueError:
            print("  Valor no válido, intente de nuevo.")
            continue
        if positivo and valor <= 0:
            print("  El valor debe ser mayor que 0.")
            continue
        return valor


def leer_manual():
    """
    #PARA ESTA FUNCIÓN SERIA EL TIEMPO DE EJECUCIÓN DE LA FUNCIÓN ES O(m + n) YA QUE SOLO LEE LOS DATOS Y GUARDA EN LISTAS 
    #Lee m, n, R, las coordenadas de las cuadras y de las candidatas.
    #Se guarda en una lista de tuplas (x, y) para las cuadras y (x, y, costo) para las candidatas.
    """
    m = pedir_numero("Cantidad de cuadras (m): ", int, positivo=True)
    if m > MAX_CUADRAS:
        print(f"  Con m = {m} la tabla tendría 2^{m} entradas y se agotaría la " + f"memoria. El máximo permitido es {MAX_CUADRAS}.")
        return None
    n = pedir_numero("Cantidad de candidatas (n): ", int, positivo=True)
    radio = pedir_numero("Radio de cobertura R: ", float, positivo=True)

    cuadras = []
    print("Coordenadas de las cuadras:")
    for i in range(m):
        x = pedir_numero(f"  Cuadra {i + 1} - x: ")
        y = pedir_numero(f"  Cuadra {i + 1} - y: ")
        cuadras.append((x, y))

    candidatas = []
    print("Ubicaciones candidatas (x, y, costo):")
    for j in range(n):
        x = pedir_numero(f"  Candidata {j + 1} - x: ")
        y = pedir_numero(f"  Candidata {j + 1} - y: ")
        costo = pedir_numero(f"  Candidata {j + 1} - costo: ", float, positivo=True)
        candidatas.append((x, y, costo))
    return cuadras, candidatas, radio


def generar_demo(m=16, n=30, lado=8.0, radio=2.0, semilla=42):
    """
    Genera un barrio de demostración reproducible (semilla fija).
    Las primeras m candidatas se colocan cerca de cada cuadra para que el
    barrio tenga solución; las demás se reparten al azar por todo el barrio.
    rng es un generador de números aleatorios independiente para que no afecte a otros usos de random.
    SEMILLA SE REFIERE A LA SEMILLA DEL GENERADOR DE NÚMEROS ALEATORIOS PARA QUE EL BARRIO SEA REPRODUCIBLE  
    en donde m es la cantidad de cuadras, n la cantidad de candidatas, lado es el tamaño del barrio 
    y radio es el alcance de la cobertura de cada antena 
    """
    rng = random.Random(semilla)
    cuadras = [(rng.randint(0, int(lado * 10)) / 10,
                rng.randint(0, int(lado * 10)) / 10) for _ in range(m)] #se genera una lista de tuplas con las coordenadas de las cuadras 

    candidatas = []
    for i in range(m):
        qx, qy = cuadras[i] # guarda las coordenadas de la cuadra i en qx y qy 
        x = round(qx + rng.randint(-12, 12) / 10, 1) # se redondea a un decimal y se le suma un valor aleatorio entre -1.2 y 1.2 para que la candidata quede cerca de la cuadra 
        y = round(qy + rng.randint(-12, 12) / 10, 1)
        candidatas.append((x, y, rng.randint(8, 30) * 100)) #se agrega la candidata a la lista con un costo aleatorio entre 800 y 3000
        
    for _ in range(n - m):
        x = rng.randint(0, int(lado * 10)) / 10
        y = rng.randint(0, int(lado * 10)) / 10
        candidatas.append((x, y, rng.randint(8, 30) * 100))
    rng.shuffle(candidatas)
    return cuadras, candidatas, radio


def generar_sin_solucion():
    """Igual que la demo, pero una cuadra queda lejos de todas las candidatas."""
    cuadras, candidatas, radio = generar_demo()
    cuadras[-1] = (60.0, 60.0)
    return cuadras, candidatas, radio


# --------------------------------------------------------------------------
# 2. COBERTURA
# --------------------------------------------------------------------------
def calcular_cobertura(cuadras, candidatas, radio):
    """
    Devuelve, para cada candidata:
      - masks[j]:   máscara de bits (bit i = 1 si la cuadra i queda cubierta)
      - detalle[j]: lista de índices de las cuadras que alcanza (para mostrar)
    Una cuadra está cubierta si la distancia euclidiana es <= R.  Costo: O(n*m)
    """
    masks, detalle = [], []
    for (cx, cy, _) in candidatas:
        mascara, lista = 0, []
        for i, (qx, qy) in enumerate(cuadras):
            if math.hypot(qx - cx, qy - cy) <= radio + EPS:
                mascara |= 1 << i
                lista.append(i)
        masks.append(mascara)
        detalle.append(lista)
    return masks, detalle


def cuadras_sin_cobertura(masks, m):
    """Índices de las cuadras que ninguna candidata alcanza."""
    union = 0
    for mascara in masks:
        union |= mascara
    return [i for i in range(m) if not (union >> i) & 1]


# --------------------------------------------------------------------------
# 3. ALGORITMOS
# --------------------------------------------------------------------------
def resolver_dp(masks, costos, m):
    """
    Programación dinámica con máscaras de bits.
    Tiempo O(2^m * n)  |  Espacio O(2^m)
    Devuelve None si no existe solución completa.
    """
    n = len(masks)
    completa = (1 << m) - 1                # todas las cuadras cubiertas
    dp = [INF] * (completa + 1)
    padre_mask = [-1] * (completa + 1)     # estado anterior (para reconstruir)
    padre_cand = [-1] * (completa + 1)     # candidata agregada en ese paso
    dp[0] = 0                              # cubrir nada cuesta 0

    for mascara in range(completa + 1):    # orden creciente: nuevo > mascara
        base = dp[mascara]
        if base == INF:
            continue                       # estado inalcanzable
        for j in range(n):
            nuevo = mascara | masks[j]
            if nuevo == mascara:
                continue                   # no aporta cuadras nuevas
            costo = base + costos[j]
            if costo < dp[nuevo]:
                dp[nuevo] = costo
                padre_mask[nuevo] = mascara
                padre_cand[nuevo] = j

    if dp[completa] == INF:
        return None

    antenas, actual = [], completa         # reconstrucción de la solución
    while actual != 0:
        antenas.append(padre_cand[actual])
        actual = padre_mask[actual]
    antenas.reverse()

    alcanzados = sum(1 for valor in dp if valor != INF)
    return {"costo": dp[completa], "antenas": antenas,
            "estados": alcanzados, "total_estados": completa + 1}


def resolver_greedy(masks, costos, m):
    """
    Greedy: en cada paso elige la candidata con menor costo por cuadra nueva.
    Tiempo O(n^2 * m)  |  No garantiza el óptimo.
    """
    n = len(masks)
    completa = (1 << m) - 1
    cubierto, elegidas, total = 0, [], 0
    while cubierto != completa:
        mejor, mejor_ratio = None, INF
        for j in range(n):
            if j in elegidas:
                continue
            nuevas = bin(masks[j] & ~cubierto).count("1")
            if nuevas == 0:
                continue
            ratio = costos[j] / nuevas
            if ratio < mejor_ratio:
                mejor, mejor_ratio = j, ratio
        if mejor is None:
            return None
        elegidas.append(mejor)
        cubierto |= masks[mejor]
        total += costos[mejor]
    return {"costo": total, "antenas": elegidas}


# --------------------------------------------------------------------------
# 4. SALIDA POR CONSOLA
# --------------------------------------------------------------------------
def fmt_costo(valor):
    return f"S/ {valor:,.2f}"


def fmt_lista(indices):
    """Convierte índices base 0 en etiquetas C1, C2, ... para el usuario."""
    return ", ".join(f"C{i + 1}" for i in indices) if indices else "-"


def mostrar_entrada(cuadras, candidatas, radio):
    print("\n" + "=" * 64)
    print(" DATOS DE ENTRADA")
    print("=" * 64)
    print(f"Cuadras (m = {len(cuadras)}):")
    for i, (x, y) in enumerate(cuadras):
        print(f"  C{i + 1:<3} (x = {x:>5.1f}, y = {y:>5.1f})")
    print(f"\nCandidatas (n = {len(candidatas)}):")
    for j, (x, y, costo) in enumerate(candidatas):
        print(f"  A{j + 1:<3} (x = {x:>5.1f}, y = {y:>5.1f})  costo = {fmt_costo(costo)}")
    print(f"\nRadio de cobertura R = {radio}")


def mostrar_cobertura(candidatas, detalle):
    print("\n" + "=" * 64)
    print(" PROCESO: cobertura de cada candidata")
    print("=" * 64)
    for j, lista in enumerate(detalle):
        print(f"  A{j + 1:<3} cubre {len(lista)} cuadra(s): {fmt_lista(lista)}")


def mostrar_resultado(titulo, res, m, candidatas, detalle, tiempo=None):
    print("\n" + "=" * 64)
    print(f" RESULTADO: {titulo}")
    print("=" * 64)
    cubiertas = set()
    for j in res["antenas"]:
        x, y, costo = candidatas[j]
        cubiertas.update(detalle[j])
        print(f"  Antena A{j + 1:<3} en ({x:.1f}, {y:.1f})  costo {fmt_costo(costo)}"
              f"  cubre: {fmt_lista(detalle[j])}")
    porcentaje = 100 * len(cubiertas) / m
    print(f"\n  Antenas instaladas : {len(res['antenas'])}")
    print(f"  Cobertura          : {len(cubiertas)}/{m} cuadras ({porcentaje:.1f} %)")
    print(f"  Costo total        : {fmt_costo(res['costo'])}")
    if tiempo is not None:
        print(f"  Tiempo de ejecución: {tiempo:.4f} s")


def ejecutar(cuadras, candidatas, radio):
    """Flujo completo: entrada -> cobertura -> verificación -> DP -> Greedy."""
    m = len(cuadras)
    costos = [c[2] for c in candidatas]

    mostrar_entrada(cuadras, candidatas, radio)

    masks, detalle = calcular_cobertura(cuadras, candidatas, radio)
    mostrar_cobertura(candidatas, detalle)

    sin_cobertura = cuadras_sin_cobertura(masks, m)
    if sin_cobertura:
        print("\n" + "=" * 64)
        print(" VALIDACIÓN")
        print("=" * 64)
        print(f"  Cuadras que ninguna candidata alcanza: {fmt_lista(sin_cobertura)}")
        print("  No existe solución completa.")
        return

    print("\n  Verificación: todas las cuadras tienen al menos una candidata. OK")
    print(f"  Ejecutando programación dinámica sobre 2^{m} = {2 ** m:,} estados...")

    inicio = time.perf_counter()
    res_dp = resolver_dp(masks, costos, m)
    t_dp = time.perf_counter() - inicio
    print(f"  Estados alcanzados: {res_dp['estados']:,} de {res_dp['total_estados']:,}"
          f" ({100 * res_dp['estados'] / res_dp['total_estados']:.2f} %)")

    mostrar_resultado("PROGRAMACIÓN DINÁMICA (óptimo)", res_dp, m, candidatas, detalle, t_dp)

    inicio = time.perf_counter()
    res_gr = resolver_greedy(masks, costos, m)
    t_gr = time.perf_counter() - inicio
    mostrar_resultado("GREEDY (solo para comparar)", res_gr, m, candidatas, detalle, t_gr)

    print("\n" + "=" * 64)
    print(" COMPARACIÓN")
    print("=" * 64)
    diferencia = res_gr["costo"] - res_dp["costo"]
    print(f"  Costo PD     : {fmt_costo(res_dp['costo'])}")
    print(f"  Costo Greedy : {fmt_costo(res_gr['costo'])}")
    if diferencia > 1e-9:
        print(f"  Greedy cuesta {fmt_costo(diferencia)} más que el óptimo "
              f"({100 * diferencia / res_dp['costo']:.1f} % más).")
    else:
        print("  En este caso Greedy encontró también el costo óptimo.")


# --------------------------------------------------------------------------
# 5. MENÚ
# --------------------------------------------------------------------------
def main():
    while True:
        print("-" * 64)
        print("  OPTIMIZADOR DE POSICIONAMIENTO DE ANTENAS DE INTERNET")
        print("-" * 64)
        print("  1. Ingresar datos manualmente") 
        print("  2. Ejecutar demostración (16 cuadras, 30 candidatas)")
        print("  3. Caso sin solución")
        print("  0. Salir")
        opcion = input("Elija una opción: ").strip()

        if opcion == "1":
            datos = leer_manual()
            if datos:
                ejecutar(*datos)
        elif opcion == "2":
            ejecutar(*generar_demo())
        elif opcion == "3":
            ejecutar(*generar_sin_solucion())
        elif opcion == "0":
            print("Hasta luego.")
            break
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main() 

