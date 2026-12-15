# CitoNauta: Explorando la Biomedicina

CitoNauta es una plataforma educativa abierta para explorar ciencias básicas, biología, medicina, ingeniería biomédica y sus dimensiones éticas y sociales.

> Explorar la vida desde dentro, con los ojos del conocimiento.

## Aplicación local

En Windows abre **Iniciar CitoNauta.cmd**. También puedes ejecutar `python app.py` con Python 3.12 desde la raíz del proyecto. La aplicación usa la biblioteca estándar de Python y SQLite.

- Abre [CitoNauta](http://127.0.0.1:8765/), el [atlas](http://127.0.0.1:8765/#atlas) o [Mis misiones](http://127.0.0.1:8765/misiones/).
- En **Mis misiones**, busca una asignatura o filtra por **Con simulador**. En cada explicación puedes abrir su misión y repetir una etapa tantas veces como quieras.
- El servidor personal guarda los intentos y las etapas superadas en `~/.citonauta/progreso.sqlite3`. Los navegadores conectados a esa instancia comparten el progreso. Para usar otro perfil, inicia el servidor con `--database ruta/a/otro.sqlite3`.
- Cierra el servidor con **Ctrl + C**. Al volver a abrirlo, continúa desde la primera etapa pendiente.
- La vista de lectura en GitHub Pages conserva el atlas. Las misiones, la corrección del servidor y el registro de progreso requieren la aplicación local. Las ilustraciones externas y MathJax pueden requerir Internet.

Cada clase corresponde a un apartado explicativo. El motor construye cuatro etapas con sus textos y los casos, conceptos y errores de su unidad. La selección de material complementario se basa en palabras compartidas, así que a veces repasa un concepto de otro apartado de la misma unidad. Hay una quinta etapa de simulación en 13 clases seleccionadas. La puntuación registra práctica y carece de valor acreditativo.

## Laboratorio visual con Python

Las 617 unidades tienen un **Laboratorio** al principio de la lección. Cada apartado tiene un botón **Mapa de ideas** que lleva a su columna. Los datos se procesan en el servidor local con la biblioteca estándar de Python.

- **Simular** aparece en 401 unidades. Hay 91 modelos distintos y 450 gráficas asignadas. Usa el primer control para cambiar un parámetro. **Fijar referencia** conserva el valor actual para compararlo con la siguiente curva. **Recorrer** barre el rango automáticamente. Toca la gráfica o usa el segundo control para consultar un punto.
- **Mapa de ideas** muestra hasta ocho términos del glosario presentes en títulos y párrafos. Cada celda cuenta coincidencias literales de la expresión completa, sin distinguir mayúsculas. Pulsa una celda para ver la definición y el contexto. Una expresión puede estar representada de otra forma en el texto. El recuento no establece relaciones causales ni mide la importancia académica.
- **Casos** permite recorrer las situaciones, los razonamientos y las conclusiones de 2.069 ejemplos. Las etapas disponibles dependen del material de la unidad.
- **Python y descargas** y **Reproducir el mapa con Python** permiten guardar un programa autónomo, un SVG o una tabla CSV. Al ejecutar el programa con Python 3.12 en una carpeta escribible, se generan un SVG y un CSV en esa carpeta. Repetirlo con el mismo nombre de salida reemplaza los archivos anteriores. Los programas de los mapas usan los recuentos exportados.

Prueba [las escalas en Biofísica](http://127.0.0.1:8765/ciencias-basicas/biofisica/unidades/unidad-01.html#laboratorio) o [el mapa de Ética](http://127.0.0.1:8765/gestion-etica-comunicacion/etica-responsabilidad-social/unidades/unidad-01.html#laboratorio). En **Mis misiones**, el filtro **Con gráfica Python** abre directamente el laboratorio. El filtro **Con simulador de misión** mantiene las 13 clases con un objetivo puntuable. Las exploraciones son libres y no alteran las puntuaciones.

Los modelos ilustran relaciones matemáticas con datos sintéticos. Sus límites se detallan en **Comprobar mi predicción**. Una misma curva puede utilizarse como ejemplo en varias asignaturas. Las 216 unidades restantes se centran en mapas y casos. Las gráficas no son instrumentos clínicos ni simulaciones validadas para tomar decisiones profesionales.

La correspondencia entre unidades y curvas está en [units.json](local_app/units.json), las preguntas y los parámetros en [plots.json](local_app/plots.json) y las funciones matemáticas en [curves.py](local_app/curves.py). Tras editar los modelos hay que reiniciar el servidor.

## Estado del catálogo

- 94 asignaturas en cuatro áreas académicas.
- 94 con material lectivo y actividades disponibles.
- 0 conservan marcadores de plantilla conocidos en las 617 unidades examinadas.
- 617 tests de unidad de 15 preguntas y 94 finales de 50 para práctica formativa.
- 5 registros de afirmaciones superan las comprobaciones documentales dentro de su alcance. El informe científico conserva 1.677 hallazgos en 20 registros.
- 0 con registro completo de afirmaciones y localizadores.
- 0 con revisión IA validada para un alcance científico.
- Ninguna asignatura tiene estado editorial `complete`.

Una página navegable o un workflow verde demuestra integridad técnica, no validez científica. Las asignaturas permanecen en `review` hasta que sus afirmaciones estén trazadas y exista una revisión documentada adecuada al alcance. La revisión documental y los controles reproducibles no requieren un modelo de lenguaje; tampoco acreditan una revisión humana que no se haya realizado.

## Recorrido de estudio

Explora una de las ocho familias de la portada o abre el buscador con **Ctrl + K** o **⌘ + K**. Busca una asignatura o una unidad por su nombre. Las etiquetas de la célula abren una ficha sin mover la página. El atlas ofrece seis escenarios y 23 puntos que enlazan con 54 asignaturas. El mapa curricular permite consultar los fundamentos recomendados y las asignaturas siguientes.

Usa **Guardar** en un curso o una unidad para añadir un enlace a **Guardados**. Los enlaces se conservan en este navegador hasta que los quites o elimines los datos del sitio. La visita a una página no registra dominio ni calificación.

En cada unidad, intenta resolver **Antes de empezar** y abre la explicación. Los enlaces del mapa de contenidos llevan a cada idea. **Paso a paso** divide los párrafos largos en fragmentos y permite tocar los términos subrayados para consultar el glosario. **Reto rápido** combina términos del apartado con una pregunta de la unidad seleccionada por coincidencia de vocabulario.

**Modo reto** ofrece cuatro actividades. Puedes adivinar conceptos, resolver casos, detectar errores y comparar una respuesta abierta con el razonamiento de la lección. Al cerrar una ronda puedes volver a practicar las tarjetas que marcaste para repasar, las que fallaste y aquellas en las que usaste una pista de vocabulario. Las notas se descartan al cambiar de tarjeta. El texto y las respuestas desplegables siguen disponibles sin JavaScript.

Los [bancos de práctica](evaluaciones/index.html) separan el reconocimiento de términos de las preguntas abiertas. El [informe de cobertura](docs/learning-content-audit-2026-12-15.md) describe la selección por objetivos, las limitaciones de los bancos y la revisión pendiente.

## Fuentes del sitio

El contenido se genera de forma reproducible a partir de:

- `data/courses/`, fuente académica canónica para las asignaturas migradas;
- `data/citonauta_curriculum.json`;
- `data/course_outlines.json`;
- `data/catalog_statuses.json`;
- `data/subjects/`;
- `data/generated_courses/`;
- `data/generated_units/`;
- paquetes especializados bajo `data/course_redevelopment/`.

Cuando existe `data/courses/<course_id>/course.json`, esa carpeta tiene prioridad
sobre los archivos heredados. El HTML público y `data/generated_*` son salidas o
espejos de compatibilidad y no deben mantenerse como fuentes académicas
independientes. Consulte [el modelo académico canónico](docs/academic-content-model.md).

Las preguntas iniciales de cada asignatura y los contraejemplos complementarios están en [data/study_prompts.json](data/study_prompts.json). A partir de la segunda unidad se selecciona una pregunta del propio material junto con su respuesta. La selección prioriza situaciones y preguntas que puedan entenderse por separado. Los enlaces y las tarjetas reutilizan la lección publicada. La asociación de una pregunta a un apartado es aproximada.

## Modelo de aprendizaje

CitoNauta organiza prerrequisitos, conceptos, actividades, evidencias y criterios de dominio sin imponer una duración universal. Cada persona avanza según su base previa, profundidad requerida y resultados demostrados.

La portada ofrece ocho familias y 18 rutas temáticas que conectan las 94 asignaturas. `data/tracks.json` alimenta las entradas de portada, sus rutas y los filtros del catálogo. Las familias amplían la navegación y se solapan con los cuatro bloques académicos de origen. Consulte la [revisión curricular de las rutas](docs/biomedical-pathways-2026-10-05.md).

El material es educativo. No sustituye programas oficiales, supervisión competente, revisión profesional ni certificación.

## Instalación y desarrollo

Requiere Python 3.12 y Node.js 22 (para comprobar la sintaxis JavaScript). La generación utiliza la biblioteca estándar de Python; pytest es una dependencia exclusiva de pruebas.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python app.py
```

Abra `http://127.0.0.1:8765/`. En Windows active el entorno con `.venv\Scripts\Activate.ps1`.

Para comprobar de forma opcional la lectura y los retos en todas las páginas de unidad, ejecute lo siguiente en un entorno con Chrome y Playwright para Python.

```bash
python scripts/check_study_browser.py --channel chrome
python scripts/check_missions_browser.py
python scripts/check_laboratory_browser.py
```

La primera prueba revisa las lecciones y acepta el Chromium de Playwright si omites `--channel chrome`. La segunda inicia el servidor local con una base temporal, comprueba los 23 puntos del atlas y los simuladores en Chrome y recorre una misión en dos tamaños de pantalla. La tercera recorre todas las unidades con la aplicación ya iniciada en el puerto 8765. Acepta los argumentos `--port` y `--width`.

## Generación y validación

Edite las fuentes canónicas, publique sus espejos y regenere las páginas:

```bash
python scripts/publish_courses.py --all
python scripts/sync_catalog_statuses.py
python scripts/generate_site.py --force --with-units
python scripts/enrich_authored_unit_pages.py
node scripts/audit_learning_content.cjs
python scripts/run_quality.py
```

En PowerShell puedes usar `$env:PYTHONUTF8 = "1"` para leer los textos y símbolos matemáticos de las pruebas. Git conserva los finales de línea LF de las unidades para reproducir sus huellas SHA-256.

La suite ejecuta todos los validadores, unittest, pytest, auditorías, comprobaciones de JavaScript y dos generaciones consecutivas. Guarda logs y un resumen JSON; acepta `--report-dir` para elegir su ubicación. Comprueba enlaces, recursos y anclas, además de la coherencia de las salidas versionadas. No promueve automáticamente una asignatura a `complete`.

La auditoría científica adicional incluye los registros canónicos migrados y detalla los campos o localizadores que faltan:

```bash
python scripts/audit_scientific_traceability.py --strict
```

Esta comprobación de finalización científica todavía detecta brechas. El resultado técnico de CI no sustituye ese control ni acredita la corrección o cobertura de todas las afirmaciones. Los informes de contenido genérico y trazabilidad forman parte de los artefactos de CI.

## Publicación

El sitio es estático y se publica en [GitHub Pages](https://jennerfeijoo.github.io/biomedicina/). El HTML generado, el sitemap y los recursos se versionan junto con las fuentes. El workflow `CitoNauta Quality Gates` ejecuta la misma suite en pull requests y en `main`; integre únicamente cambios técnicos sin regresiones. No se requieren procesos residentes ni APIs privadas para servir las páginas.

## Estructura

| Área | Directorio |
|---|---|
| Ciencias Básicas | `/ciencias-basicas/` |
| Biológicas y Médicas | `/biologicas-medicas/` |
| Ingeniería Biomédica Aplicada | `/ingenieria-biomedica/` |
| Gestión, Ética y Comunicación | `/gestion-etica-comunicacion/` |
| Investigación y Divulgación | `/index.html#investigacion` |
| Evaluaciones | `/evaluaciones/` |

## Contribuciones

Las contribuciones deben:

- usar fuentes verificables y registrar su procedencia;
- distinguir observación, asociación, predicción, causalidad y utilidad;
- conservar datos, código, parámetros y versiones cuando corresponda;
- evitar texto genérico y referencias decorativas;
- mantener `review` hasta una revisión documentada adecuada al alcance; no atribuir aprobación humana o clínica a pruebas automatizadas.

## Tecnologías

- HTML5 y CSS propio;
- JavaScript progresivo;
- Python para generación y auditoría;
- GitHub Actions para controles reproducibles;
- GitHub Pages para publicación.

## Licencia

El contenido original del proyecto se distribuye bajo Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0). Los materiales de terceros conservan sus propias condiciones y no quedan relicenciados por su inclusión como referencia.
