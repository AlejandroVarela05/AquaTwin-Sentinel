# Limitaciones

1. **Instalación ficticia.** Cotas, longitudes, diámetros, presión de tobera y ventana de TBG-C son hipótesis (clase C). Ningún resultado describe un parque real.
2. **Solo red a presión.** EPANET no modela el canal del tobogán, la velocidad del usuario, transitorios (golpe de ariete al parar P1), cavitación local en válvulas estranguladas ni vórtices en la aspiración.
3. **Vaso de carga constante.** Válido en operación normal (≤ 0,18 L/s por 20 cm); no con fugas sin reposición.
4. **Curvas de bomba de 2015.** Puede existir una revisión posterior del catálogo; tolerancias ISO 9906 grado 3B no aplicadas (no hemos leído la norma).
5. **Rendimiento parabólico** fuera del BEP y motor con el mínimo IE3.
6. **Datos de sensores sintéticos** con modelo de error ideal (gaussiano, sesgo constante, congelado exacto). Un sensor real tiene deriva, histéresis y fallos intermitentes.
7. **Ventaja de M1 optimista:** el generador y el detector comparten el modelo; sin calibrar, M1 daría alarmas el 99,7 % del tiempo (calibración sintética).
8. **Calibración solo sintética.** No hay validación externa ni datos de campo.
9. **Normas EN/UNE no leídas.** Ningún umbral se atribuye a ellas; su cumplimiento queda sin verificar.
10. **Calidad del agua sintética** y sin microbiología; las alarmas no sustituyen el control analítico.
11. **Economía de orden de magnitud:** CAPEX hipotético, sin modelo de demanda de visitantes ni ingresos.
12. **Desgaste lineal hipotético** (0,4 %/día); no predecimos el día real de rotura.
13. **AquaBot** clasifica preguntas por palabras clave; puede no entender formulaciones inesperadas (responde «no sabemos»).
14. **3D**: geometría propia y esquemática; las tuberías se dibujan rectas o en «L»; la animación es cualitativa.
15. **Seguridad informática:** hay autenticación (Argon2), ACL por tópico, TLS y roles en la API, pero no hemos hecho un análisis según IEC 62443 ni pruebas de intrusión; los certificados son de pruebas.
16. **Activo simulado:** el flujo en vivo procede de un simulador construido con EPANET; la validación de M-HID mide la calibración frente a él, no la fidelidad del modelo a una instalación real.
17. **Despliegue:** probado sin contenedores y con Docker (Linux ARM64) en la máquina de desarrollo. Falta la prueba en **otro ordenador físico**; la integración continua de GitHub la haría en cada push, pero el repositorio todavía no se ha subido.
18. **Sin historial de versiones:** el repositorio no tiene commits (el asistente no los hace sin autorización).
19. **Plantillas de la guía:** no hemos tenido la *Guía para la construcción de un gemelo digital*; las fichas REQ, las de interfaz y la escala de madurez 0-5 son nuestras.
