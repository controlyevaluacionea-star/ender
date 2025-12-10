# boletin_ai/utils.py
import re
import json

def reparar_json_mongo(texto_sucio):
    """
    Limpia ObjectId y errores de sintaxis comunes.
    """
    texto = re.sub(r'ObjectId\s*\(\s*"([^"]+)"\s*\)', r'"\1"', texto_sucio)
    texto = re.sub(r',\s*]', ']', texto)
    texto = re.sub(r',\s*}', '}', texto)
    return texto

def cargar_datos_seguros(texto_sucio):
    limpio = reparar_json_mongo(texto_sucio)
    return json.loads(limpio, strict=False)