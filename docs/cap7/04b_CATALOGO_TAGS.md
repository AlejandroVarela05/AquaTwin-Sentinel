# Catálogo de tags (generado)

Este catálogo recoge todas las señales (tags) que el activo envía al gemelo y se genera automáticamente desde `config/catalogo_tags.yaml` (versión 1.0). Todos los tópicos MQTT cuelgan de la raíz `aquapark/galicia/zona-toboganes`. Cada señal se publica cada 2.0 s y, si pasan más de 3 periodos sin recibirla, el gemelo la considera obsoleta y deja de fiarse de ella. Los nombres siguen la norma ISA-5.1 (la primera letra indica la magnitud: F caudal, P presión, J potencia, A análisis) junto con el identificador del elemento del modelo EPANET. Los rangos y las precisiones (σ, la incertidumbre de cada instrumento, relativa y absoluta) son hipótesis de clase C, basadas en la clase de instrumento habitual y no en una ficha de fabricante concreta.

| Tag | Descripción | Tipo | Unidad | Rango | σ (rel · abs) | Elemento del modelo | Equipo (maqueta) | Tópico |
|---|---|---|---|---|---|---|---|---|
| FT-TOT | Caudal total impulsado (colector) | analogica | L/s | 0 – 160 | 0.005 · 0.1 | T-COL | COL-01 | `medidas/FT-TOT` |
| FT-A | Caudal al tobogán A (ramal A) | analogica | L/s | 0 – 60 | 0.005 · 0.1 | T-A2 | TBG-A | `medidas/FT-A` |
| FT-B | Caudal al tobogán B (ramal B) | analogica | L/s | 0 – 60 | 0.005 · 0.1 | T-B2 | TBG-B | `medidas/FT-B` |
| FT-C | Caudal al tobogán C (ramal C) | analogica | L/s | 0 – 100 | 0.005 · 0.1 | T-C2 | TBG-C | `medidas/FT-C` |
| PT-ASP | Presión en la aspiración común | analogica | m | -5 – 10 | 0.0 · 0.05 | J-ASP | COL-ASP | `medidas/PT-ASP` |
| PT-HDR | Presión en el colector de impulsión | analogica | m | 0 – 60 | 0.0 · 0.08 | J-HDR | COL-01 | `medidas/PT-HDR` |
| PT-A | Presión a pie de torre A | analogica | m | 0 – 60 | 0.0 · 0.08 | J-A1 | TBG-A | `medidas/PT-A` |
| PT-B | Presión a pie de torre B | analogica | m | 0 – 60 | 0.0 · 0.08 | J-B1 | TBG-B | `medidas/PT-B` |
| PT-C | Presión a pie de torre C | analogica | m | 0 – 60 | 0.0 · 0.08 | J-C1 | TBG-C | `medidas/PT-C` |
| JT-P1 | Potencia eléctrica absorbida por P1 | analogica | kW | 0 – 60 | 0.01 · 0.05 | P1 | P1 | `medidas/JT-P1` |
| JT-P2 | Potencia eléctrica absorbida por P2 | analogica | kW | 0 – 40 | 0.01 · 0.05 | P2 | P2 | `medidas/JT-P2` |
| AT-CL | Cloro libre residual en el vaso de recepción | analogica | mg/L | 0 – 10 | 0.0 · 0.02 | R0 | VASO-01 | `medidas/AT-CL` |
| AT-PH | pH en el vaso de recepción | analogica | - | 0 – 14 | 0.0 · 0.01 | R0 | VASO-01 | `medidas/AT-PH` |
| AT-TUR | Turbidez en el vaso de recepción | analogica | UNF | 0 – 50 | 0.0 · 0.02 | R0 | VASO-01 | `medidas/AT-TUR` |
| YS-P1 | P1 en marcha (realimentación del contactor) | digital | bool | 0 – 1 | — | P1 | P1 | `estados/YS-P1` |
| YS-P2 | P2 en marcha (realimentación del contactor) | digital | bool | 0 – 1 | — | P2 | P2 | `estados/YS-P2` |
| XA-P1 | Disparo de la protección del motor de P1 | digital | bool | 0 – 1 | — | P1 | P1 | `alarmas/XA-P1` |
| XA-P2 | Disparo de la protección del motor de P2 | digital | bool | 0 – 1 | — | P2 | P2 | `alarmas/XA-P2` |
| ZS-VA-A | Válvula de servicio del tobogán A abierta | digital | bool | 0 – 1 | — | VA-A | TBG-A | `estados/ZS-VA-A` |
| ZS-VA-B | Válvula de servicio del tobogán B abierta | digital | bool | 0 – 1 | — | VA-B | TBG-B | `estados/ZS-VA-B` |
| ZS-VA-C | Válvula de servicio del tobogán C abierta | digital | bool | 0 – 1 | — | VA-C | TBG-C | `estados/ZS-VA-C` |
| ZS-VS-A | Válvula de seccionamiento del ramal A abierta | digital | bool | 0 – 1 | — | VS-A | RAMAL-A | `estados/ZS-VS-A` |
| ZS-VS-B | Válvula de seccionamiento del ramal B abierta | digital | bool | 0 – 1 | — | VS-B | RAMAL-B | `estados/ZS-VS-B` |
| ZS-VS-C | Válvula de seccionamiento del ramal C abierta | digital | bool | 0 – 1 | — | VS-C | RAMAL-C | `estados/ZS-VS-C` |
| ZT-VE-A | Ajuste de la válvula de equilibrado A (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-A | RAMAL-A | `estados/ZT-VE-A` |
| ZT-VE-B | Ajuste de la válvula de equilibrado B (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-B | RAMAL-B | `estados/ZT-VE-B` |
| ZT-VE-C | Ajuste de la válvula de equilibrado C (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-C | RAMAL-C | `estados/ZT-VE-C` |
