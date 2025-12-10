import reflex as rx
import os
import asyncio
from typing import TypedDict, List, Dict, Any, Optional, Union
import logging
from app.states.auth_state import AuthState
from pymongo import MongoClient
import time

# --- Conexión a la Base de Datos ---
try:
    # Aumentar el timeout y hacerlo configurable puede ayudar en redes lentas.
    timeout_ms = int(os.getenv("MONGO_TIMEOUT_MS", "10000"))
    mongo_uri = os.getenv("MONGO_URI", "mongodb+srv://ender:ender2024@cluster0.oarsibs.mongodb.net/")
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=timeout_ms)
    client.server_info() 
    db = client["enderavila"]
    collection_estudiantes = db["2025-2026"]
    collection_docentes = db["docentes"]
    collection_grades = db["grades"]
    collection_calificaciones_inic_prim = db["calificaciones_inic_prim"]
    collection_calificaciones_lapsos = db["calificaciones_lapsos"]
    logging.info("Conexión a MongoDB exitosa.")
except Exception as e:
    logging.error(f"Error al conectar a MongoDB: {e}")
    collection_estudiantes = None
    collection_docentes = None
    collection_calificaciones_inic_prim = None
    collection_grades = None
    collection_calificaciones_lapsos = None

GRADE_MAP = {
    "Grupo 1": 1, "Grupo 2": 2, "1er Grado": 3, "2do Grado": 4,
    "3er Grado": 5, "4to Grado": 6, "5to Grado": 7, "6to Grado": 8,
    "1er Año": 9, "2do Año": 10, "3er Año": 11, "4to Año": 12, "5to Año": 13,
}

AREAS_PRIMARIA = [
    "Matematica",
    "Ambiente, Ciencia y Tecnología",
    "Ciencias Sociales y Arte",
    "Lengua, Comunicación y Literatura",
    "Identidad y Orientación",
    "Educación En Valores",
    "Wayuunaiki",
    "Inglés",
    "Educación Física",
]

REVERSE_GRADE_MAP = {str(v): k for k, v in GRADE_MAP.items()}


class Assignment(TypedDict):
    subject: str
    grade: str
    section: str

class TeacherData(TypedDict):
    first_name: str
    last_name: str
    email: str
    role: str
    assignments: list[Assignment]

class Activity(TypedDict):
    id: str
    description: str
    date: str

class Student(TypedDict):
    _id: str
    nombre_completo: str
    cedula: Optional[str]
    grades: dict[str, str]
    average_display: str 
    average_numeric: float

class MainState(rx.State):
    """Manage the main dashboard state."""

    current_view: str = "gradebook"
    sidebar_collapsed: bool = True
    is_loading: bool = False
    teacher_data: Optional[TeacherData] = None
    mobile_sidebar_open: bool = False

    @rx.event
    def toggle_mobile_sidebar(self):
        """Toggle the mobile sidebar's open state."""
        self.mobile_sidebar_open = not self.mobile_sidebar_open
    
    
    area_options: List[str] = []
    grade_options: List[str] = []
    section_options: List[str] = []

    selected_area: str = ""
    selected_grade: str = ""
    selected_section: str = ""
    selected_momento: str = "primer_momento"
    students: List[Student] = []
    is_loading_students: bool = False
    activities: List[Activity] = []
    show_add_activity_dialog: bool = False
    pending_grades: Dict[str, Dict[str, str]] = {}
    new_activity_description: str = ""
    new_activity_date: str = ""
    editing_activity: Optional[Activity] = None

    show_delete_confirmation: bool = False
    activity_to_delete: Optional[Activity] = None
    dragged_student_id: str = ""

    @rx.var
    def show_grade_selector(self) -> bool:
        return len(self.grade_options) > 0

    @rx.var
    def show_section_selector(self) -> bool:
        return len(self.section_options) > 0

    @rx.var
    def main_content_class(self) -> str:
        """Returns the class for the main content."""
        return "flex-1 flex flex-col min-w-0 h-screen"

    @rx.var
    def sidebar_class(self) -> str:
        """Returns the class for the sidebar."""
        base_classes = "bg-white border-r border-gray-200 flex flex-col transition-all duration-300 ease-in-out h-full"
        
        # Desktop classes (always visible, width depends on collapsed state)
        desktop_classes = rx.cond(
            self.sidebar_collapsed,
            "lg:w-8 flex-grow-0 flex-shrink-0",  # Collapsed width + flex control
            "lg:w-72 flex-grow-0 flex-shrink-0",  # Expanded width + flex control
        )

        # Mobile classes (hidden by default, w-72 when open, translates in/out)
        mobile_classes = rx.cond(
            self.mobile_sidebar_open,
            "w-72 translate-x-0 shadow-2xl",  # Mobile open
            "w-72 -translate-x-full",          # Mobile closed
        )
        
        return f"{base_classes} {desktop_classes} {mobile_classes}"


    @rx.var
    def activity_dialog_title(self) -> str:
        """Devuelve el título del diálogo de actividad."""
        return "Editar Actividad" if self.editing_activity else "Añadir Nueva Actividad"

    @rx.var
    def activity_dialog_button_text(self) -> str:
        """Devuelve el texto del botón de confirmación del diálogo."""
        return "Guardar Cambios" if self.editing_activity else "Añadir Actividad"

    @rx.var
    def teacher_department_name(self) -> str:
        """Determines the teacher's department name based on their assignments."""
        if not self.teacher_data or not self.teacher_data.get("assignments"):
            return ""
        
        is_media = any(int(a.get("grade", 0)) >= 9 for a in self.teacher_data["assignments"])

        if is_media:
            return "Educación Media General"
        else:
            return "Educación Inicial y Primaria"

    @rx.var
    def is_literal_grading(self) -> bool:
        """Check if the selected grade uses literal grading (A, B, C, D, E)."""
        if self.selected_grade:
            grade_numeric = GRADE_MAP.get(self.selected_grade)
            if grade_numeric:
                return grade_numeric < 9  # Grados 1-8 (Primaria) usan literales
        return False

    def _compute_average(self, grades: dict[str, str]) -> tuple[str, float]:
        valid_grades = []
        for grade_str in grades.values():
            if not grade_str: continue
            clean_str = str(grade_str).strip().replace(",", ".")
            if clean_str == "" or clean_str == "-": continue
            try:
                val = float(clean_str) 
                if 0 <= val <= 20: valid_grades.append(val)
            except ValueError:
                continue 
        
        if not valid_grades:
            return "-", 0.0
            
        avg = sum(valid_grades) / len(valid_grades)
        rounded_avg = int(round(avg))
        return str(rounded_avg), avg

    @rx.event
    def set_grade(self, cedula: str, activity_id: str, grade: str):
        for student in self.students:
            if student["cedula"] == cedula:
                grade = grade.upper()
                # Validar la entrada de la calificación
                if self.is_literal_grading:
                    if grade not in ["A", "B", "C", "D", "E", ""]:
                        return  # Ignorar entrada inválida
                else:
                    if grade:
                        try:
                            grade_val = int(grade)
                            if not (0 <= grade_val <= 20):
                                return # Ignorar si está fuera de rango
                        except ValueError:
                            return # Ignorar si no es un número
                
                student["grades"][activity_id] = grade
                break # Salir del bucle una vez que el estudiante es encontrado y actualizado
            if student["cedula"] == cedula: # Find student by cedula from UI
                student["grades"][activity_id] = grade
                display, numeric = self._compute_average(student["grades"])
                student["average_display"], student["average_numeric"] = display, numeric
                break
        
        # Marcar la calificación como pendiente para guardado
        if cedula not in self.pending_grades:
            self.pending_grades[cedula] = {}
        self.pending_grades[cedula][activity_id] = grade

    @rx.event
    def set_dragged_student_id(self, student_id: str):
        self.dragged_student_id = student_id

    @rx.event
    def reorder_students(self, dragged_id: str, target_id: str):
        """Reordena la lista de estudiantes."""
        if dragged_id == target_id or not dragged_id or not target_id:
            return
        dragged_idx = -1
        target_idx = -1
        for i, s in enumerate(self.students):
            if s["cedula"] == dragged_id:
                dragged_idx = i
            if s["cedula"] == target_id:
                target_idx = i
        if dragged_idx != -1 and target_idx != -1:
            student = self.students.pop(dragged_idx)
            self.students.insert(target_idx, student)

    @rx.event
    def calculate_average(self, student: Student):
        """Calcula el promedio para la UI (escala 0-100)."""
        total = 0.0
        count = 0
        for grade in student["grades"].values():
            if grade is not None:
                total += float(grade)
                count += 1
        
        avg = (total / count) if count > 0 else 0
        if avg == int(avg):
            student["average"] = str(int(avg))
        else:
            student["average"] = f"{avg:.2f}".replace(".", ",")
    def toggle_sidebar_collapse(self):
        """Toggle the sidebar collapsed state (for desktop)."""
        self.sidebar_collapsed = not self.sidebar_collapsed
    def set_view(self, view_name: str):
        """Set the current dashboard view and close sidebar on mobile."""
        self.current_view = view_name


    @rx.event
    def set_selected_area(self, area: str):
        """Set the selected subject and update available sections."""
        self.selected_area = area
        self.selected_grade = ""
        self.grade_options = []
        self.selected_section = ""
        self.section_options = []
        self.students = []
        self.activities = []
        if self.teacher_data:
            # Filtrar grados basados en la materia seleccionada
            grades = {
                REVERSE_GRADE_MAP.get(a["grade"])
                for a in self.teacher_data["assignments"] 
                if a["subject"] == area and REVERSE_GRADE_MAP.get(a["grade"])
            }
            self.grade_options = sorted(list(grades), key=lambda g: GRADE_MAP.get(g, 0))

    @rx.event
    def set_selected_grade(self, grade: str):
        """Set the selected grade and update section options."""
        self.selected_grade = grade
        self.selected_section = ""
        self.section_options = []
        self.students = []
        if self.teacher_data:
            # Filtrar secciones basadas en materia y grado
            sections = {
                a["section"] for a in self.teacher_data["assignments"]
                if a["subject"] == self.selected_area and REVERSE_GRADE_MAP.get(a["grade"]) == grade
            }
            self.section_options = sorted(list(sections))

    @rx.event
    def set_selected_section(self, section: str):
        """Set the selected section and clear students."""
        self.selected_section = section
        self.students = []
        self.activities = []

    @rx.event
    def set_selected_momento(self, momento: Union[str, list[str]]):
        """Establece el momento (lapso) seleccionado y recarga los datos."""
        if isinstance(momento, str):
            # Estandarizar los nombres de los momentos
            momento_map = {
                "1er Momento": "primer_momento",
                "2do Momento": "segundo_momento",
                "3er Momento": "tercer_momento",
            }
            self.selected_momento = momento_map.get(momento, "primer_momento")
            # Forzar recarga de estudiantes para reflejar las notas del nuevo momento
            return self.load_students()

    @rx.event
    async def load_students(self):
        if not self.selected_area or not self.selected_grade or not self.selected_section:
            return
        self.is_loading_students = True
        yield

        if collection_estudiantes is None or collection_calificaciones_lapsos is None:
            logging.error("No se pueden cargar estudiantes, no hay conexión a la DB.")
            self.is_loading_students = False
            return

        try:
            grade_numeric = GRADE_MAP.get(self.selected_grade)
            if not grade_numeric:
                raise ValueError("Grado seleccionado no es válido.")

            student_query = {
                "estudiante_grado": grade_numeric,
                "estudiante_seccion": self.selected_section,
            }
            student_docs = list(collection_estudiantes.find(student_query))
            await asyncio.sleep(0.5) # Simular carga de red

            # --- LÓGICA PARA PRIMARIA (calificaciones_inic_prim) ---
            if self.is_literal_grading:
                # Obtener CIs de los estudiantes cargados
                student_cedulas = [doc.get("estudiante_cedula") for doc in student_docs if doc.get("estudiante_cedula")]
                
                # Buscar todos los documentos de calificación de primaria para esos estudiantes
                calificaciones_query = {"estudiante_cedula": {"$in": student_cedulas}}
                calificaciones_docs = {doc["estudiante_cedula"]: doc for doc in collection_calificaciones_inic_prim.find(calificaciones_query)}

                loaded_students = []
                all_activities = {}

                for doc in student_docs:
                    student_cedula = doc.get("estudiante_cedula")
                    if not student_cedula: continue

                    calificaciones_doc = calificaciones_docs.get(student_cedula)
                    
                    # Asegurar que el documento de calificaciones exista
                    if not calificaciones_doc:
                        calificaciones_doc = {} # Empezar con un doc vacío si no hay registro

                    # Si no existe el documento de calificación para el estudiante, créalo.
                    if not calificaciones_doc:
                        new_calif_doc = {
                            "estudiante_cedula": student_cedula,
                            "grado": str(grade_numeric),
                            "seccion": self.selected_section,
                            "areas_de_formacion": {area: {} for area in AREAS_PRIMARIA},
                            "resumen_actuacion": {
                                "fortalezas": "",
                                "a_reforzar": "",
                                "recomendaciones": ""
                            }
                        }
                        collection_calificaciones_inic_prim.insert_one(new_calif_doc)
                        calificaciones_docs[student_cedula] = new_calif_doc
                        calificaciones_doc = new_calif_doc

                    calificaciones_doc = calificaciones_docs.get(student_cedula)
                    student_grades = {}

                    if calificaciones_doc and self.selected_area in calificaciones_doc.get("areas_de_formacion", {}) and self.selected_momento in calificaciones_doc["areas_de_formacion"][self.selected_area]:
                        momento_data = calificaciones_doc["areas_de_formacion"][self.selected_area][self.selected_momento]
                        for act in momento_data.get("actividades", []):
                            if not isinstance(act, dict) or "id" not in act: continue
                            act_id = act["id"]
                            student_grades[act_id] = str(act.get("calificacion", ""))
                            if act_id not in all_activities:
                                all_activities[act_id] = Activity(id=act_id, description=act.get("descripcion", "Actividad"), date=act.get("fecha", ""))
                    
                    first_name = doc.get('estudiante_nombres', '').split(' ')[0]
                    first_last_name = doc.get('estudiante_apellidos', ' ').split(' ')[0]
                    student_for_state: Student = {
                        "_id": str(doc["_id"]),
                        "nombre_completo": f"{first_name} {first_last_name}".strip(),
                        "cedula": student_cedula,
                        "grades": student_grades
                    }
                    # Para primaria, el promedio no se calcula de la misma manera, se deja en blanco.
                    student_for_state["average_display"] = "-"
                    student_for_state["average_numeric"] = 0.0
                    loaded_students.append(student_for_state)

            else:
                # La lógica existente para media se mantiene aquí
                loaded_students = []
                all_activities = {}

                # 1. Obtener todos los estudiantes del grado/sección
                for doc in student_docs:
                    student_cedula = doc.get("estudiante_cedula")
                    if not student_cedula: continue

                    student_grades = {}

                    calificaciones_doc = collection_calificaciones_lapsos.find_one({
                        "estudiante_cedula": student_cedula,
                        "materia": self.selected_area,
                        "grado": grade_numeric,
                        "seccion": self.selected_section,
                    })
                    if calificaciones_doc and self.selected_momento in calificaciones_doc:
                        momento_data = calificaciones_doc[self.selected_momento]
                        for act in momento_data.get("actividades", []):
                            if not isinstance(act, dict) or "id" not in act:
                                continue
                            act_id = act["id"]
                            student_grades[act_id] = str(act.get("calificacion", ""))
                            if act_id not in all_activities:
                                all_activities[act_id] = Activity(id=act_id, description=act.get("descripcion", "Actividad"), date=act.get("fecha", ""))
                    
                    first_name = doc.get('estudiante_nombres', '').split(' ')[0]
                    first_last_name = doc.get('estudiante_apellidos', ' ').split(' ')[0]
                    student_for_state: Student = {
                        "_id": str(doc["_id"]),
                        "nombre_completo": f"{first_name} {first_last_name}".strip(),
                        "cedula": student_cedula,
                        "grades": student_grades
                    }
                    display, numeric = self._compute_average(student_grades)
                    student_for_state["average_display"] = display
                    student_for_state["average_numeric"] = numeric
                    loaded_students.append(student_for_state)
            
            # Ordenar estudiantes por cédula de forma numérica ascendente
            def get_cedula_numeric(cedula_str: str) -> int:
                if not cedula_str:
                    return 0
                # Extrae solo los dígitos de la cédula para una comparación numérica
                numeric_part = "".join(filter(str.isdigit, cedula_str))
                return int(numeric_part) if numeric_part else 0

            loaded_students.sort(key=lambda s: get_cedula_numeric(s.get("cedula", "")))

            # Ordenar actividades por fecha (opcional, pero recomendado)
            sorted_activities = sorted(all_activities.values(), key=lambda x: x.get('date', ''))
            
            # Reconstruir el diccionario de actividades en el orden correcto
            all_activities = {act['id']: act for act in sorted_activities}

            # 4. Asegurar que todos los estudiantes tengan un espacio para cada actividad
            for s in loaded_students:
                for act_id in all_activities:
                    if act_id not in s["grades"]:
                        s["grades"][act_id] = ""

            self.activities = list(all_activities.values())
            self.students = loaded_students
        except Exception as e:
            logging.error(f"Error al cargar y procesar estudiantes: {e}")
            self.students = []
        finally:
            self.is_loading_students = False

    @rx.event
    async def load_dashboard_data(self):
        """Carga datos del docente desde la DB."""
        self.is_loading = True
        yield
        try:
            auth_state = await self.get_state(AuthState)
            user = auth_state.user

            if not user or 'email' not in user:
                logging.debug("No hay usuario autenticado para cargar datos del docente.")
                self.is_loading = False
                return

            if collection_docentes is None:
                logging.error("No se puede cargar datos del docente, no hay conexión a la DB.")
                self.is_loading = False
                return

            teacher_doc = collection_docentes.find_one({"email": user['email']})

            if teacher_doc:
                assignments = [
                    Assignment(subject=a["area"], grade=a["grado"], section=a["seccion"])
                    for a in teacher_doc.get("asignaciones", [])
                ]
                self.teacher_data = TeacherData(
                    first_name=teacher_doc.get("nombres", ""),
                    last_name=teacher_doc.get("apellidos", ""),
                    email=teacher_doc.get("email", ""),
                    role=teacher_doc.get("rol", "docente"),
                    assignments=assignments,
                )
                # Poblar las opciones de materias
                areas = {a["subject"] for a in assignments}
                self.area_options = sorted(list(areas))
            else:
                logging.warning(f"No se encontró un docente con el email: {user['email']}")
                self.teacher_data = None
                self.area_options = []

        except Exception as e:
            logging.error(f"Error loading teacher data: {e}")
        finally:
            self.is_loading = False

    @rx.event
    def toggle_add_activity_dialog(self, open: bool):
        """Muestra u oculta el diálogo para añadir una actividad."""
        self.show_add_activity_dialog = open
        # Limpia los campos del formulario si se cierra el diálogo
        if not open:
            self.new_activity_description = ""
            self.new_activity_date = ""
            self.editing_activity = None # Resetea el modo edición

    async def _recalculate_and_save_average(self, cedula: str):
        """Función de ayuda para recalcular y guardar el promedio de un momento para un estudiante."""
        student_state = next((s for s in self.students if s["cedula"] == cedula), None)
        if not student_state: return

        # Recalcular promedio localmente
        display, numeric = self._compute_average(student_state["grades"])
        student_state["average_display"], student_state["average_numeric"] = display, numeric

        # Guardar en DB
        try:
            if collection_calificaciones_lapsos is None: return
            query = {
                "estudiante_cedula": cedula,
                "materia": self.selected_area,
                "grado": GRADE_MAP[self.selected_grade],
                "seccion": self.selected_section,
            }
            update = {"$set": {f"{self.selected_momento}.promedio": numeric}}
            collection_calificaciones_lapsos.update_one(query, update)
        except Exception as e:
            logging.error(f"Error al guardar promedio para {cedula}: {e}")

    @rx.event(background=True)
    async def save_grade(self, cedula: str, activity_id: str, momento: str):
        """Guarda una calificación individual en la base de datos."""
        # Obtener la nota del estado local, que fue actualizada por set_grade
        student_state = next((s for s in self.students if s["cedula"] == cedula), None)
        if not student_state or activity_id not in student_state["grades"]:
            return
        grade = student_state["grades"][activity_id]
        activity_data = next((act for act in self.activities if act["id"] == activity_id), None)
        if not activity_data: return

        # --- BIFURCACIÓN DE LÓGICA DE GUARDADO ---
        if self.is_literal_grading:
            if collection_calificaciones_inic_prim is None: return
            query = {"estudiante_cedula": cedula}

            # Primero, asegúrate de que la estructura del momento y el array de actividades existan.
            # Usamos upsert=True para crear el documento del estudiante si no existe.
            # Esto se hace con un pipeline de actualización para usar $ifNull.
            collection_calificaciones_inic_prim.update_one(
                query,
                [
                    {
                        "$set": {
                            f"areas_de_formacion.{self.selected_area}.{momento}.actividades": {
                                "$ifNull": [f"$areas_de_formacion.{self.selected_area}.{momento}.actividades", []]
                            }
                        }
                    },
                ],
                upsert=True
            )

            # Ahora que la estructura existe, intenta actualizar la calificación de la actividad.
            update_calificacion = {"$set": {f"areas_de_formacion.{self.selected_area}.{momento}.actividades.$[elem].calificacion": grade}}
            result = collection_calificaciones_inic_prim.update_one(query, update_calificacion, array_filters=[{"elem.id": activity_id}])

            # Si la actividad no existía en el array (matched_count es 0), la añade con $push.
            if result.matched_count == 0:
                push_update = {"$push": {f"areas_de_formacion.{self.selected_area}.{momento}.actividades": {"id": activity_id, "descripcion": activity_data["description"], "fecha": activity_data["date"], "calificacion": grade}}}
                collection_calificaciones_inic_prim.update_one(query, push_update)

        else: # Lógica para Media
            if collection_calificaciones_lapsos is None: return

            # La consulta para encontrar el documento del estudiante
            query = {
                "estudiante_cedula": cedula,
                "materia": self.selected_area,
                "grado": GRADE_MAP[self.selected_grade],
                "seccion": self.selected_section,
            }
            
            try:
                # --- SOLUCIÓN DEFINITIVA USANDO PIPELINE DE ACTUALIZACIÓN ---
                # Este pipeline es atómico y maneja todos los casos posibles.
                pipeline = [
                    # Etapa 1: Asegurar que el campo del momento (ej. 'primer_momento') exista y sea un objeto.
                    # Si es null, no existe o es de otro tipo, lo reemplaza con la estructura base.
                    {
                        "$set": {
                            momento: {
                                "$ifNull": [
                                    {
                                        "$cond": {
                                            "if": {"$eq": [{"$type": f"${momento}"}, "object"]},
                                            "then": f"${momento}",
                                            "else": {"actividades": [], "promedio": 0.0}
                                        }
                                    },
                                    {"actividades": [], "promedio": 0.0}
                                ]
                            }
                        }
                    },
                    # Etapa 2: Actualizar la calificación si la actividad ya existe, o añadirla si no.
                    {
                        "$set": {
                            f"{momento}.actividades": {
                                "$let": {
                                    "vars": {
                                        "act_index": {"$indexOfArray": [f"${momento}.actividades.id", activity_id]}
                                    },
                                    "in": {
                                        "$cond": {
                                            "if": {"$ne": ["$$act_index", -1]},
                                            # --- FIX: Lógica correcta para actualizar un elemento en un array ---
                                            # 1. Obtiene el elemento existente.
                                            # 2. Combina (merge) el elemento con la nueva calificación.
                                            # 3. Reconstruye el array reemplazando el elemento antiguo por el nuevo.
                                            "then": {
                                                "$let": {
                                                    "vars": {"old_item": {"$arrayElemAt": [f"${momento}.actividades", "$$act_index"]}},
                                                    "in": {
                                                        "$concatArrays": [
                                                            {"$slice": [f"${momento}.actividades", "$$act_index"]},
                                                            [{"$mergeObjects": ["$$old_item", {"calificacion": grade}]}],
                                                            {"$slice": [f"${momento}.actividades", {"$add": [1, "$$act_index"]}, {"$size": f"${momento}.actividades"}]}
                                                        ]
                                    }
                                                }
                                            },
                                            "else": {"$concatArrays": [f"${momento}.actividades", [{"id": activity_id, "descripcion": activity_data["description"], "fecha": activity_data["date"], "calificacion": grade}]]}
                                        }
                                    }
                                }
                            }
                        }
                    }
                ]
                # Añadir logging diagnóstico: mostrar query, activity y pipeline resumido
                try:
                    logging.debug(f"[MainState] save_grade: query={query} activity_id={activity_id} grade={grade} momento={momento}")
                    logging.debug(f"[MainState] save_grade: pipeline={pipeline}")
                except Exception:
                    # Evitar fallos de logging si pipeline no es serializable fácilmente
                    logging.debug(f"[MainState] save_grade: prepared pipeline (not fully serializable)")

                result = collection_calificaciones_lapsos.update_one(query, pipeline, upsert=True)
                try:
                    logging.info(f"[MainState] save_grade: update_one result matched={getattr(result, 'matched_count', None)} modified={getattr(result, 'modified_count', None)} upserted_id={getattr(result, 'upserted_id', None)}")
                except Exception:
                    logging.info("[MainState] save_grade: update_one returned result (could not read attributes)")

                # Entrar en el contexto para modificar el estado de forma segura
                async with self:
                    await self._recalculate_and_save_average(cedula)
                    # Limpiar la calificación pendiente después de guardarla exitosamente
                    if cedula in self.pending_grades and activity_id in self.pending_grades[cedula]:
                        del self.pending_grades[cedula][activity_id]
                        if not self.pending_grades[cedula]:
                            del self.pending_grades[cedula]
            except Exception as e:
                logging.error(f"Error al guardar la calificación para {cedula}: {e}")

    @rx.event(background=True)
    async def add_activity(self):
        """Añade o edita una actividad en el momento actual para toda la clase."""
        # Primero, se preparan los datos y se actualiza la UI dentro del contexto seguro
        async with self:
            if not self.new_activity_description or not self.new_activity_date:
                return

            grade_numeric = GRADE_MAP[self.selected_grade]
            query_base = {
                "grado": grade_numeric,
                "seccion": self.selected_section,
                "materia": self.selected_area,
            }

            # Lógica para preparar la actualización de una actividad existente
            if self.editing_activity:
                activity_id = self.editing_activity["id"]
                # Actualizar estado local de la UI
                for i, act in enumerate(self.activities):
                    if act["id"] == activity_id:
                        self.activities[i]["description"] = self.new_activity_description
                        self.activities[i]["date"] = self.new_activity_date
                        break
            
            # Lógica para preparar la creación de una nueva actividad
            else:
                activity_id = str(int(time.time() * 1000))
                new_activity_ui = Activity(id=activity_id, description=self.new_activity_description, date=self.new_activity_date)
                self.activities.append(new_activity_ui)
                for student in self.students:
                    student["grades"][activity_id] = ""
            
            # Cerrar el diálogo en la UI
            self.show_add_activity_dialog = False

        # --- Las operaciones de base de datos se ejecutan fuera del contexto 'async with' ---
        try:
            # --- BIFURCACIÓN DE LÓGICA DE GUARDADO DE ACTIVIDAD ---
            if self.is_literal_grading:
                if collection_calificaciones_inic_prim is None: return
                
                query_primaria = {
                    "grado": str(grade_numeric),
                    "seccion": self.selected_section,
                }
                
                if self.editing_activity:
                    activity_id = self.editing_activity["id"]
                    update_op = {
                        "$set": {
                            f"areas_de_formacion.{self.selected_area}.{self.selected_momento}.actividades.$[elem].descripcion": self.new_activity_description,
                            f"areas_de_formacion.{self.selected_area}.{self.selected_momento}.actividades.$[elem].fecha": self.new_activity_date,
                        }
                    }
                    array_filters = [{"elem.id": activity_id}]
                    collection_calificaciones_inic_prim.update_many(query_primaria, update_op, array_filters=array_filters)
                else: # Creando nueva actividad para Primaria
                    new_activity_db_entry = {
                        "id": activity_id,
                        "descripcion": self.new_activity_description,
                        "date": self.new_activity_date,
                        "calificacion": ""
                    }
                    update_op = {
                        "$push": {
                            f"areas_de_formacion.{self.selected_area}.{self.selected_momento}.actividades": new_activity_db_entry
                        }
                    }
                    collection_calificaciones_inic_prim.update_many(query_primaria, update_op)

            else: # Lógica para Media
                if collection_calificaciones_lapsos is None: return

                if self.editing_activity:
                    activity_id = self.editing_activity["id"]
                    query_for_update = {
                        **query_base,
                        f"{self.selected_momento}.actividades.id": activity_id
                    }
                    update_op = {
                        "$set": { 
                            f"{self.selected_momento}.actividades.$.descripcion": self.new_activity_description,
                            f"{self.selected_momento}.actividades.$.fecha": self.new_activity_date,
                        } 
                    }
                    collection_calificaciones_lapsos.update_many(query_for_update, update_op)
                
                else: # Creando una nueva actividad para Media
                    new_activity_db_entry = {
                        "id": activity_id,
                        "descripcion": self.new_activity_description,
                        "date": self.new_activity_date,
                        "calificacion": ""
                    }
                    pipeline = [
                        {
                            "$set": {
                                self.selected_momento: {
                                    "$ifNull": [
                                        {
                                            "$cond": {
                                                "if": {"$eq": [{"$type": f"${self.selected_momento}"}, "object"]},
                                                "then": f"${self.selected_momento}",
                                                "else": {"actividades": [], "promedio": 0.0}
                                            }
                                        },
                                        {"actividades": [], "promedio": 0.0}
                                    ]
                                }
                            }
                        },
                        {
                            "$set": {
                                f"{self.selected_momento}.actividades": {
                                    "$concatArrays": [f"${self.selected_momento}.actividades", [new_activity_db_entry]]
                                }
                            }
                        }
                    ]
                    collection_calificaciones_lapsos.update_many(query_base, pipeline, upsert=True)

        except Exception as e:
            logging.error(f"Error al guardar la actividad en la base de datos: {e}")

    @rx.event
    def start_edit_activity(self, activity: Activity):
        """Prepara el diálogo para editar una actividad existente."""
        self.editing_activity = activity
        self.new_activity_description = activity["description"]
        self.new_activity_date = activity["date"]
        self.show_add_activity_dialog = True

    @rx.event
    def confirm_delete_activity(self, activity: Activity):
        """Abre el diálogo de confirmación para borrar una actividad."""
        self.activity_to_delete = activity
        self.show_delete_confirmation = True

    @rx.event
    def cancel_delete(self):
        """Cierra el diálogo de confirmación de borrado."""
        self.show_delete_confirmation = False
        self.activity_to_delete = None

    @rx.event(background=True)
    async def delete_activity(self):
        """Borra una actividad del estado y de la base de datos."""
        async with self:
            if not self.activity_to_delete:
                return
            
            activity_id = self.activity_to_delete["id"]
            
            # 1. Actualizar estado local de la UI
            self.activities = [act for act in self.activities if act["id"] != activity_id]
            for student in self.students:
                if activity_id in student["grades"]:
                    del student["grades"][activity_id]
            
            self.show_delete_confirmation = False
            self.activity_to_delete = None

        # 2. Actualizar la base de datos en segundo plano
        try:
            if collection_calificaciones_lapsos is None: return
            
            query = {
                "materia": self.selected_area,
                "grado": GRADE_MAP[self.selected_grade],
                "seccion": self.selected_section,
            }
            update = {"$pull": {f"{self.selected_momento}.actividades": {"id": activity_id}}}
            
            collection_calificaciones_lapsos.update_many(query, update)

            # Recalcular promedios para todos los estudiantes afectados
            async with self:
                for student in self.students:
                    await self._recalculate_and_save_average(student["cedula"])

        except Exception as e:
            logging.error(f"Error al borrar la actividad de la base de datos: {e}")