# Diario de búsqueda

Registro real de las consultas hechas el **26/11/2026** por encargo del equipo. Cada documento descargado tiene su `.meta.json` en `data/raw/web/` con URL final, código HTTP, fecha UTC de consulta y SHA-256. Los IDs coinciden con `research/FUENTES.csv`.

| # | Fecha | Consulta / acción exacta | Fuente encontrada (ID) | Relevancia | Limitaciones | Decisión |
|---|---|---|---|---|---|---|
| 1 | 26/11/2026 | Descarga de las 11 URL del anexo A del encargo | L01, L02, L03, L04, N01-N04, T01-T03 | Base normativa y técnica | Las fichas AENOR son comerciales: no dan el texto de la norma | Usarlas solo para edición, fecha y estado |
| 2 | 26/11/2026 | Lectura del RD 742/2013 consolidado: arts. 1-16, anexos I-V | L01_RD742_2013_con | Umbrales de calidad del agua (anexo I), controles (art. 11, anexo III), cierre (art. 12.3) | Consolidación informativa sin valor jurídico (lo dice el propio BOE) | Matriz normativa por requisito |
| 3 | 26/11/2026 | Comprobar la «modificación 06/11/2026»: búsqueda de «742/2013» en el RD 952/2026 y análisis BOE | L02_RD952_2026, L01b_RD742_analisis | El RD 952/2026 deroga **solo** la disposición adicional 3ª del RD 742/2013, con efectos 07/11/2026 | — | No hay derogación total; registrado como NO_APLICABLE_MOTIVADO |
| 4 | 26/11/2026 | Entrada en vigor del RD 952/2026 | L02_RD952_2026 (disp. final 3ª) | Vigencia general 01/07/2027, salvo letra h) de la derogatoria | — | Estado CONDICIONADO |
| 5 | 26/11/2026 | Enlace al DOG desde la ficha de Transparencia del Decreto 119/2019; descarga del texto en castellano | L03_D119_2019_ficha → L03b_D119_2019_DOG_es | Ámbito (art. 3), tratamiento (art. 12), control (art. 13), socorristas (art. 15), toboganes (art. 16.4), incidencias (art. 17) | No localizamos modificaciones posteriores; no hemos consultado una versión consolidada | Marcado «pendiente de confirmar versión vigente» |
| 6 | 26/11/2026 | RD 487/2022: ámbito y anexo I; página de análisis para la modificación | L04, L04b | Anexo I.7 (agua ≥ 24 ºC con aerosolización, vasos con dispositivos de juego). Modificado por RD 614/2024 (y RD 3/2023, art. 11) | No simulamos biología | CONDICIONADO |
| 7 | 26/11/2026 | Fichas AENOR de EN 1069-1:2026, DIN EN 1069-2:2026-09, UNE-EN 15288-1:2019+A1:2025, UNE-EN 13451-3:2023+A1:2026 | N01-N04 | Fechas de edición 2026-07-29, 2026-09-01, 2025-03-26, 2026-01-21; estado «En vigor» | Texto no accesible; AENOR prohíbe usar contenidos de normas en sistemas de IA | NORMA_NO_ACCESIBLE; ningún umbral atribuido |
| 8 | 26/11/2026 | WebSearch «UNE-EN 1069-1 toboganes acuáticos AENOR tienda norma» | Resultados de terceros (AFNOR, BSI, standards.ie, en-standard.eu) | Existe UNE-EN 1069-1:2017(+A1:2020); EN 1069-1:2026 sustituye a EN 1069-1:2017+A1:2019 | **No** encontramos una UNE-EN 1069-1:2026 en fuente primaria | No la llamamos «UNE-EN 1069-1:2026» |
| 9 | 26/11/2026 | WebSearch «tienda.aenor.com UNE-EN 15288-2 …» | Revendedores (en-standard.eu, technickenormy.cz) | UNE-EN 15288-2:2019 según revendedores | Sin confirmación en AENOR | Edición «no verificada» |
| 10 | 26/11/2026 | WebSearch «water slide technical data "water flow" l/s OR m3/h …» | E03 WhiteWater Water Slide Guide 301; E04-E07 AQUARENA | Caudales y alturas por tipo de tobogán | Polin (E01, E02): tiempo de espera agotado | Usar WhiteWater y AQUARENA; Polin queda NO_ACCESIBLE |
| 11 | 26/11/2026 | Verificación visual (render de página) de las tablas de WhiteWater págs. PDF 28-30 | E03 | La extracción de texto desordenaba columnas; la imagen confirma AquaTube 25 l/s-11 m, Speed Slide 19 l/s-18 m, Pool Sider 50 l/s-6 m | — | Datos clase A con página |
| 12 | 26/11/2026 | WebSearch «Lowara e-NSC technical catalogue pdf hydraulic performance table 50 Hz» | B02 (xylem.com, 2015, Rev. C); B01 (404) | Tabla de prestaciones 4 polos (pág. 43) y curvas (págs. 104, 108, 109) | Edición 2015; existe una Rev. J 05/2024 que no pudimos descargar (404) | Usar Rev. C y anotar que puede haber valores actualizados |
| 13 | 26/11/2026 | Extracción de la tabla con coordenadas (scripts/extract_lowara_tables.py) | B02 | La extracción simple desplazaba columnas (lo detectamos al comparar con la curva pág. 109) | — | Mapeo por borde derecho de columna + test de contraste |
| 14 | 26/11/2026 | EUR-Lex 2019/1781 (HTML y PDF) | R01 (HTTP 202, contenido vacío) | Rendimiento mínimo IE3 | EUR-Lex devolvió un desafío anti-bot | Usar la copia del DOUE alojada en BOE (R01_UE_2019_1781_DOUE): cuadro 2, 30 kW 4 polos 93,6 % |
| 15 | 26/11/2026 | API Eurostat nrg_pc_205 (ES, sin IVA, bandas 500-1999 y 20-499 MWh) | R02, R02b | 2026-S1: 0,1336 y 0,1631 €/kWh | Precio medio, no tarifa del parque | Banda 20-499 MWh: el consumo de la zona modelada (~26 MWh por temporada, S00 × 92 días) cae dentro; el parque completo consumiría más |
| 16 | 26/11/2026 | INE, Estadística sobre el suministro y saneamiento del agua 2024 | R03 | Coste unitario Galicia 1,29 €/m³ | El INE advierte que no es una tarifa | Orden de magnitud para el coste del agua |
| 17 | 26/11/2026 | Manual EPANET 2.2 en español: tablas de rugosidad y pérdidas menores, emisores, modelo de demanda | T02 | Tabla 3.2 (plástico ε = 0,005 pies·10⁻³), tabla 3.3 (K), emisores (descarga a la atmósfera) | — | Datos A para rugosidad nueva y K |

## Búsquedas propuestas y no realizadas (pendientes)
- Ficha técnica de un fabricante que publique la presión necesaria en la tobera de alimentación de un tobogán (hoy hipótesis C de 1,5 m).
- Datos de campo de un parque (caudales medidos, consumos eléctricos) con licencia de uso: no hemos encontrado ninguno abierto.
- Rev. J (2024) del catálogo e-NSC y precio de mercado de las bombas y del variador (hoy CAPEX hipotético).
- Versión consolidada del Decreto 119/2019 y posibles modificaciones posteriores en el DOG.
