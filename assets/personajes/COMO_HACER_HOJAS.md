# Cómo pedir la hoja de "caminar, golpe, victoria y derrota" de un personaje

El juego ya sabe usar estas poses, pero las fotos tienen que salir de la misma herramienta de imágenes con la que se hicieron las otras hojas (con la cara y la ropa reales del personaje). Cuando la tengas, guárdala en la carpeta del personaje con un nombre que tenga la palabra **caminar**, por ejemplo `assets/personajes/Dylan/caminar.jpg`, y corre `python herramientas/cortar_sprites.py`.

## Instrucción para la herramienta de imágenes (cópiala tal cual y cambia el nombre)

> Usa como referencia la hoja de personaje adjunta de **[NOMBRE]**. Crea una nueva hoja de sprites del mismo personaje, con exactamente la misma cara, peinado, ropa, colores, proporciones y estilo de dibujo (caricatura de videojuego, contorno negro, cuerpo completo).
>
> Formato obligatorio:
> - Imagen horizontal de 1536 × 1024 píxeles, **fondo blanco liso** (sin degradados, sin piso, sin sombras grandes).
> - Arriba a la izquierda, el nombre **[NOMBRE]** con la corona, igual que en la hoja de referencia.
> - **2 filas de 5 poses**, cada pose separada de las demás (que no se toquen), todas del mismo tamaño y mirando a la derecha.
> - Debajo de cada pose, una pastilla negra con letras blancas con su nombre.
>
> Fila 1 (caminar y golpe): **Caminar 1**, **Caminar 2**, **Caminar 3**, **Caminar 4** (un paso completo de caminata tranquila, brazos y piernas alternados, sin correr) y **Recibe golpe** (echado hacia atrás, gesto de dolor).
>
> Fila 2 (fin de la partida): **Victoria 1** (brazos arriba celebrando), **Victoria 2** (salto de alegría), **Victoria 3** (señal de pulgar o puño en alto), **Derrota 1** (cabizbajo, triste) y **Derrota 2** (sentado en el piso, derrotado).
>
> No cambies la cara ni la ropa del personaje. No agregues objetos, fondo ni texto adicional.

## Qué hace el juego con cada pose

| Pose | Nombre interno | Dónde se usa |
|---|---|---|
| Caminar 1-4 | `walk1`…`walk4` | Al empezar a moverse (antes de correr) en Plataformas y al caminar en Súper Bombas |
| Recibe golpe | `hurt` | Cuando un enemigo o una explosión le pega |
| Victoria 1-3 | `win1`…`win3` | Al ganar una ronda de Súper Bombas y al llegar a la bandera |
| Derrota 1-2 | `lose1`, `lose2` | Al perder la ronda o la partida |

Si un personaje todavía no tiene esta hoja, el juego usa lo más parecido que ya tiene (correr más despacio, mareo, baile o súper poder).
