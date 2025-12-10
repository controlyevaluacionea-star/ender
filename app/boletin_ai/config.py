# boletin_ai/config.py

VOCABULARIO_MAESTRO = [
    # Nombres Propios (Mayúsculas)
    "Matemática", "Ambiente", "Ciencia", "Tecnología", "Sociales", "Arte",
    "Lengua", "Literatura", "Identidad", "Ciudadanía", "Geografía", "Historia",
    "Wayuunaiki", "Inglés", "Física", "Ajedrez", "Valores", "Patrimonio",
    "Venezuela", "Zulia", "Mara", "Bolívar", "Rodríguez", "Sucre", "Zamora",
    "Himno", "Nacional",
    
    # Comunes (Minúsculas para evitar errores de inserción)
    "contaminación", "ciclo", "agua", "aire", "estado", "cuerpo",
    "multiplicación", "problema", "matemático", "dígito", "locomotor",
    "aptitud", "extremidades", "deportivas", "instruccional", "números", "imágenes",
    "símbolos", "patrios", "naturales", "cuencas", "hidrográficas", "vida", "salud",
    "higiene", "cadena", "alimenticia", "animales", "terrestres", "acuáticos",
    "aéreos", "adición", "sustracción", "escritura", "lectura", "informe", "extinción",
    "representación", "conceptual", "gráfica", "evaluación", "compresiva"
]

TRANSFORMACIONES = {
    # --- TUS CORRECCIONES ESPECÍFICAS ---
    "Entona": "la entonación de",
    "Canta": "la interpretación vocal de",
    "Himno Nacional": "las notas del Himno Nacional",
    "Símbolos patrios": "el respeto hacia los símbolos patrios",
    "Fuente de vida": "la valoración de las fuentes de vida en",
    
    # --- MATEMÁTICA ---
    "Resuelve multiplicación": "la resolución de operaciones de multiplicación",
    "Resuelve problemas": "la resolución de problemas matemáticos",
    "Sentido numérico": "el desarrollo del sentido numérico",
    "Resuelve adición": "la resolución de ejercicios de adición",
    "Decodificación de números": "la decodificación de números",
    "Relaciones:": "el establecimiento de relaciones como",

    # --- AMBIENTE ---
    "Señalamiento de evidencias": "el señalamiento de evidencias de",
    "Identifica el ciclo": "la identificación del ciclo",
    "Identifica el estado": "la identificación de los estados",
    "Reconoce el cuidado": "el reconocimiento de la importancia del cuidado",
    "Representación conceptual": "la representación conceptual",
    "Evaluación compresiva": "la evaluación comprensiva",
    "Clasificación de los animales": "la clasificación de los animales",
    "Parte y ciclo": "las partes y el ciclo vital",

    # --- SOCIALES ---
    "Reconoce las principales cuencas": "el reconocimiento de las principales cuencas",
    "Identifica los símbolos": "la identificación de los símbolos",
    
    # --- LENGUA ---
    "Recursos literarios": "el uso de recursos literarios como",
    "Aspectos formales": "el respeto a los aspectos formales de la lengua escrita",
    "Identifica textos": "la identificación de textos instructivos",
    "Producción de informe": "la producción de informes",
    "Transcribe correctamente": "la transcripción correcta",
    "Dominio de la escritura": "el dominio de la escritura",

    # --- IDENTIDAD ---
    "Reconoce su Identidad": "el reconocimiento de su propia identidad",
    "Reconoce sus emociones": "el reconocimiento y gestión de sus emociones",
    "Identidad y autoconocimiento": "el fortalecimiento de la identidad y autoconocimiento",
    "Clasificación de acciones": "la clasificación de acciones",

    # --- OTROS ---
    "Reconoce los fenómenos": "el reconocimiento de los fenómenos naturales",
    "Identifica las partes": "la identificación de las partes",
    "Aptitud fisica": "la aptitud física",
    "Partes principales": "la identificación de las partes principales",
    "Acciones deportivas": "la ejecución de acciones deportivas",

    # --- GENÉRICOS ---
    "Identifica": "la identificación de",
    "Reconoce": "el reconocimiento de",
    "Resuelve": "la resolución de",
    "Señalamiento": "el señalamiento de",
    "Describe": "la descripción de",
    "Realizan": "la realización de",
    "Ejecuta": "la ejecución de",
    "Construcción": "la construcción de"
}

SINONIMOS = {
    "del agua": ["del vital líquido", "del recurso hídrico", "del mismo"],
    "el estudiante": ["él", "el alumno", "el niño/a"],
    "identificación": ["distinción", "reconocimiento"],
    "cuerpo": ["organismo", "esquema corporal"],
    "animales": ["seres vivos", "especies", "fauna"]
}

BANCO_FRASES = {
    "A_B": [
        "el estudiante ha logrado consolidar", "demuestra un dominio sólido en", 
        "se destaca notablemente por", "ha alcanzado exitosamente las competencias en",
        "evidencia gran apropiación de", "desarrolla con autonomía"
    ],
    "C": [ 
        "se encuentra en proceso de afianzar", "actualmente trabaja para reforzar", 
        "muestra avances progresivos, aunque requiere apoyo en", "continúa trabajando en el desarrollo de",
        "presenta dificultades para consolidar"
    ],
    "unir": [ ", así como", ", conjuntamente con", ", sumado a", ", integrando además", ", a la par de" ],
    "contraste": [ 
        ". No obstante, es necesario continuar reforzando", ". Sin embargo, se sugiere practicar con mayor constancia",
        ". Por otro lado, requiere acompañamiento para consolidar", ". A pesar de sus esfuerzos, debe repasar"
    ],
    "cierre_exito": [ 
        ". ¡Excelente trabajo!", ", demostrando gran compromiso.", 
        ". Su evolución es muy positiva.", ", evidenciando un alto nivel de desempeño."
    ],
    "cierre_proceso": [ 
        ". Con mayor práctica y apoyo logrará alcanzar las metas.", 
        ". Se sugiere mantener una rutina estricta de repaso en casa.", 
        ", siendo vital el apoyo continuo del representante.", 
        ". Invitamos a reforzar estos puntos diariamente."
    ]
}

CULTURAL = {
    "wayuunaiki": ["en la lengua originaria", "en su idioma materno"],
    "inglés": ["en el idioma extranjero"]
}

PREFIJOS = {
    "Wayuunaiki": "En la apropiación de su identidad cultural,",
    "Educación Física": "En el ámbito de la disciplina física,",
    "Identidad y Orientación": "En su formación personal y social,"
}