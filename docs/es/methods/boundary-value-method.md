<a id="boundary-value-numerical-method"></a>

# Método numérico de frontera

[English](../../methods/boundary-value-method.md) · **Español**

<a id="reference"></a>

## Referencia

La metodología iterativa está descrita en
[arXiv:2208.13221](https://arxiv.org/pdf/2208.13221): shooting, correcciones
Newton y álgebra para condiciones exteriores. Es una referencia de método;
las ecuaciones físicas están en [fondos](../theory/background-solutions.md).

<a id="two-distinct-operations"></a>

## Tres métodos complementarios

### Shooting

El disparo toma el punto medio de cada intervalo de potencial central. Controla ceros y extremos por componente activa y conserva los índices de campos nulos. El primer cruce de más detiene el ensayo. Se corrige el intervalo correspondiente y se vuelve a integrar. Alcanzar el radio con la rama pedida proporciona una semilla.

### Fitting

La corrección de Newton fija las amplitudes centrales y ajusta los potenciales. Para $C$ campos el estado aumentado contiene $4C(C+1)$ variables. Cada bloque de sensibilidad comienza con una derivada unidad para el potencial correspondiente.

<a id="fitting-iteration"></a>

## Iteración de fitting

Se calcula el residuo en el radio pedido y se resuelve $J\delta c=-F$. Si el paso completo empeora el residuo, se divide sucesivamente por dos. La función de bajo nivel acepta el objetivo cuando cada error absoluto es menor o igual que `tol + residual_rtol * abs(target)`. La interfaz de alto nivel usa campos exteriores nulos. La integración incompleta, las sensibilidades no finitas, una matriz singular, el estancamiento o el agotamiento de iteraciones producen un error explícito.

## Colocación

La tercera opción utiliza [solve_bvp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_bvp.html) con parámetros desconocidos $E_i$. Se integra el potencial común con $u_i=E_i-V$ y se representa el término singular mediante la matriz `S`. Cada nuevo campo incorpora una integral acumulada.

$$
I_i'(r)=r^{2+2\gamma}f_i^2,\qquad I_i(0)=0,\qquad N_i=4\pi I_i(R).
$$

$$
f_i'(0)=V'(0)=0,\qquad f_i(R)=0,\qquad V(R)+R V'(R)=0.
$$

Para $C$ componentes ocupadas hay $3C+2$ funciones y $C$ energías. Las $4C+2$ condiciones incluyen una elección por componente, fijar $f_i(0)$ o $N_i$. La condición exterior aproxima el decaimiento en un radio finito. Verifica la sensibilidad al radio y repite el cálculo con mayor resolución. El solver contrasta las masas mediante Simpson y revisa los nodos a dos resoluciones con tres umbrales relativos.

Consulta la [guía de uso de los tres métodos](../workflows/background-fitting.md).
