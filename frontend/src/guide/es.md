## Para quién es esta guía

Esta guía es para el Usuario avanzado y el Administrador, quienes preparan la calculadora para los demás. Cada valor que usa un cálculo está en Configuración, en un perfil del sitio, y ahí se puede cambiar. Creador y Lector ven los mismos valores, solo para leer; las tarifas y los costos quedan ocultos para ellos.

Los métodos siguen la práctica publicada de salas de corte y se compararon con estudios y ejemplos publicados. Cada valor predeterminado es un punto de partida: cámbielo para que se ajuste a sus mesas, su cuadrilla y sus tiempos. Un valor marcado como estimado es una cifra inicial hasta que alguien lo tome con cronómetro en su sala.

## La respuesta rápida

La aplicación abre con una pregunta: ¿cuánto se tarda en cortar esta orden? En Lo que va a cortar, escriba el largo del trazo, las prendas por trazo y el nombre de la tela, una etiqueta que no cambia las cifras. Luego escriba las piezas de cada color, o divida un color por talla (las tallas se suman en un trazo), y elija para cuándo es, un turno de corte por día. La respuesta da las horas de corte, los turnos, tendidos y capas, la tela a surtir con sus rollos y las piezas a cortar. Lo demás sale del ejemplo y de la configuración del sitio: las cifras son las del planeador completo para la misma orden. Ver cómo se calcula muestra lo que usa y cada paso; Abrir el planeador completo abre esta orden en Planear un pedido. Al volver, ve su última orden, guardada en este navegador.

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

## Empiece con la orden de muestra

En la primera visita, Planear un pedido abre una orden de muestra, una sudadera de un caso de estudio publicado, con la guía paso a paso encendida. Mientras la muestra no cambie, conserva su ajuste publicado de 40 capas máximas; cambie cualquier valor y la orden es suya, y se aplica la configuración de su sitio. Cargar orden de muestra la trae de vuelta; borrar su propia orden, o quitar una línea, muestra Deshacer durante cinco segundos.

## Capture una orden

Un campo con estrella es obligatorio: artículo, color, tipo de tela, cantidad y perímetro por pieza, y además piezas por trazo y largo del trazo cuando tiene trazos, o tela por pieza cuando estima. Los demás campos son opcionales y muestran su valor predeterminado: perforaciones 0, paneles por pieza 1. La respuesta se actualiza mientras escribe; nada se guarda hasta que presiona Guardar resultado. Una línea que aún no está completa queda fuera, y la respuesta dice "al menos" hasta que lo esté. Puede pegar filas de una hoja de cálculo, y Enter en el último campo agrega una línea. El producto o estilo y una descripción son opcionales: dicen para qué son los números en la respuesta y en cada exportación, y son etiquetas: el cálculo no los usa. El tipo de tela es un nombre que usted escribe: dos nombres nunca comparten un tendido, y cada uno lleva sus rollos.

## Lea la respuesta

La respuesta son las horas de corte que toma esta orden con sus cuadrillas tal como están. El tamaño de las cuadrillas es fijo: una orden más grande toma más tiempo, nunca más personas. Debajo van los turnos de su duración de turno y la barra contra su horizonte de planeación, de 1 a 5 turnos. Pasado el horizonte, la página dice cuántas horas de corte más necesita la orden. Se nombra el recurso que marca el ritmo: la cuadrilla de corte, la cuadrilla de apoyo, los plotters, o las mesas cuando el reposo está encendido.

Las fichas siguen a la respuesta en el orden en que planea una sala de corte: si la orden cabe en el turno, la tela por entregar, los trazos por pedir, las personas y luego el costo. Después vienen el flujo, la tela por entregar, los trazos por pedir y su plan de tendido. Personas y minutos, el cálculo y la configuración que usó este cálculo empiezan plegados, para que la respuesta vaya primero: el cálculo se abre con Ver cómo se calculó, los demás con Mostrar, y cada uno se cierra con Ocultar; Ver el cálculo, o un paso del flujo, abre lo que señala. Plegados, los minutos muestran sus dos totales y la configuración dice cuántos valores son estimados; la configuración se abre sola cuando un ajuste se cambió solo para esta corrida.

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

Cada tendido es un poco más largo que su trazo: largo del tendido = (largo del trazo) + (((2 extremos) × (margen por extremo)) ÷ (36 in por yd)). Tela = (capas en total) × (largo del tendido), y rollos = redondeo hacia arriba de ((tela) ÷ (largo del rollo)), por tela y color. En el ejemplo de arriba, (80) × (8.055556) = 644.44 yd, y 644.44 ÷ 150 redondeado hacia arriba da 5 rollos.

## Trazos: el plan de tendidos

Cada trazo se repite hasta cortar todas las piezas: repeticiones del trazo = redondeo hacia arriba de ((cantidad) ÷ (piezas por trazo)). Las repeticiones se reparten en tan pocos tendidos como permiten las capas máximas: tendidos = redondeo hacia arriba de ((repeticiones del trazo) ÷ (capas máximas)), y capas por tendido = redondeo hacia arriba de ((repeticiones del trazo) ÷ (tendidos)).

## Tallas en un mismo trazo

Las líneas de una misma tela y color que nombran el mismo trazo compartido se cortan de un solo trazo, cada talla con sus propias piezas por trazo. Dé el largo del trazo en una de ellas. El trazo se repite tantas veces como lo pida su talla más exigente: repeticiones del trazo = el mayor de (las repeticiones de cada línea); las demás tallas salen con algunas piezas de más. Trazos por pedir muestra cada trazo con sus tallas, juegos, copias, color y capas.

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

Para una cotización, dé la tela por pieza en lugar de un trazo. La calculadora busca un plan de tendidos que quepa en la mesa y en las capas máximas, con los menos tendidos que encuentra; si dos planes empatan en tendidos, prefiere más capas por tendido, o tendidos más cortos si elige eso, y prefiere 16 capas o más donde los tendidos lo permiten. Con Mantener junta la familia de estilos encendido, un tendido lleva un solo estilo. El largo del trazo es entonces (piezas por capa) × (tela por pieza).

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

## Personas y minutos

Tendido = (capas en total) × ((minutos fijos por capa) + ((minutos por yarda) × (largo del tendido))). Corte = (tendidos) × (piezas por trazo) × (((perímetro) × (minutos por pulgada)) + ((perforaciones) × (minutos por perforación))). Bultos y etiquetado cuenta cada bulto una vez; con etiqueta por pieza suma un tiempo por pieza. La cuadrilla de corte tiende, carga los rollos y corta: minutos de la cuadrilla de corte = (tendido) + (carga de rollos) + (corte). La cuadrilla de apoyo hace lo demás: minutos de la cuadrilla de apoyo = (bultos y etiquetado) + (manejo del plotter), más la hechura de trazos cuando está encendida. Con una cuadrilla de apoyo de 0, la cuadrilla de corte lo carga todo. La sección de personas y su ficha dan las horas de trabajo de las cuadrillas en la orden: horas de trabajo de las cuadrillas = ((minutos de la cuadrilla de corte) + (minutos de la cuadrilla de apoyo)) ÷ (60); en el ejemplo de arriba, ((433.9493) + (49.992)) ÷ (60) = 8.0657 h.

## Costo

El Usuario avanzado y el Administrador ven el costo: los minutos de cada actividad ÷ 60 × su tarifa, más el papel de trazos, y luego costo por pieza = (costo de la orden) ÷ (piezas cortadas).

## Configuración para el Usuario avanzado y el Administrador

La planta tiene un solo juego de valores de corte para toda tela: capas máximas (32 de forma predeterminada, de 1 hasta 500), largo del rollo, ancho útil, margen en cada extremo, tiempo de reposo, el margen de empalme (apagado de forma predeterminada) y la tolerancia de sobreproducción, que un artículo puede fijar para sí. El tipo de tela no elige ninguno. Cada cambio guardado crea una nueva versión de la configuración, que queda en el historial con su nota, y cada resultado conserva la versión que usó. Un valor cambiado solo para una corrida queda marcado en el resultado y regresa cuando la vuelve a calcular.

## Exportaciones

Un resultado guardado se exporta como reporte PDF, libro de Excel, tablas CSV y un archivo de entrega para otra aplicación. Cada cifra del libro es una fórmula sobre su hoja de Entradas: cambie una entrada ahí y todas las hojas la siguen. Los reportes muestran la hora en su propia zona horaria. El archivo de entrega lleva solo minutos y cantidades, nunca tarifas ni costos. Las tablas completas siguen el orden de la respuesta: capacidad, tela y rollos, los trazos (lista de trazos, tendidos y líneas de la orden), minutos, costo, y al final los ajustes que usó esta corrida y los avisos.
