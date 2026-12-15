# Atlas interactivo UX01

Seis escenarios con puntos numerados y conexiones a asignaturas existentes. Los esquemas SVG son educativos y no están a escala. Se conserva la imagen celular original. `data/home-atlas.json` registra escenarios, posiciones y asignaturas; actualizar también la sección estática correspondiente en `index.html` si se cambia la configuración. Validar enlaces, teclado, contraste, posiciones y diseño móvil antes de integrar.

## Interacción sin saltos

Con JavaScript, los puntos y selectores actualizan un único panel junto a la imagen (debajo en móvil), cancelando la navegación por fragmento. Los puntos de la célula de portada abren un panel dentro de la propia cabecera. Los enlaces originales conservan la navegación de reserva sin JavaScript y permiten abrir fragmentos directamente. Ejecutar `node tests/home_atlas_interaction.cjs` y las pruebas Python. La prueba Node verifica estado y cancelación del salto, no el renderizado real.
