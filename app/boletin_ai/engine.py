import random
import re
from difflib import get_close_matches
from . import config

class GeneradorBoletin:
    def __init__(self):
        self.historial_usados = []

    def _limpiar_historial(self):
        self.historial_usados = []

    def _seleccionar_sin_repetir(self, categoria):
        opciones = [f for f in config.BANCO_FRASES[categoria] if f not in self.historial_usados]
        if not opciones:
            self.historial_usados = [x for x in self.historial_usados if x not in config.BANCO_FRASES[categoria]]
            opciones = config.BANCO_FRASES[categoria]
        seleccion = random.choice(opciones)
        self.historial_usados.append(seleccion)
        return seleccion

    def _corrector_inteligente(self, texto):
        palabras = texto.split(" ")
        texto_corregido = []
        for palabra in palabras:
            limpia = palabra.strip(".,:;()")
            if limpia in config.VOCABULARIO_MAESTRO:
                texto_corregido.append(palabra)
                continue
            coincidencias = get_close_matches(limpia.lower(), [v.lower() for v in config.VOCABULARIO_MAESTRO], n=1, cutoff=0.85)
            if coincidencias:
                mejor = next(v for v in config.VOCABULARIO_MAESTRO if v.lower() == coincidencias[0])
                texto_corregido.append(palabra.replace(limpia, mejor))
            else:
                texto_corregido.append(palabra)
        return " ".join(texto_corregido)

    def _quitar_sujeto_redundante(self, texto):
        # Elimina "El estudiante", "Ella", etc. al inicio de la actividad
        patron = re.compile(r'^(el estudiante|el alumno|el niño|la niña|ella|él|el|la)\s+', re.IGNORECASE)
        return patron.sub("", texto)

    def _conjugador_emergencia(self, texto):
        texto_min = texto[0].lower() + texto[1:]
        palabra = texto.split(" ")[0].lower()
        
        # Si ya es un sustantivo abstracto, usar artículo directo
        if palabra.endswith("ción") or palabra.endswith("sión") or palabra.endswith("dad"):
            return "la " + texto_min
        if palabra.endswith("miento"):
            return "el " + texto_min
            
        # Si es verbo
        if len(palabra) > 4:
            if palabra.endswith("an"): return f"la acción de {palabra[:-2]}ar " + texto[len(palabra):]
            elif palabra.endswith("en"): return f"la acción de {palabra[:-2]}er " + texto[len(palabra):]
            
        return "el abordaje de " + texto_min

    def _procesar_cultura(self, texto, area):
        if area.lower() in config.CULTURAL:
            patron = re.compile(r'\ben\s+' + re.escape(area), re.IGNORECASE)
            if patron.search(texto): return patron.sub(random.choice(config.CULTURAL[area.lower()]), texto)
            patron_suelto = re.compile(re.escape(area), re.IGNORECASE)
            if patron_suelto.search(texto): return patron_suelto.sub(random.choice(config.CULTURAL[area.lower()]), texto)
        return texto

    def _limpiar_frase(self, texto, area):
        texto = texto.strip().rstrip(".,;")
        texto = texto.split("(")[0].strip() # Quitar paréntesis largos
        
        # 1. Limpieza Previa
        texto = self._quitar_sujeto_redundante(texto)
        texto = self._corrector_inteligente(texto)
        texto = self._procesar_cultura(texto, area)
        
        claves = sorted(config.TRANSFORMACIONES.keys(), key=len, reverse=True)
        for clave in claves:
            if texto.lower().startswith(clave.lower()):
                valor = config.TRANSFORMACIONES[clave]
                resto = texto[len(clave):].strip()
                
                # 2. Anti-Eco (borrar palabras repetidas en la unión)
                palabras_valor = valor.split()
                if palabras_valor:
                    ultima = palabras_valor[-1].lower()
                    if resto.lower().startswith(ultima): resto = resto[len(ultima):].strip()
                
                if resto.startswith(":"): resto = resto[1:].strip()
                return f"{valor} {resto}"
                
        return self._conjugador_emergencia(texto)

    def _aplicar_sinonimia(self, texto):
        for clave, opciones in config.SINONIMOS.items():
            if texto.count(clave) > 1:
                partes = texto.split(clave)
                nuevo = partes[0] + clave
                for i in range(1, len(partes) - 1):
                    nuevo += partes[i] + opciones[(i-1)%len(opciones)]
                nuevo += partes[-1]
                texto = nuevo
        return texto

    def _post_procesar_texto(self, texto):
        # Limpieza básica
        texto = texto.replace(" de de ", " de ").replace(" y y ", " y ")
        
        # Contracciones seguras
        texto = re.sub(r'\bde el\b', 'del', texto)
        texto = re.sub(r'\ba el\b', 'al', texto)
        
        texto = texto.replace(" :", ":").replace("  ", " ").replace("..", ".")
        texto = texto.replace(" ,", ",")
        
        texto = self._aplicar_sinonimia(texto)
        
        # Capitalización
        if texto: texto = texto[0].upper() + texto[1:]
        texto = re.sub(r'(\.\s+)([a-záéíóúñ])', lambda m: m.group(1) + m.group(2).upper(), texto)
        return texto

    def procesar_datos(self, datos):
        self._limpiar_historial()
        reportes_generados = {}
        
        areas_ordenadas = sorted(datos["areas_de_formacion"].keys())
        
        for area in areas_ordenadas:
            contenido = datos["areas_de_formacion"][area]
            if "primer_momento" not in contenido: continue
            
            fortalezas, debilidades = [], []
            for act in contenido["primer_momento"].get("actividades", []):
                nota = act.get("calificacion", "")
                if not nota: nota = "E"
                
                desc = act.get("descripcion", "")
                if nota and desc and len(desc) > 3:
                    frase = self._limpiar_frase(desc, area)
                    if frase not in fortalezas and frase not in debilidades:
                        if nota in ["A", "B"]: fortalezas.append(frase)
                        else: debilidades.append(frase)

            if not fortalezas and not debilidades: continue

            parrafo = []
            prefijo = config.PREFIJOS.get(area, "")
            
            if fortalezas:
                inicio = self._seleccionar_sin_repetir("A_B")
                cuerpo = ", ".join(fortalezas[:-1]) + " y " + fortalezas[-1] if len(fortalezas) > 1 else fortalezas[0]
                if prefijo: parrafo.append(f"{prefijo} {inicio} {cuerpo}")
                else: parrafo.append(f"{inicio[0].upper() + inicio[1:]} {cuerpo}")

            if debilidades:
                cuerpo = ", ".join(debilidades[:-1]) + " y " + debilidades[-1] if len(debilidades) > 1 else debilidades[0]
                if fortalezas:
                    conector = self._seleccionar_sin_repetir("contraste")
                    parrafo.append(f"{conector} {cuerpo}")
                else:
                    inicio = self._seleccionar_sin_repetir("C")
                    if prefijo: parrafo.append(f"{prefijo} {inicio} {cuerpo}")
                    else: parrafo.append(f"{inicio[0].upper() + inicio[1:]} {cuerpo}")

            texto_crudo = "".join(parrafo)
            cierre = self._seleccionar_sin_repetir("cierre_proceso") if debilidades else self._seleccionar_sin_repetir("cierre_exito")
            
            reportes_generados[area] = self._post_procesar_texto(f"{texto_crudo}{cierre}")
            
        return reportes_generados