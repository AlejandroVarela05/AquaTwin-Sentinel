# Estado del arte: cómo funciona el agua de un tobogán y qué alternativas hay

## 1. El circuito del agua de una zona de toboganes
Un tobogán no «consume» el agua que lleva: la **recircula**. Una bomba aspira del vaso de llegada (o de un depósito de compensación), la impulsa por una tubería a presión hasta la plataforma de salida y allí se vierte al canal. El agua baja por gravedad en lámina libre junto con el usuario y vuelve al vaso en uno o dos minutos. Las fichas que hemos leído hablan de «water volume» o «recommended flow rate» (p. ej. 90-120 m³/h para un bodyslide de AQUARENA, 25 l/s para un AquaTube de WhiteWater): es un **caudal de circulación**, no un gasto de agua.

El agua sí se pierde por **evaporación**, **arrastre** de los bañistas, **salpicaduras**, **lavado de filtros** (purgas) y **fugas**. Esas pérdidas las repone la red municipal. En nuestro caso base recirculamos 3.570 m³ al día y perdemos solo 11,85 m³ (S06): confundir ambas cosas inflaría el consumo unas 300 veces.

```
 red municipal ──(reposición)──┐
                               ▼
   ┌──────── vaso de llegada R0 (lámina 100,0 m) ◄──── canales de los toboganes (lámina libre, no modelados)
   │  aspiración T-ASP + prefiltro                         ▲          ▲          ▲
   ▼                                                       │          │          │
 P1 (servicio) / P2 (reserva) ─► colector C1 ─► VS-x ─► zanja ─► VE-x ─► montante ─► tobera N-x
   │                     └─ by-pass de caudal mínimo BP-01 → vaso
   └─ circuito de filtración y desinfección del vaso (independiente, solo esquemático: RD 742/2013 art. 6.2)
```

## 2. Tipos de bombas en un parque acuático
No existe un número universal de bombas por parque: depende de cuántos circuitos hay y de su altura. Típicamente se distinguen: **bombas de atracción** (alimentan toboganes y juegos: mucho caudal, altura media), **bombas de recirculación/filtración** (tratan el agua del vaso; caudal ligado al volumen y al tiempo de recirculación), **reposición** (aporte de red), **bombas de olas** y de **río lento** (gran caudal, poca altura), y **auxiliares/emergencia** (achique, contraincendios). Nuestra zona tiene un circuito de atracción con una bomba de servicio y una de reserva más pequeña, que es exactamente el problema del caso: ¿qué se puede seguir dando cuando falla la principal?

## 3. Equipos comunes
Vaso o depósito de compensación, sumidero y rejillas de aspiración (riesgo de succión, UNE-EN 13451-3 — no verificado), prefiltro de cesta, bombas centrífugas, válvulas de retención y de compuerta, colector, válvulas de equilibrado por ramal, caudalímetros, transmisores de presión, variadores de frecuencia, cuadros eléctricos con enclavamientos, y el circuito de tratamiento (filtración, dosificación automática de desinfectante, RD 742/2013 art. 7.3 y Decreto 119/2019 art. 12.3).

## 4. Qué magnitudes hacen falta para dimensionar
Caudal por tobogán y su ventana admisible; altura geométrica hasta la tobera; longitudes, diámetros interiores y rugosidad; pérdidas singulares (codos, válvulas: tabla 3.3 del manual de EPANET); curvas Q-H, de rendimiento y de NPSH del fabricante; presión residual en la tobera. Con ello se construye la **curva del sistema** y se busca su cruce con la **curva de la bomba** (punto de funcionamiento).

## 5. Alternativas de arquitectura

| Alternativa | Ventajas | Inconvenientes | Uso en el proyecto |
|---|---|---|---|
| Una bomba por tobogán | Fallos independientes; cada bomba en su punto | Más equipos, más mantenimiento, sin respaldo cruzado | No elegida: queremos estudiar el reparto con respaldo |
| **Bomba común + reserva + válvulas de equilibrado** | Menos equipos, respaldo posible | Un fallo afecta a todo; el equilibrado se descompensa al cerrar ramales | **Elegida** (más interesante para decidir) |
| Bombas en paralelo con variador | Flexibilidad y ahorro | Coste y control más complejos | Evaluada como alternativa D (S07/S09) |
| Depósito elevado | Respaldo pasivo unos minutos | Obra grande, volumen enorme para 103 L/s | Descartada (no hay datos ni espacio) |

## 6. Modelado y gemelos digitales
- **EPANET 2.2** (EPA) resuelve redes **a presión** por el método del gradiente; admite emisores (descarga a la atmósfera, q = C·p⁰'⁵), válvulas, curvas de bomba y simulación en periodo extendido. No modela canales en lámina libre, transitorios (golpe de ariete) ni la dinámica del usuario.
- **WNTR** (USEPA/Sandia) es una librería Python de resiliencia que incluye la librería oficial de EPANET; la usamos solo para ejecutar EPANET y leer su binario.
- La asignatura propone la **escalera de madurez** descriptivo → predictivo → prescriptivo → autónomo. Nuestro prototipo llega a **prescriptivo en simulación**: recomienda con datos sintéticos, pero no está conectado a una instalación real ni actúa sobre ella (ver memoria, §7).

## 7. Mantenimiento e inspección
Una alarma matemática no autoriza nada. El RD 742/2013 exige controles de rutina diarios del agua antes de abrir (anexo III) y cierre del vaso en las condiciones del anexo I; el Decreto 119/2019 añade la calibración periódica de los medidores (art. 13.4). Para los toboganes, la norma EN 1069 (parte 2: instrucciones de uso, operación y mantenimiento) existe, pero no la hemos leído.
