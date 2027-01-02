# kit/domino3d: dominós hiperrealistas (Blender)
    pip install --break-system-packages bpy numpy scipy pillow
    python3 scene.py cfg.json OUT sim              # 2 s: nº de fichas, duración y caída de la última
    python3 scene.py cfg.json OUT still 20,90,190,215,250,300   # ~10 s por fotograma
    nohup python3 scene.py cfg.json OUT render > r.log 2>&1 &   # ~55 min con 2 CPU; reanudable (salta los hechos)
    python3 make.py cfg.json OUT salida.mp4        # sonido, rótulos y 1080x1920 (~2 min)
El render hace primero 1 de cada 4 fotogramas: a los ~14 min ya se puede revisar el movimiento entero.

## Parámetros del json (los que faltan toman el valor por defecto)
- h0_m, goal_m: tamaño inicial y meta en metros. ratio 1.5. La cantidad de fichas se calcula sola: la primera que llega o pasa de goal_m.
- material: pine, oak, walnut, white (maderas), marble, black (mármol negro con vetas doradas), concrete.
- hdri: apartment bridge city dawn esplanade forest hall lab lobby night park sky studio sunrise sunset venice warehouse workshop (CC0, Poly Haven vía @pmndrs/assets) o los de Blender con prefijo bl_ (bl_courtyard, bl_interior...). hdri_rot gira el fondo (grados), light la intensidad, exposure la exposición, sun añade sol.
- prop: cans (latas), barrels (bidones), blocks (cubos); rows filas; prop_colors, prop_h, prop_mass.
- floor: [[oscuro],[claro]] en RGB lineal; floor_rough brillo.
- beat: segundos por ficha (0,40-0,50); t_start; tail: segundos tras tocar la última; gscale: gravedad (1,5 para fichas de 7 m, para que no caiga demasiado lenta).
- line1, line2, endline, accent: rótulos. seed cambia vetas, colores y caída.

## Lo aprendido
- Duración total 12-15 s: con más de 20 fichas, bajar beat a 0,38-0,40.
- Comprobar en «sim» que la última acaba cerca de 90° (si se queda por encima de 100° o por debajo de 75°, cambiar seed, prop_mass o rows).
- Los fondos son de 512 px: quedan bien porque van desenfocados. Mirar un fotograma del principio y otro del final: el fondo cambia al girar la cámara.
- bridge y hall dejan formas raras detrás; esplanade, workshop y warehouse quedan muy bien; venice da luz azul.
- Primer vídeo completo (26-dic): 320 fotogramas, 61 min de render a 540x960 y 10 muestras; ampliado a 1080x1920 se ve bien.
- YouTube pide marcar «contenido alterado o sintético» si parece real, y Windsor no tiene esa opción: la descripción debe decir siempre «3D computer simulation (CGI), not real footage.»
- 27-dic (latas, nogal, warehouse): 4 mm → 13,3 m, 21 fichas, beat 0,39, gscale 1,7, seed 5 → la última acaba a ~94°. 317 fotogramas en ~60 min (~11 s/fotograma a 540x960, 10 muestras). Los stills de prueba tardan 8-14 s. Hay que lanzar el render antes de las 07:25 para llegar a la cola de las 08:55.
- make.py admite ahora "swell": [f0, f1] (subida grave antes del golpe) y "chord": [frecuencias] (acorde tras el golpe), para variar el sonido entre vídeos; "room"/"wet" cambian la sala.
- Si el rótulo final no sale (make.py imprime «final» > duración), "hold": s congela el último fotograma; mejor subir "tail" a ~5,5 antes del render.
- Probar el audio sin esperar al render: sed -n '1,/wavfile.write/p' make.py > aud.py; python3 aud.py cfg OUT x
- 29-dic (mármol negro, forest, bloques): 5 mm → 37 m, 23 fichas, beat 0,38, gscale 2,0. Con "blocks" la última se quedaba a ~62°: con prop_h 0,4 y prop_mass 0,3 acaba a ~95° (prop_h es lo que más influye). Stills a ~5 s con 10 muestras; render con samples 16 ≈ 7-8 s/fotograma (325 fotogramas ≈ 42 min).
- El HDRI «sunset» es una plaza real reconocible (Venecia): NO usarlo (norma de lugares reales). forest queda muy bien y genérico.
- Lanzar el render con setsid nohup ... < /dev/null & disown: con nohup a secas el tiempo límite del comando lo mata (es reanudable).
- Ojo: comprobar json.dump(c, open(p, 'w')) al editar configs; si falla, el render sale con el config viejo.
- 31-dic (muro de ladrillos, roble, park): nuevo prop "wall" = muro de ladrillo a tresbolillo de canto a la cadena (rows filas, cols ladrillos por fila, brick_t grosor/altura de la última ficha; prop_rough para ladrillo mate). 3 mm → 10 m, 21 fichas, beat 0,39, gscale 1,7, prop_h 0,72, prop_mass 0,25, seed 3 → la última atraviesa el muro y acaba a 90°. El muro se ve entero hacia el fotograma ~222 y cae en ~1 s.
- «workshop» es otra nave con grúa amarilla, casi igual que warehouse: no sirve para variar. «park» (exterior, césped y cielo) va bien con hdri_rot 20 + sun 3 + exposure 0,15 + light 0,8; sin sol queda todo azul y a contraluz con hdri_rot 200.
- Render 31-dic: samples 14, ~9 s/fotograma (331 fotogramas ≈ 50 min). Lanzado a las 07:18.
- 02-ene (100 m, pino, sunrise, bidones): 1 cm → 112 m, 24 fichas, beat 0,36. Con fichas de 100 m la última cae muy lenta: gscale 2,2 la dejaba a 77° al final; con gscale 4,5 y tail 5,6 acaba a ~92°. hold 2,5 alarga el final. Cámara al otro lado con az0 -44 / az1 -126 (funciona bien). «sunrise» = descampado con torres eléctricas desenfocadas, genérico y bonito.
- Ese día la máquina iba el doble de lenta (samples 14 → 18,6 s/fotograma; stills 11-20 s). Con samples 8 bajó a ~9,5 s/fotograma (350 fotogramas ≈ 55 min) sin que se note tras el denoiser. Medir en los 10 primeros y bajar samples si pasa de 11 s.
