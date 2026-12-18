# Granada que no te contaron

Reels de historias reales de Granada en animación 3D (formato vertical 1080×1920), generados **entera con código** con Python sobre la API de Blender (`bpy`): la Alhambra, los personajes, los objetos, las cámaras con cortes y el render.

El primer reel, *El cabo que salvó la Alhambra*, tiene 12 planos y portada.

## Qué hace

- **La Alhambra en bloques sobre su colina** (`alhambra.py`): murallas almenadas, Torre de Comares, Torre de la Vela con bandera, Torre de los Siete Suelos (entera o rota), Puerta de la Justicia, Palacio de Carlos V, cipreses, la ciudad abajo y Sierra Nevada al fondo.
- **Personajes y objetos procedurales** (`personajes.py`, `props.py`, `placa.py`) con poses y expresiones.
- **Kit del proyecto** (`kit.py`): cielos, mallas de bloques fusionadas, animación por tiempo (segundos → fotogramas), cámaras con cortes y render de clips o fotos fijas.
- **Planos del reel** (`shots_reel1.py`): cada plano se renderiza por separado. La composición deja libre el tercio superior para el título y la franja central-baja para los subtítulos.
- **Vista previa o final**: por defecto 540×960 para revisar rápido; con `FINAL=1`, 1080×1920 a calidad completa.

## Tecnologías

Python 3 · API de Blender (`bpy`, `bmesh`, `mathutils`) · Blender con EEVEE

## Cómo se usa

```bat
cd blender
blender -b -P shots_reel1.py -- s03            :: un plano (clip + foto clave)
blender -b -P shots_reel1.py -- s03 --still    :: solo la foto clave
blender -b -P shots_reel1.py -- portada
set FINAL=1                                    :: calidad final 1080x1920
```

Los `.blend` y los vídeos renderizados no están en el repositorio; se generan con los scripts.

## Autor

Iván Jiménez Ruiz · [LinkedIn](https://www.linkedin.com/in/iv%C3%A1n-jim%C3%A9nez-ruiz-a1771226a)
