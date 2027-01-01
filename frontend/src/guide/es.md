## Para quién es esta guía

Esta guía es para todos los que usan la calculadora: el líder de línea que pregunta cuánto tarda una orden, quien planea el tendido, y el Usuario avanzado y el Administrador, quienes preparan la calculadora para los demás. Cada valor que usa un cálculo está en **Configuración**, en un perfil del sitio. Lo que puede hacer cada rol está en *Inicio de sesión y roles*.

Los métodos siguen la práctica publicada de salas de corte y se compararon con estudios y ejemplos publicados. Cada valor predeterminado es un punto de partida: cámbielo para que se ajuste a sus mesas, su cuadrilla y sus tiempos. Un valor marcado como estimado es una cifra inicial hasta que alguien lo tome con cronómetro en su sala.

## Inicio de sesión y roles

Si la usa una sola persona, la calculadora no pide iniciar sesión, y la línea junto a las pestañas dice **Modo individual · Administrador**. Si la usa un equipo, cada persona escribe su **Nombre de usuario** y su **Contraseña** y presiona **Iniciar sesión**; la línea muestra entonces el nombre y el rol, con **Cerrar sesión**. Una sesión dura 12 horas. Un nombre o una contraseña equivocados se rechazan; tras 5 intentos fallidos con un mismo nombre de usuario en 15 minutos, ese nombre espera hasta 15 minutos.

Un **Lector** ve **Resultados guardados** y sus descargas, **Configuración** solo para leer, sin tarifas ni costos, y esta guía; **Respuesta rápida** y **Planear una orden** muestran una nota en lugar de sus datos. Un **Creador** además usa la **Respuesta rápida**, planea y guarda órdenes, y usa **Calcular de nuevo con estos datos** y **Probarlo**. Un **Usuario avanzado** además cambia la configuración, agrega perfiles del sitio, hace cambios solo para un cálculo, fija la tolerancia de sobreproducción propia de un artículo, y ve tarifas y costos. Un **Administrador** hace todo eso y maneja **Cuentas**.

## La barra de la aplicación

**API conectada** dice que la página llega al servidor de la calculadora; **API no disponible** dice que no. Se revisa al abrir la página y al volver a ella; si la página no llega al servidor al abrir, lo dice en lugar de mostrar sus pestañas. **yd · in** y **m · cm** cambian los largos entre yardas y pulgadas y metros y centímetros: lo que ve y escribe se convierte, un número ya escrito conserva su tamaño, y ningún resultado cambia. **EN** y **ES** cambian el idioma de la página y de las exportaciones. **Oscuro** cambia al modo oscuro; **Animación** enciende o apaga el movimiento de la página, y empieza apagada cuando el equipo pide menos movimiento. Este navegador recuerda cada elección. Una tabla más ancha que la pantalla, en la respuesta, en **Configuración** o en **Cuentas**, se desliza dentro de su propio recuadro, con la indicación "Deslice de lado para ver todas las columnas".

## La respuesta rápida

La aplicación abre en **Respuesta rápida**, para todos los roles, con una pregunta: ¿cuánto se tarda en cortar esta orden? En **Lo que va a cortar**, escriba el **Largo del trazo**, las **Prendas por trazo** y el nombre de la **Tela**, una etiqueta que no cambia las cifras. Un valor que no se puede usar dice por qué junto a su campo: **Falta este dato**, **Escriba un número**, **No puede ser negativo**, **Use un número entero** (prendas por trazo) o **Debe ser mayor que 0**; la respuesta espera hasta que los tres se puedan usar. En **Piezas por color**, escriba cada **Color** y sus **Piezas**. **Dividir por talla** da una casilla por talla, de CH a 2XG, que se suman en un trazo (hasta que escriba una talla, la línea conserva su total); mientras está dividida, la casilla **Piezas** muestra su suma y no se escribe en ella; **Usar un solo total** regresa. **Agregar un color** agrega una línea, y la X quita una, con **Deshacer**. Una línea sin color, o con piezas que no son un número entero, lo dice y no se cuenta hasta corregirla. Luego elija **¿Para cuándo es?**, de **Hoy** a **En 5 días**, un turno de corte por día.

La respuesta da las horas de corte y los turnos, **Tendidos × capas** (o **Tendidos** y las capas en total, cuando los tendidos difieren), **Tela a surtir** con sus rollos, y **Piezas a cortar**, frente a la orden. Una línea debajo dice si cabe antes de la entrega, o cuántos turnos más con la misma cuadrilla necesita, o qué línea falta por contar; mientras una línea no se cuenta, la respuesta dice **Mínimo de horas de corte**. Cuando un tendido es más largo que la mesa, la respuesta dice "Horas de corte, si los tendidos largos caben" y la línea de abajo nombra el tendido y cuánto pasa de la mesa, o cuántos tendidos son más largos que la mesa. Cuando la calculadora no puede planear la orden, un mensaje debajo de la respuesta dice por qué. Una línea en la respuesta nombra el perímetro de corte, los paneles y las perforaciones por prenda que usó, los del ejemplo hasta que usted los cambie: **Cambiar** abre ahí **Perímetro de corte**, **Paneles** y **Perforaciones**, y el tiempo de corte depende del perímetro. Lo demás sale de la configuración del sitio: las cifras son las del planeador completo para la misma orden.

**Ver cómo se calcula** muestra **Lo que usa** y cada paso con los números de esta orden, y luego una línea que nombra lo que marca el ritmo, como "La cuadrilla de corte marca el ritmo."; al final, **Abrir el planeador completo** abre esta orden en **Planear una orden**. La respuesta rápida nunca guarda un resultado: guárdelo ahí. La primera visita empieza con la orden de muestra: **Empezar mi propia orden** borra sus colores, y **Volver al ejemplo** trae de vuelta su trazo, su tela, su color, sus piezas y su fecha. Su última orden queda guardada en este navegador, una por persona. En un teléfono, una barra abajo muestra la respuesta hasta que llega a ella. Si la página no llega al servidor de la calculadora, la pantalla lo dice en lugar de sus datos.

```quick
Largo del trazo: 8.749 yd
Prendas por trazo: 8
Tela: Mezclilla
Color: Marino
Piezas: 600
¿Para cuándo es?: Mañana
=> Tiempo de corte de esta orden: 2.1 horas de corte
=> Tendidos × capas: 3 × 25
=> Tela a surtir: 660.3 yd, 5 rollos
=> Piezas a cortar: 600, igual que la orden
```

## Planear una orden: empiece con la muestra

**Planear una orden** es el planeador completo. Abre con la última orden que usted guardó; si no hay ninguna, abre una orden de muestra, una sudadera de un caso de estudio publicado. Pasar a otra pestaña y volver conserva la orden que estaba escribiendo, guardada o no: sus líneas, sus opciones, su nombre, producto y descripción y sus *Cambios solo para este cálculo*, y la respuesta se calcula de nuevo con la configuración que haya en ese momento. Una orden que usted guardó sigue diciendo **Guardado**, salvo que la configuración del sitio haya cambiado mientras tanto. Cerrar sesión, o recargar la página, la descarta: el planeador abre entonces con la última orden que usted guardó (o la muestra), y otra persona que inicie sesión nunca la ve. Borrar la orden sigue preguntando primero, como se explica abajo. El interruptor **Guía paso a paso** empieza **Encendida** y este navegador lo recuerda: señala el siguiente campo por llenar, cuenta en palabras la historia de la respuesta y dice quién fija la configuración. Mientras la muestra no cambie, conserva su ajuste publicado de 40 capas máximas; cambie una línea o una opción (salvo el horizonte de planeación) y la orden es suya, y se aplica la configuración de su sitio. **Perfil del sitio**, en la misma barra, elige el sitio cuya configuración usa el plan.

**Empezar mi propia orden** borra la muestra. **Cargar orden de muestra** la trae de vuelta; si tenía una orden propia, **Deshacer** la recupera, con sus cambios solo para este cálculo. Cada Deshacer trae las longitudes en las unidades que muestra la página en ese momento, aunque haya cambiado de unidades entre tanto. **Borrar la orden** pregunta primero, "¿Borrar las N líneas de su orden?": **Borrar la orden** borra las líneas, el nombre, el producto y la descripción y regresa las opciones a sus valores salvo el horizonte de planeación, y **Seguir editando** (o Escape) la conserva. Después de borrar, **Deshacer** aparece durante cinco segundos; cada nota de Deshacer se queda mientras el puntero o el foco están en ella, y Escape la cierra, igual que pasar a otra pestaña. El Deshacer después de borrar, de cargar la muestra o de pegar también se cierra con su siguiente edición, para que nunca deshaga esa edición.

## Capture una orden

Cada línea es un artículo, una talla y un color. Un campo con estrella es obligatorio: **Artículo**, **Color**, **Tipo de tela**, **Cantidad** y **Perímetro por pieza**, y además **Piezas por trazo** y **Largo del trazo** con **Tengo los trazos**, o **Tela por pieza** con **Estimar trazos**. Los demás campos son opcionales y muestran su valor predeterminado: **Perforaciones** 0, **Paneles** 1 (paneles por pieza). El Usuario avanzado y el Administrador también ven **Sobreproducción permitida, %**, la tolerancia propia de un artículo. Un número acepta punto o coma para los decimales. Un campo que no se puede usar dice por qué: **Falta este dato** (una vez que escribió en él), **Escriba un número**, **No puede ser negativo**, **Use un número entero**, **Debe ser mayor que 0** o **Al menos 1**.

La respuesta se actualiza mientras escribe; no hay botón de Calcular, y nada se guarda hasta que presiona **Guardar resultado**. Una línea que aún no está completa queda fuera: la respuesta dice "al menos", nombra la línea que falta por contar y, antes de que alguna línea esté completa, la línea y el campo a donde ir. Mientras una línea no está completa, solo se muestran la respuesta y *En qué se va el turno*: las fichas y todas las tablas de abajo esperan, con la nota "Las líneas incompletas quedan fuera hasta que se completen." El **Tipo de tela** es un nombre que usted escribe: dos nombres nunca comparten un tendido, y cada uno lleva sus rollos.

## Líneas y nombres

**Agregar línea** agrega una línea con el tipo de tela de la última, igual que Enter en el último campo. **Duplicar la línea N** (el botón de copiar) copia una línea justo debajo; **Quitar la línea N** (la X, cuando hay dos líneas o más) la quita, con **Deshacer**. **Nombre de la orden** nombra el resultado guardado; si queda en blanco, el resultado dice "Orden sin nombre". **Producto o estilo** y **Descripción** dicen para qué son los números en la respuesta y en cada exportación. Los tres son etiquetas: el cálculo no los usa. El nombre de la orden y el producto llevan hasta 120 caracteres cada uno y la descripción hasta 240, cada uno en una sola línea de texto.

## Pegue filas de una hoja de cálculo

Copie filas de una hoja de cálculo y péguelas en un campo de una línea: cada fila llena una línea, y sus celdas llenan los campos en orden desde ese campo; se agregan las líneas que hagan falta. Cuando la primera fila tiene dos nombres de columna o más (los nombres de los campos, u otros comunes como estilo, piezas o perímetro), las columnas se acomodan por nombre y las demás quedan fuera; sin esa fila, las celdas que pasan del último campo quedan fuera. Una unidad escrita con el número (yd, in, pcs, %) se quita. Un valor que no se puede leer queda vacío y marcado en su campo hasta que escriba en él: "Lo pegado, "abc", no es un número", o, en un campo con decimales, que "8,749" puede ser miles o un decimal, para escribirlo con punto. Una nota dice cuántas filas se pegaron y cuántos valores hay por revisar, con **Deshacer lo pegado**.

## Opciones del cálculo

Al pie de la orden, el **Etiquetado** es **Por bulto** (el predeterminado) o **Por pieza**; por pieza suma un tiempo de etiqueta por cada pieza (*Personas y minutos*). El **Horizonte de planeación** son los turnos contra los que se mide la respuesta, de 1 a 5, con **Un turno menos** y **Un turno más**. **Permitir cortar más que la orden**, apagado de forma predeterminada, deja que un plan estimado corte más piezas que las de la orden, hasta la tolerancia de sobreproducción (la del sitio, o la propia de un artículo); apagado, un estimado corta exactamente la orden donde puede.

Solo con **Estimar trazos**: **Si dos planes empatan en tendidos, preferir** **Más capas por tendido** o **Tendidos más cortos**, con una línea que dice qué hace cada uno; **Mantener junta la familia de estilos**, encendido de forma predeterminada (*Estime antes de que existan los trazos*); y, en cada línea, **Puede compartir tendidos**, encendido de forma predeterminada: apagado, esa línea lleva sus propios tendidos. Cuando la **Hechura de trazos (acomodo)** del sitio tiene un valor, cada línea muestra **Trazo nuevo por acomodar**, y solo esas líneas cuentan minutos de hechura de trazos.

## Cambios solo para este cálculo

El Usuario avanzado y el Administrador ven **Cambios solo para este cálculo** debajo de las líneas: **Elija un valor**, presione **Agregar** y escriba el valor que usa este cálculo, o márquelo si es un ajuste de encendido y apagado; la X a su lado lo quita. Cada valor muestra su unidad junto a su nombre, salvo cuando el nombre ya la dice (una cantidad, un ajuste de encendido y apagado, el año del plan), y sigue el cambio de unidades, como las líneas: un ancho útil de 60 in se lee 152.4 cm, y el cálculo usa el mismo ancho en ambos casos. La configuración del sitio no cambia. La respuesta y el resultado guardado conservan el cambio, y también **Calcular de nuevo con estos datos** cuando lo usa un Usuario avanzado o un Administrador, y **Configuración que usó este cálculo** lo marca **Solo este cálculo**. Un resultado guardado antes de que los valores de corte fueran un solo juego, calculado de nuevo, trae los cambios de su tipo de tela al único juego, con una nota de que ahora cubren todas las líneas.

## Lea la respuesta

La respuesta son las horas de corte que toma esta orden con sus cuadrillas tal como están. El tamaño de las cuadrillas es fijo: una orden más grande toma más tiempo, nunca más personas. Debajo van los turnos de su duración de turno y la barra contra su horizonte de planeación, de 1 a 5 turnos. Una etiqueta dice si la orden cabe en el horizonte; pasado el horizonte, la página dice cuántas horas de corte más, y cerca de cuántos turnos más, necesita la orden con las mismas cuadrillas. "Lo marca" nombra el recurso que marca el ritmo, la cuadrilla de corte, la cuadrilla de apoyo, los plotters, o las mesas de corte cuando el reposo está encendido, con sus horas de trabajo contra sus horas por turno. La línea siguiente nombra el producto, o dice que la orden no nombra uno. Cuando un tendido es más largo que la mesa, la respuesta dice "Horas de corte, si los tendidos largos caben" y nombra el tendido y cuánto pasa de la mesa.

Las fichas siguen a la respuesta en el orden en que planea una sala de corte: si la orden cabe en el turno, la tela por entregar, los trazos por pedir, las personas y luego el costo. Después vienen el flujo, la tela por entregar, los trazos por pedir y su plan de tendido. Personas y minutos, el cálculo y la configuración que usó este cálculo empiezan plegados, para que la respuesta vaya primero: el cálculo se abre con **Ver cómo se calculó**, los demás con **Mostrar**, y cada uno se cierra con **Ocultar**; **Ver el cálculo**, o un paso del flujo, abre lo que señala. Plegados, los minutos muestran sus dos totales y la configuración dice cuántos valores son estimados; la configuración se abre sola cuando un ajuste se cambió solo para este cálculo.

## En qué se va el turno, las fichas y el flujo

**En qué se va el turno** pone cada recurso contra sus horas en el horizonte: la cuadrilla de corte, la cuadrilla de apoyo cuando el sitio tiene una, los plotters, y las mesas de corte, que solo cuentan cuando el reposo está encendido. El que marca el ritmo lleva **Marca el ritmo**; pasado el horizonte, su barra se vuelve ámbar y dice cuántas horas más necesita.

Las fichas son **Turnos**, **Capacidad, esta mezcla** (piezas por semana, capas por semana y piezas por hora), **Tela** (por pieza, rollos y grupos de tela y color), **Trazos por pedir** (tendidos y capas), **Horas de cuadrilla** y, para el Usuario avanzado y el Administrador, **Costo por pieza**. La marca de una ficha dice CRP, una cifra de capacidad, o BOM, una cifra de la lista de materiales; la de la ficha de costo dice Usuario avanzado. **Cómo se obtuvo la respuesta** muestra cuatro pasos, orden, plan de tendido, minutos y horas de corte, cada uno un enlace a su parte de la página; con la guía encendida, una nota cuenta la misma historia en palabras. **El cálculo detrás de cada número** da cada fórmula en palabras y luego los números de esta orden en ella: resuelva primero los paréntesis de adentro. **Configuración que usó este cálculo** lista cada valor como lo tomó el cálculo, y marca **Solo este cálculo**, **Valor propio de la muestra** y **Estimado**.

## Guarde el resultado

**Guardar resultado** conserva la respuesta como un resultado guardado, con la versión de la configuración que usó; espera mientras una línea no esté completa. Una nota dice "Guardado como resultado N.", el botón dice **Guardado**, y los botones de **Descargar** aparecen a su lado (*Exportaciones*). Cualquier cambio a la orden da una respuesta nueva, sin guardar, y **Guardar resultado** vuelve a funcionar; cambiar el idioma o las unidades no. Cuando la calculadora no puede planear la orden, por ejemplo cuando ningún plan cabe en la tolerancia, un mensaje debajo de la respuesta dice por qué.

## Horas de corte y capacidad

Las horas de corte salen de tres recursos: turnos de la cuadrilla de corte = ((minutos de la cuadrilla de corte) ÷ (60)) ÷ ((turno) × (cuadrilla de corte) × (eficiencia)); los turnos de la cuadrilla de apoyo y de plotter se calculan igual, con la impresión de trazos en los plotters. Horas de corte = (el mayor de ellos) × (turno), que la respuesta muestra con un decimal. Con una cuadrilla de apoyo de 0, la cuadrilla de corte lo carga todo. Piezas por semana = ((piezas cortadas) × ((horas por semana) ÷ (turno))) ÷ (turnos necesarios): lo que la sala corta en una semana con la mezcla de esta orden. El ejemplo lleva una orden por cada paso; las secciones que siguen muestran cómo se calculan la tela, los trazos y los minutos de las personas.

```example
Línea 1, Artículo: Producto 1
Línea 1, Talla: M
Línea 1, Color: Marino
Línea 1, Tipo de tela: Cuerpo
Línea 1, Cantidad: 4800
Línea 1, Piezas por trazo: 60
Línea 1, Largo del trazo: 8
Línea 1, Perímetro por pieza: 72
Capas máximas para esta corrida: 40
=> Horas de corte: 4.52 h
=> Horas de corte, como las muestra la respuesta: 4.5 h
=> Piezas por semana: 48846
=> Tela, yd, trazo 1: 644.44
=> Rollos, Cuerpo · Marino: 5
=> Largo del tendido, yd, trazo 1: 8.055556
=> Repeticiones del trazo, línea 1: 80
=> Tendidos, trazo 1: 2
=> Capas por tendido, trazo 1: 40
=> Minutos de la cuadrilla de corte: 433.9493
=> Minutos de la cuadrilla de apoyo: 49.992
=> Horas de trabajo de las cuadrillas: 8.0657 h
```

## Tela y rollos

Cada tendido es un poco más largo que su trazo: largo del tendido = (largo del trazo) + (((2 extremos) × (margen por extremo)) ÷ (36 in por yd)). Tela = (capas en total) × (largo del tendido), y rollos = redondeo hacia arriba de ((tela) ÷ (largo del rollo)), por tela y color. En el ejemplo de arriba, tela = (80) × (8.055556) = 644.44 yd, y rollos = redondeo hacia arriba de ((644.44) ÷ (150)) = 5. **Tela por entregar** lista cada tela y color con su tela, sus rollos y el largo del rollo, y un total cuando hay dos o más.

## Trazos: el plan de tendidos

Cada trazo se repite hasta cortar todas las piezas: repeticiones del trazo = redondeo hacia arriba de ((cantidad) ÷ (piezas por trazo)). Las repeticiones se reparten en tan pocos tendidos como permiten las capas máximas: tendidos = redondeo hacia arriba de ((repeticiones del trazo) ÷ (capas máximas)), y capas por tendido = redondeo hacia arriba de ((repeticiones del trazo) ÷ (tendidos)).

**Trazos por pedir** lista cada trazo por hacer o imprimir, con su estilo, talla, juegos, copias (tendidos iguales son un trazo con copias), color, capas y largo. **Plan de tendido** dibuja los tendidos de cada tela y color sobre la mesa, y luego lista el trazo, las capas, el largo del tendido, las piezas por capa y las piezas de cada tendido. Una etiqueta dice las piezas cortadas para las piezas de la orden, o las piezas de más y si quedan dentro de la tolerancia de sobreproducción; otra cuenta las piezas para empalmes, y un tendido más largo que la mesa se dibuja pasándola y se nombra. Con **Permitir cortar más que la orden** apagado, las piezas de más que dan las tallas propias de un trazo dicen "por el trazo; la sobreproducción está apagada". Una línea debajo del plan da el margen en cada extremo del tendido y las capas máximas por tendido.

## Tallas en un mismo trazo

Las líneas de una misma tela y color que nombran el mismo **Trazo compartido** se cortan de un solo trazo, cada talla con sus propias piezas por trazo. Dé el largo del trazo en una de ellas. El trazo se repite tantas veces como lo pida su talla más exigente: repeticiones del trazo = el mayor de (las repeticiones de cada línea); las demás tallas salen con algunas piezas de más. Trazos por pedir muestra cada trazo con sus tallas, juegos, copias, color y capas.

Con el margen de empalme encendido, cada unión de rollos en un trazo conocido cuesta las piezas de un trazo, así que el plan las agrega: rollos antes del margen = redondeo hacia arriba de (((repeticiones del trazo antes del margen) × (largo del tendido)) ÷ (largo del rollo)), y uniones de rollo = (rollos antes del margen) − (1). Los trazos estimados no llevan margen de empalme.

```example
Línea 1, Artículo: Producto 3
Línea 1, Talla: S
Línea 1, Color: Marino
Línea 1, Tipo de tela: Cuerpo
Línea 1, Cantidad: 100
Línea 1, Piezas por trazo: 2
Línea 1, Largo del trazo: 6
Línea 1, Perímetro por pieza: 60
Línea 1, Trazo compartido: M1
Línea 2, Artículo: Producto 3
Línea 2, Talla: M
Línea 2, Color: Marino
Línea 2, Tipo de tela: Cuerpo
Línea 2, Cantidad: 120
Línea 2, Piezas por trazo: 3
Línea 2, Perímetro por pieza: 64
Línea 2, Trazo compartido: M1
=> Repeticiones del trazo, trazo 1: 50
=> Tendidos, trazo 1: 2
=> Capas por tendido, trazo 1: 25
=> Piezas cortadas, línea 2, trazo 1: 150
=> Tela, yd, trazo 1: 302.78
```

## Estime antes de que existan los trazos

Para una cotización, elija **Estimar trazos** y dé la tela por pieza en lugar de un trazo. La calculadora busca un plan de tendidos que quepa en la mesa y en las capas máximas, con los menos tendidos que encuentra; si dos planes empatan en tendidos, prefiere más capas por tendido, o tendidos más cortos si elige eso. También prefiere tendidos de al menos la **Altura de capas mínima preferida** de Configuración (16 capas de forma predeterminada), una preferencia de la que una orden pequeña baja. Con **Mantener junta la familia de estilos** encendido, un tendido lleva un solo estilo. El largo del trazo es entonces (piezas por capa) × (tela por pieza).

```example
Línea 1, Artículo: Producto 2
Línea 1, Color: Marino
Línea 1, Tipo de tela: Cuerpo
Línea 1, Cantidad: 220
Línea 1, Tela por pieza: 0.45
Línea 1, Perímetro por pieza: 60
=> Largo del trazo, yd, trazo 1: 4.5
=> Piezas cortadas, línea 1: 220
=> Tela, yd, trazo 1: 100.22
```

## Planee las alturas de capas de todas las tallas

El plan rápido planea cada línea por su cuenta, y las líneas que caen en la misma altura de capas comparten un tendido. Después la calculadora planea juntas las alturas de capas de todas las líneas de una tela y un color, de modo que piezas cortadas de una línea = suma en sus tendidos de ((piezas por capa) × (capas)). Este plan reemplaza al plan rápido solo si necesita menos tendidos, corta menos piezas de más sobre la orden o tiene menos tendidos bajo la **Altura de capas mínima preferida**, en ese orden; si no, se queda el plan rápido. La página muestra el plan rápido de inmediato y el nuevo plan en menos de 30 segundos, con una línea que dice cuántos tendidos ahorró. La demostración pública muestra solo el plan rápido. Abajo, el plan rápido necesita dos tendidos (25 capas de 4 chicas, 30 capas de 8 medianas); planeadas juntas, un tendido de 20 capas con 5 chicas y 12 medianas corta exactamente las dos líneas.

```example
Línea 1, Artículo: Camisa
Línea 1, Talla: S
Línea 1, Color: Marino
Línea 1, Tipo de tela: Cuerpo
Línea 1, Cantidad: 100
Línea 1, Tela por pieza: 0.5
Línea 1, Perímetro por pieza: 60
Línea 2, Artículo: Camisa
Línea 2, Talla: M
Línea 2, Color: Marino
Línea 2, Tipo de tela: Cuerpo
Línea 2, Cantidad: 240
Línea 2, Tela por pieza: 0.5
Línea 2, Perímetro por pieza: 60
=> Largo del trazo, yd, trazo 1: 8.5
=> Capas en total, trazo 1: 20
=> Piezas cortadas, línea 1, trazo 1: 100
=> Piezas cortadas, línea 2, trazo 1: 240
```

## Personas y minutos

Tendido = (capas en total) × ((minutos fijos por capa) + ((minutos por yarda) × (largo del tendido))). Corte = (tendidos) × (piezas por trazo) × (((perímetro) × (minutos por pulgada)) + ((perforaciones) × (minutos por perforación))). Bultos y etiquetado cuenta cada bulto una vez; con etiqueta por pieza suma un tiempo por pieza. La cuadrilla de corte tiende, carga los rollos y corta: minutos de la cuadrilla de corte = (tendido) + (carga de rollos) + (corte). La cuadrilla de apoyo hace lo demás: minutos de la cuadrilla de apoyo = (bultos y etiquetado) + (manejo del plotter), más la hechura de trazos cuando está encendida. Con una cuadrilla de apoyo de 0, la cuadrilla de corte lo carga todo. La sección de personas y su ficha dan las horas de trabajo de las cuadrillas en la orden: horas de trabajo de las cuadrillas = ((minutos de la cuadrilla de corte) + (minutos de la cuadrilla de apoyo)) ÷ (60); en el ejemplo de arriba, ((433.9493) + (49.992)) ÷ (60) = 8.0657 h.

**Personas y minutos** muestra los minutos de cada actividad en barras y en una tabla, con cómo se cuenta cada una, su recurso y, para el Usuario avanzado y el Administrador, su costo; elija una barra o una fila para enlazarlas. La impresión de trazos es tiempo de máquina del plotter, un recurso aparte, separado del tiempo de las cuadrillas y de su total.

## Costo

El Usuario avanzado y el Administrador ven el costo: costo de una actividad = ((minutos de la actividad) ÷ (60)) × (su tarifa); papel de trazos = (yardas de trazo) × (papel e impresión de trazos por yarda); costo de la orden = (la suma de los costos de las actividades) + (papel de trazos); costo por pieza = (costo de la orden) ÷ (piezas cortadas). El Creador y el Lector nunca ven tarifas ni costos, ni en la página ni en una exportación.

## Resultados guardados

**Resultados guardados** lista cada resultado que alguien guardó, del más nuevo al más viejo, con su número de **Resultado**, **Orden**, **Perfil del sitio**, piezas **Pedidas** y **Cortadas**, **Calculado por** y la fecha en que se guardó (**Guardado**); si no hay ninguno guardado, dice "No hay filas que mostrar". Un resultado guardado nunca cambia. Elija uno para abrirlo debajo de la lista: la misma respuesta, fichas, tela, trazos, plan de tendido, minutos, cálculo y configuración que mostró el planeador, en el idioma y las unidades de la página, con quién lo guardó y cuándo, su perfil del sitio y su versión de la configuración, los valores **Cambiado para este cálculo**, y sus botones de **Descargar**. Un ajuste que la calculadora agregó después de guardarlo dice **Antes de este ajuste**. **Calcular de nuevo con estos datos** (del Creador en adelante) abre la misma orden en **Planear una orden**, con la configuración de hoy. Conserva los cambios para un cálculo solo para un Usuario avanzado o un Administrador; el cálculo de un Creador sigue la configuración del sitio. Un resultado guardado con una versión anterior de la calculadora conserva sus números pero no tiene lista de trazos, cálculo ni exportaciones; vuelva a calcularlo para tenerlos.

## Configuración

**Configuración** muestra un **Perfil del sitio** a la vez, con su versión y quién la guardó y cuándo. Sus valores vienen en grupos: **Capacidad** (horas del turno, año del plan, horas por semana, eficiencia, largo de la mesa, mesas, cuadrilla de corte, cuadrilla de apoyo, plotters), **Tiempos** (los minutos de cada actividad, y la altura de capas mínima preferida), **Valores de corte**, y **Tarifas y costos**, que solo ven el Usuario avanzado y el Administrador. Cada valor tiene su unidad, una nota, y de dónde viene: **Predeterminado**, **Estimado**, **Máximo legal** o **Capturado**; **Estimado hasta medirlo** marca una cifra inicial. Unas **Horas por semana** en blanco usan el máximo legal del **Año del plan**, y una **Hechura de trazos (acomodo)** en blanco deja apagada la hechura de trazos. El Creador y el Lector ven los valores solo para leer.

La planta tiene un solo juego de valores de corte para toda tela: capas máximas (32 de forma predeterminada, de 1 hasta 500), largo del rollo, ancho útil, margen en cada extremo, tiempo de reposo, el margen de empalme (apagado de forma predeterminada) y la tolerancia de sobreproducción, que un artículo puede fijar para sí. El tipo de tela no elige ninguno.

Un Usuario avanzado o un Administrador escribe un valor nuevo, o marca **Sí**, y presiona **Guardar como versión nueva**; el valor dice entonces **Capturado**, y el botón dice **Guardado** hasta el siguiente cambio. Un guardado se rechaza, diciendo por qué, cuando nada cambió, cuando un valor necesario queda en blanco o no se puede leer como número, con un número negativo, una fracción donde se necesita un número entero, un 0 donde un conteo o un largo debe ser mayor que cero, capas máximas arriba de 500, eficiencia arriba de 100%, u horas por semana en 0 o arriba del máximo legal del año del plan. Cada cambio guardado crea una nueva versión de la configuración, listada en **Historial de versiones** con quién la guardó, cuándo, y una nota que nombra lo que cambió, y cada resultado conserva la versión que usó. En **Nuevo perfil del sitio**, escriba un **Nombre del perfil**, de hasta 80 caracteres y que no esté en uso, y presione **Copiar de** para empezarlo desde el perfil en pantalla.

## Exportaciones

Un resultado guardado se exporta con sus botones de **Descargar**, junto a **Guardar resultado** una vez guardado y en el resultado dentro de **Resultados guardados**: **Reporte (PDF)**, **Libro (Excel)**, **Tablas (CSV)** y **Archivo de entrega (JSON)** para otra aplicación. El reporte, el libro y las tablas salen en el idioma y las unidades de la página; el archivo de entrega siempre va en inglés y en unidades de EE. UU. Cada cifra del libro es una fórmula sobre su hoja de Entradas: cambie una entrada ahí y todas las hojas la siguen. Los reportes muestran la hora en su propia zona horaria. Las tarifas y los costos van en una exportación solo para el Usuario avanzado y el Administrador; el archivo de entrega lleva minutos, cantidades y la respuesta de capacidad, nunca tarifas ni costos. Las tablas completas siguen el orden de la respuesta: capacidad, tela y rollos, los trazos (lista de trazos, tendidos y líneas de la orden), minutos, costo, y al final los ajustes que usó este cálculo y los avisos. Una descarga que falla lo dice: intente de nuevo.

## La pestaña Guía y Probarlo

**Guía** es esta guía, en el idioma de la página, para todos los roles. El ejemplo rápido muestra los datos y las cifras de una respuesta rápida. Cada ejemplo resuelto lista sus datos y los resultados que la calculadora da para ellos, y las pruebas de la aplicación comparan esos resultados con la calculadora en cada versión. **Probarlo** (del Creador en adelante), en cada ejemplo resuelto pero no en el ejemplo rápido, abre el ejemplo en **Planear una orden**, con el nombre "Ejemplo de la guía". El primer ejemplo fija sus propias capas máximas: el Usuario avanzado o el Administrador las recibe como un cambio solo para este cálculo; para un Creador, el ejemplo dice que el resultado sigue el valor del sitio. Cuando su configuración difiere de la que usó el ejemplo, el planeador dice que sus números pueden no coincidir con los de la guía.

## Cuentas

**Cuentas**, solo para el Administrador, fija quién usa la calculadora. Con una sola persona, escriba **Su nombre de usuario de Administrador** y una **Contraseña** y presione **Cambiar a uso en equipo**: la aplicación crea ese Administrador, enciende el inicio de sesión y lo deja dentro. **Volver a una persona** apaga el inicio de sesión y cierra todas las sesiones. En **Personas**, el **Rol** y la casilla **Activo** de cada persona cambian al momento, y **Fijar contraseña** pide una contraseña nueva. Quitar **Activo**, o una contraseña nueva, cierra la sesión de esa persona. Para agregar a alguien, escriba un **Nombre de usuario**, una **Contraseña** y un **Rol** (Creador si no elige otro), y presione **Agregar persona**. Un nombre de usuario lleva de 2 a 40 letras, dígitos, puntos, guiones o guiones bajos, y no debe estar en uso; una contraseña tiene al menos 10 caracteres. No se borra a nadie, y la calculadora siempre conserva un Administrador activo.

## Dónde quedan sus datos

La configuración, las cuentas y los resultados guardados quedan en la base de datos de la calculadora, en la computadora donde corre su servidor; las exportaciones son archivos que usted descarga. La última orden de la respuesta rápida, y el idioma, las unidades, el modo oscuro, la animación y el interruptor de la guía, quedan en este navegador. La orden que **Planear una orden** conserva al pasar entre pestañas queda solo en la página abierta. Nada se envía a ningún otro lugar. En la demostración pública, lo que usted escribe va al servidor de la demostración; en el servidor gratuito de la demostración, que pierde su disco cuando entra en reposo, se reinicia o se vuelve a desplegar, sus cálculos y su última orden se guardan solo hasta entonces, y no los ven otros visitantes; la configuración se cambia solo para su propio cálculo.
