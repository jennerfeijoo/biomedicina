"""Curvas didácticas. x es la abscisa y p el parámetro del control."""
import math


def surface(x, p):
    """Superficie disponible al cambiar de escala."""
    return 3 / (p * x)


def thermal(x, p):
    """Dos estados en equilibrio."""
    return math.exp(-x / (0.01380649 * p))


def diffusion(x, p):
    """Tiempo de difusión en una dimensión."""
    return x**2 / (2 * p)


def barrier(x, p):
    """Flujo a través de una barrera."""
    return p * x


def attenuation(x, p):
    """Atenuación de un haz ideal."""
    return 100 * math.exp(-p * x)


def peaks(x, p):
    """Separación de dos picos."""
    return sum(math.exp(-0.5 * (x - c)**2) for c in (-p/2, p/2))


def relax(x, p):
    """Relajación exponencial."""
    return 100 * math.exp(-x / p)


def charge(x, p):
    """Respuesta a un cambio brusco."""
    return 100 * (1 - math.exp(-x / p))


def half(x, p):
    """Pérdida de primer orden."""
    return 100 * 2**(-x / p)


def balance(x, p):
    """Balance de entradas y salidas."""
    return 50 + (p - 5) * x


def saturation(x, p):
    """Una respuesta con techo."""
    return 100 * x / (p + x)


def spring(x, p):
    """Muelle elástico ideal."""
    return p * x / 100


def stress(x, p):
    """Elasticidad lineal."""
    return p * x / 100


def lever(x, p):
    """Momento respecto a un eje."""
    return p * x


def motion(x, p):
    """Movimiento con aceleración constante."""
    return 2*x + 0.5*p*x*x


def energy(x, p):
    """Energía asociada al movimiento."""
    return 0.5 * p * x**2


def flow(x, p):
    """El efecto del radio en el caudal."""
    return x**4 / p


def oscillation(x, p):
    """Oscilación amortiguada."""
    return math.exp(-p*x) * math.cos(2*math.pi*x)


def temperature(x, p):
    """Intercambio térmico ideal."""
    return p + (50-p)*math.exp(-x/6)


def resistance(x, p):
    """Relación entre corriente y tensión."""
    return 1000 * x / p


def field(x, p):
    """Campo de una fuente puntual."""
    return p / x**2


def wave(x, p):
    """Frecuencia y periodo."""
    return math.sin(2*math.pi*p*x)


def filter(x, p):
    """Filtro paso bajo de primer orden."""
    return 1 / math.sqrt(1 + (x/p)**2)


def sample(x, p):
    """Muestreo de una onda de 4 Hz."""
    return math.sin(8*math.pi*x)


def quantize(x, p):
    """Digitalización por niveles."""
    return math.floor(x*(2**p-1)+0.5)/(2**p-1)


def amplify(x, p):
    """Amplificación y recorte."""
    return max(-5, min(5, p*x))


def rectify(x, p):
    """Rectificación de media onda."""
    return max(0, 2 * math.sin(2*math.pi*x) - p)


def line(x, p):
    """Recta de calibración."""
    return 1 + p*x


def intersect(x, p):
    """Dos restricciones lineales."""
    return 2*x + 1 - (p-x)


def projection(x, p):
    """Proyección sobre un eje."""
    return p * math.cos(math.radians(x))


def matrix(x, p):
    """Una circunferencia transformada."""
    return math.hypot(p*math.cos(math.radians(x)), math.sin(math.radians(x)))


def mode(x, p):
    """Evolución de un modo propio."""
    return p**int(x)


def least(x, p):
    """El mínimo del error cuadrático."""
    return sum((x*i-y)**2 for i, y in enumerate((2, 4, p), 1))


def bowl(x, p):
    """Cortes de una superficie."""
    return (x-p)**2 + p**2


def slope(x, p):
    """De la secante a la tangente."""
    return ((x+p)**2 - x**2) / p


def integral(x, p):
    """Acumulación por rectángulos."""
    return sum((x*i/p)**2 * x/p for i in range(p))


def taylor(x, p):
    """Aproximación local de la exponencial."""
    return abs(math.exp(x)-sum(x**i/math.factorial(i) for i in range(p+1)))


def euler(x, p):
    """Avance numérico paso a paso."""
    return (1 - 1/p)**round(x*p)


def noise(x, p):
    """Ruido y promedio."""
    return p/math.sqrt(x)


def interval(x, p):
    """Precisión de una media."""
    return 1.96*p/math.sqrt(x)


def binomial(x, p):
    """Probabilidad de contar eventos."""
    return 100*math.comb(12,int(x))*(p/100)**x*(1-p/100)**(12-x)


def mean(x, p):
    """Un dato extremo y la media."""
    return (10*p+x)/(p+1)


def variance(x, p):
    """PCA en dos dimensiones."""
    return 2*math.cos(math.radians(x))**2 + p*math.sin(math.radians(x))**2


def distance(x, p):
    """Cuando una variable domina la distancia."""
    return math.hypot(x, 2*p)


def precision(x, p):
    """Falsas alarmas y precisión."""
    return 100*x/(x+p)


def bayes(x, p):
    """El efecto de la frecuencia de partida."""
    return 100*0.9*x/(0.9*x+(p/100)*(100-x))


def gradient(x, p):
    """Respuesta logística."""
    return 100/(1+math.exp(-p*x))


def threshold(x, p):
    """El precio de cambiar el umbral."""
    return 25 * (2 + math.erf(x/math.sqrt(2)) - math.erf((x-p)/math.sqrt(2)))


def missing(x, p):
    """Sesgo por respuestas ausentes."""
    return 70*(1-x/100)+p*x/100


def gap(x, p):
    """Una media puede ocultar diferencias."""
    return 90*(1-x/100)+p*x/100


def cost(x, p):
    """Repartir un coste fijo."""
    return 5 + p/x


def queue(x, p):
    """Acumulación de tareas."""
    return max(0,20+(10-p)*x)


def availability(x, p):
    """Disponibilidad y tiempo de parada."""
    return 100*x/(x+p)


def work(x, p):
    """Cómo crece el trabajo."""
    return x**p


def search(x, p):
    """Búsqueda en un conjunto ordenado."""
    return math.ceil(math.log2(math.ceil(x/p)+1))


def speed(x, p):
    """Límite del paralelismo."""
    return 1 / ((1-p/100) + p/(100*x))


def storage(x, p):
    """Espacio para almacenar registros."""
    return p*x/1000


def transfer(x, p):
    """Tiempo de transferencia."""
    return 8*x/p


def retry(x, p):
    """Entrega con intentos independientes."""
    return 100*(1-(p/100)**x)


def agreement(x, p):
    """Errores que se acumulan en una cadena."""
    return 100*(p/100)**x


def pixel(x, p):
    """Distancia a partir de píxeles."""
    return x*p


def gamma(x, p):
    """Curva de transformación de intensidad."""
    return x**p


def blur(x, p):
    """Respuesta a un punto."""
    return math.exp(-0.5*(x/p)**2)/(p*math.sqrt(2*math.pi))


def overlap(x, p):
    """Coincidencia entre dos máscaras."""
    return 100*max(0,1-x/p)


def contrast(x, p):
    """Promedios y señal frente al ruido."""
    return p*math.sqrt(x)


def moving(x, p):
    """Media móvil ante un salto."""
    return min(1, max(0, (x-9)/p))


def harmonic(x, p):
    """Una señal con dos frecuencias."""
    return math.sin(2*math.pi*x) + p*math.sin(6*math.pi*x)


def grid(x, p):
    """Coste de refinar la malla."""
    return x**p


def uncertainty(x, p):
    """Propagación de un error de longitud."""
    return x**3*((1+p/100)**3-1)


def similarity(x, p):
    """Coincidencia entre conjuntos."""
    return 100*x/(10+p-x)


def vocabulary(x, p):
    """Peso de una palabra en un corpus."""
    return math.log(p/x)


def exposure(x, p):
    """Reparto de una cantidad fija."""
    return p/x


def oscillator(x, p):
    """Frecuencia natural de un muelle."""
    return math.sqrt(p/x)/(2*math.pi)


def bound(x, p):
    """Incertidumbre de redondeo."""
    return abs(round(x*math.sqrt(2),p)-x*math.sqrt(2))


def trade(x, p):
    """Dos criterios en conflicto."""
    return (p*x + (100-p)*(100-x))/100


def risk(x, p):
    """Escala relativa y diferencia absoluta."""
    return x*(p/100-1)


def phase(x, p):
    """Un cambio de fase."""
    return math.sin(2*math.pi*x+math.radians(p))


def roots(x, p):
    """Acotar una raíz por bisección."""
    return p/(2**int(x))


def acidity(x, p):
    """Escala logarítmica ideal."""
    return -math.log10(p*10**(-x))


def genetics(x, p):
    """Probabilidades de combinaciones."""
    return x*p/100


def induction(x, p):
    """Cambio de flujo e inducción."""
    return -2*math.pi*p*math.cos(2*math.pi*p*x)


def interference(x, p):
    """Suma de dos ondas coherentes."""
    return 1 + p*p + 2*p*math.cos(math.radians(x))


def wear(x, p):
    """Pérdida acumulada por desgaste."""
    return x*p


def logic(x, p):
    """Conversión de una señal a dos estados."""
    return int(x >= p)


def inventory(x, p):
    """Unidades pendientes y tiempo de entrega."""
    return p*x


def process(x, p):
    """Una etapa en serie y otra paralela."""
    return 2 + p/x


def readability(x, p):
    """Efecto de añadir una frase extensa."""
    return (12*x+p)/(x+1)


def talk(x, p):
    """Presupuesto de una presentación."""
    return p*x


def contrast_ratio(x, p):
    """Contraste entre texto y fondo."""
    return (p/100+0.05)/(x/100+0.05)


def schedule(x, p):
    """Un recurso compartido."""
    return 100*x*p/60


def merge(x, p):
    """Destilación de un mensaje."""
    return p*x
