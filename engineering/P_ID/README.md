# P&ID simplificado

`pid_zona_toboganes.svg` se genera con `generar_pid.py` a partir de la misma función (`aquatwin.network.build_network`) que escribe el `.inp`, así que los identificadores coinciden con EPANET, la API y la escena 3D.

**Lectura:** el agua sale del vaso R0 por la aspiración T-ASP y el prefiltro PF-01, la impulsa P1 (o P2) a través de su retención CV-Px hasta el colector C1 (J-HDR). Del colector, T-COL lleva el caudal al distribuidor J-MAN, de donde salen tres ramales. Cada ramal tiene: válvula de seccionamiento VS-x (aísla el ramal entero, p. ej. ante la fuga de S04), zanja T-x1, válvula de equilibrado VE-x (TCV ajustada en la puesta en marcha simulada, `model/equilibrado.yaml`), montante T-x2 con retención VR-x (evita el «agua mágica» con la bomba parada), válvula de aislamiento VA-x (cierra el tobogán) y la tobera N-x, modelada como emisor. El by-pass BP-01 devuelve un caudal mínimo al vaso. El retorno por los canales de los toboganes es en lámina libre y no se modela en EPANET.

Las cotas y longitudes son hipótesis coherentes con la escena 3D (parque ficticio).
