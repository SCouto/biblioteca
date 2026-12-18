#!/usr/bin/env python3
"""Convierte un CSV en un .js que libros.html carga con <script> (desde file:// no puede leer el CSV).
Uso: python3 csv-a-js.py libros.csv   ->  escribe libros.js al lado.
Volver a ejecutarlo tras editar el CSV: libros.html importará los cambios al abrirse."""
import json, pathlib, sys
src = pathlib.Path(sys.argv[1])
csv = src.read_text(encoding='utf-8-sig')
out = src.with_suffix('.js')
out.write_text('(window.LIBROS_FUENTES = window.LIBROS_FUENTES || []).push({ nombre: %s, csv: %s });\n'
               % (json.dumps(src.name), json.dumps(csv, ensure_ascii=False)), encoding='utf-8')
print('Escrito', out)
