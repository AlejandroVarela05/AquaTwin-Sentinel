# Informe normativo (a 26 de noviembre de 2026)

> Prototipo académico de una instalación **ficticia** en Galicia. Este informe no es un dictamen jurídico ni acredita el cumplimiento de ninguna norma. Distingue lo que hemos **leído en la fuente oficial**, lo que solo sabemos que **existe** y lo que queda **fuera del alcance**. La matriz completa (33 requisitos) está en `legal/MATRIZ_NORMATIVA.csv`.

## 1. Método
1. Descargamos cada fuente oficial y guardamos URL, fecha real de consulta y SHA-256 (`research/FUENTES.csv`).
2. Leímos los artículos y anexos pertinentes y escribimos una fila por **requisito concreto**, con su estado: `APLICABLE_VERIFICADO`, `APLICABLE_NO_VERIFICADO`, `CONDICIONADO`, `NO_APLICABLE_MOTIVADO`, `NORMA_NO_ACCESIBLE`, `FUERA_DEL_ALCANCE`, `REQUIERE_INSPECCION_REAL`.
3. «Verificado» significa que el texto existe y dice lo que citamos y, cuando hay prueba, que nuestro módulo reproduce el umbral. **Nunca** significa que una instalación real cumpla.

## 2. Hallazgos principales

**RD 742/2013 (criterios técnico-sanitarios de las piscinas).** Sigue vigente. El texto consolidado del BOE indica «última actualización publicada el 06/11/2026». Comprobamos en el análisis del BOE y en el propio RD 952/2026 que esa actualización **solo deroga la disposición adicional tercera** (formación de personal), con efectos desde el 7/11/2026 (RD 952/2026, disposición derogatoria única, letra h). No hay derogación total. Un parque acuático es piscina de uso público **tipo 1** (art. 2.2.a) y el RD se le aplica (art. 3.1). Para el prototipo son relevantes: tratamiento antes del vaso (art. 6), control de rutina diario antes de abrir (art. 11.2.b y anexo III), cierre del vaso en las condiciones del anexo I (art. 12.3) y los valores del anexo I: **pH 7,2-8,0** (cierre < 6,0 o > 9,0), **cloro libre 0,5-2,0 mg/L** (cierre por ausencia o > 5 mg/L), **cloro combinado ≤ 0,6 mg/L** (cierre > 3), **turbidez ≤ 5 UNF** (cierre > 20), *E. coli* y *P. aeruginosa* 0 UFC/100 ml, *Legionella* < 100 UFC/L solo en vasos climatizados con aerosolización. Es una consolidación **informativa**: para fines jurídicos debe usarse la publicación oficial.

**RD 952/2026 (biocidas).** Publicado en el BOE nº 277 de 6/11/2026; entra en vigor el **1 de julio de 2027**, salvo la derogación citada, que produjo efectos al día siguiente de su publicación. Prevé que el certificado profesional de mantenimiento de piscinas habilite para aplicar biocidas TP 2 (art. 16 g). A la fecha del informe es **condicionado** en el tiempo y no afecta al modelo hidráulico.

**Decreto 119/2019 de Galicia.** Leído en el DOG nº 191 (8/10/2019). Se aplica a todas las piscinas de Galicia (art. 3.1). Relevantes: dosificación de desinfectante independiente por vaso y alimentación/evacuación propias (art. 12.4), calibración de los medidores de rutina (art. 13.4), socorristas según lámina (art. 15), toboganes en zona acotada respetando las normas técnicas (art. 16.4) e incidencias en diez días (art. 17). No hemos localizado modificaciones posteriores; queda pendiente confirmarlo en una versión consolidada.

**RD 487/2022 (legionelosis), modificado por RD 614/2024.** Aplicabilidad **condicionada**: el anexo I.7 incluye sistemas con agua ≥ 24 ºC y aerosolización, vasos con dispositivos de juego, cascadas… Un tobogán exterior en Galicia probablemente esté por debajo de 24 ºC, pero no lo sabemos: requiere medir temperatura y valorar aerosoles. No simulamos biología con un modelo de presión.

**Normas técnicas (EN/UNE).** Verificamos en la tienda de AENOR: EN 1069-1:2026 (edición 2026-07-29, en vigor, idiomas inglés y alemán, sustituye a EN 1069-1:2017+A1:2019), DIN EN 1069-2:2026-09 (adopción alemana; **no** acredita una edición UNE), UNE-EN 15288-1:2019+A1:2025 (2025-03-26) y UNE-EN 13451-3:2023+A1:2026 (2026-01-21). UNE-EN 15288-2:2019 solo aparece en revendedores. **No hemos verificado ningún requisito detallado**: requeriríamos acceso a las normas y revisión profesional. Además, AENOR prohíbe usar el contenido de sus normas en sistemas de IA. Por eso **ningún umbral del modelo** (caudal mínimo, velocidad máxima, presión) se atribuye a una norma: las ventanas de caudal vienen de fichas de fabricante o son hipótesis. No llamamos «UNE-EN 1069-1:2026» a algo que solo hemos visto como EN.

**Reglamento (UE) 2019/1781.** Lo usamos como dato técnico: mínimos IE3 de rendimiento de motor (93,6 % a 30 kW, 92,1 % a 15 kW, 4 polos).

**Ordenanzas y otras normas.** El municipio es ficticio: no inventamos ordenanzas. Electricidad (REBT), prevención de riesgos laborales, CTE/RITE (citados por el RD 742/2013 art. 5.1) y protección de datos tendrían que revisarse en un proyecto real; quedan fuera del alcance.

## 3. Consecuencias en el diseño del prototipo
- El dashboard y AquaBot muestran «cumple criterios del caso», nunca «apto», «aprobado» ni «homologado».
- El motor de decisión exige sensores esenciales fiables y recuerda que el control de rutina del agua (RD 742/2013, anexo III) es previo a cualquier apertura.
- El módulo de calidad del agua es de **alarmas** con los umbrales del anexo I, alimentado con datos **sintéticos**; no es una certificación sanitaria ni predice microbiología.
- La «ausencia» de cloro libre se interpreta como lectura < 0,1 mg/L: es una hipótesis nuestra (límite de detección), no texto de la norma.

## 4. Verificación profesional pendiente
Confirmar la clasificación de la instalación con la autoridad sanitaria, leer las normas EN/UNE, revisar el proyecto con técnico competente (CTE, RITE, REBT), evaluar Legionella con datos reales y tramitar la declaración responsable (Decreto 119/2019, art. 4).
