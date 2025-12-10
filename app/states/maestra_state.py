import reflex as rx
import asyncio
import random
import logging
import json, time
from typing import Any, Union, List
from app.utils.mongo import get_collection, to_object_id
from app.states.auth_state import AuthState


class Student(rx.Base):
    id: str
    cedula: str
    name: str
    initials: str
    grade: str
    section: str # type: ignore
    completion_percentage: float
    contact_email: str
    parent_name: str
    parent_phone: str
    informe_fortalezas: str
    informe_areas_a_reforzar: str
    informe_recomendaciones: str # type: ignore
    grades: dict[str, dict[str, str]] # Estructura aplanada: {area: {activity_name: grade}}


# Constants
PRIMARIA_AREAS = [
    "Matematica", "Ambiente, Ciencia y Tecnología", "Ciencias Sociales y Arte",
    "Lengua, Comunicación y Literatura", "Identidad y Orientación",
    "Educación En Valores", "Wayuunaiki", "Inglés", "Educación Física"
]
INICIAL_AREAS = [
    "Formación Personal, Social y Comunicación", "Relación con otros Componentes del Ambiente",
    "Educación En Valores", "Wayuunaiki", "Inglés", "Educación Física"
]

class MaestraState(rx.State):
    """State for the Maestra Dashboard."""

    # --- Main view selector ---
    selected_action: str = "Resumen de Actuación"

    # State to hold the teacher's assigned class info
    assigned_grade: str = ""
    assigned_section: str = ""
    assigned_grade_display: str = ""
    teacher_name: str = ""

    # --- Report Builder State ---
    indicadores: dict = {}
    sugerencias_indicadores: dict = {}
    selected_momento: str = "primer_momento"
    selected_ciclo: str = ""

    # Fortalezas
    fortaleza_verbo: str = ""
    fortaleza_frecuencia: str = ""
    fortaleza_logro: str = ""

    # Áreas a Reforzar
    refuerzo_verbo: str = ""
    refuerzo_frecuencia: str = ""
    refuerzo_area: str = ""

    # Recomendaciones
    recomendacion_inicio: str = ""
    recomendacion_texto: str = ""

    # --- Evaluation Registry State ---
    areas_formacion: list[str] = []
    selected_area: str = ""
    # Estructura para gestionar actividades por área y momento
    activities: list[dict] = []
    new_activity_indicator: str = ""
    new_activity_date: str = ""
    # Para manejar la lógica de añadir un indicador personalizado
    is_custom_indicator: bool = False
    custom_activity_indicator: str = ""
    show_activity_dialog: bool = False
    is_editing_activity: bool = False

    # --- State for activity management ---
    show_delete_confirmation: bool = False
    activity_to_delete: dict[str, str] = {}
    
    # --- State for pending grades UI ---
    pending_grades: dict[str, set[str]] = {}

    is_loading_students: bool = False
    students: list[Student] = []
    editing_student: Student = Student(id="", cedula="", name="", initials="", grade="", section="", completion_percentage=0.0, contact_email="", parent_name="", parent_phone="", informe_fortalezas="", informe_areas_a_reforzar="", informe_recomendaciones="", grades={}) # type: ignore

    # --- Computed Vars for Dynamic UI ---
    @rx.var
    def teacher_first_name(self) -> str:
        """Returns the first name of the logged-in teacher."""
        return self.teacher_name.split(" ")[0] if self.teacher_name else ""

    @rx.var
    def current_ciclo_data(self) -> dict:
        if self.selected_ciclo and self.indicadores.get("matriz_redaccion_ciclo_ser_convivir_extendida_afecto"):
            return self.indicadores["matriz_redaccion_ciclo_ser_convivir_extendida_afecto"].get(self.selected_ciclo, {})
        return {}

    @rx.var
    def transversal_data(self) -> dict:
        return self.indicadores.get("matriz_redaccion_ciclo_ser_convivir_extendida_afecto", {}).get("elementos_transversales", {})

    @rx.var
    def informe_fortalezas_preview(self) -> str:
        parts = [self.fortaleza_verbo, self.fortaleza_frecuencia, self.fortaleza_logro]
        return " ".join(part for part in parts if part)

    @rx.var
    def informe_refuerzo_preview(self) -> str:
        parts = [self.refuerzo_verbo, self.refuerzo_frecuencia, self.refuerzo_area]
        return " ".join(part for part in parts if part)

    @rx.var
    def informe_recomendacion_preview(self) -> str:
        parts = [self.recomendacion_inicio, self.recomendacion_texto]
        return " ".join(part for part in parts if part)

    @rx.var
    def verbos_accion(self) -> list[str]:
        return self.transversal_data.get("verbos_accion", [])

    @rx.var
    def indicadores_frecuencia_positiva(self) -> list[str]:
        all_freq = self.transversal_data.get("indicadores_frecuencia", [])
        positive_keywords = ["siempre", "constantemente", "sostenida", "consistentemente", "regularmente", "disciplina", "a menudo", "generalmente", "normalmente", "usualmente", "frecuencia", "habitualmente", "activa", "positiva", "iniciativa", "entusiasmo", "autónoma", "diligencia", "excelente", "convicción", "seguridad", "precisión", "adecuada", "afecto"]
        return [freq for freq in all_freq if any(keyword in freq for keyword in positive_keywords)]

    @rx.var
    def indicadores_frecuencia_negativa(self) -> list[str]:
        all_freq = self.transversal_data.get("indicadores_frecuencia", [])
        negative_keywords = [
            "a veces", "ocasionalmente", "algunas veces", "inconstante", 
            "inconsistentemente", "poca frecuencia", "tensión", "desacuerdo", 
            "presión", "impulsiva", "lentitud", "desinterés", "supervisión", 
            "vacilación", "pasiva", "dificultad", "desorden", "inmadura", 
            "apatía", "reactivamente"
        ]
        positive_freq = self.indicadores_frecuencia_positiva
        return [freq for freq in all_freq if freq not in positive_freq]

    @rx.var
    def logros_fortalezas(self) -> list[str]:
        return self.current_ciclo_data.get("logros_fortalezas_ser_convivir", [])

    @rx.var
    def verbos_a_reforzar(self) -> list[str]:
        return self.transversal_data.get("verbos_a_reforzar", [])

    @rx.var
    def areas_a_reforzar(self) -> list[str]:
        return self.current_ciclo_data.get("areas_a_reforzar_ser_convivir", [])

    @rx.var
    def frases_recomendacion_inicio(self) -> list[str]:
        return self.transversal_data.get("frase_recomendacion_inicio", [])

    @rx.var
    def recomendaciones_ser_convivir(self) -> list[str]:
        return self.current_ciclo_data.get("recomendaciones_ser_convivir", [])

    @rx.var
    def suggested_indicators(self) -> list[str]:
        """Returns a list of suggested indicators based on the teacher's assigned grade."""
        # Ensure we have the necessary data to perform the lookup.
        if not self.sugerencias_indicadores or not self.assigned_grade or not self.selected_area:
            return []

        # Find the grade object in the list of indicators.
        # The 'grado' in the JSON is a string like "3", "4", etc.
        grade_data = next((item for item in self.sugerencias_indicadores if item.get("grado") == self.assigned_grade), None)

        if not grade_data:
            return []

        # Get the indicators for the selected area from the 'contenidos' dictionary.
        contenidos = grade_data.get("contenidos", {})
        return contenidos.get(self.selected_area, [])

    @rx.var
    def current_area_activities(self) -> list[dict]:
        """Return activities for UI. If `self.activities` is empty, infer a
        stable list of activities from the flattened `students[*].grades` for
        the currently selected area. This helps show saved grades even when
        the per-area activities list wasn't populated from the DB.
        """
        # If we already have activities from DB aggregation, return them.
        if self.activities:
            return self.activities

        # Build a union of activity ids/descriptions from students grades
        try:
            seen = set()
            inferred: list[dict] = []
            for s in self.students:
                # `s` is a Student instance with a `grades` dict
                area_grades = {}
                try:
                    area_grades = s.grades.get(self.selected_area, {}) if hasattr(s, "grades") else (s.get("grades", {}) or {}).get(self.selected_area, {})
                except Exception:
                    area_grades = {}

                # area_grades is expected to be a dict keyed by activity id or descripcion
                if isinstance(area_grades, dict):
                    for act_key in area_grades.keys():
                        if not act_key:
                            continue
                        if act_key in seen:
                            continue
                        seen.add(act_key)
                        # Al inferir, el `act_key` es el ID. Necesitamos la descripción para la UI.
                        # Buscamos la descripción en la DB.
                        col = get_collection("calificaciones_inic_prim")
                        pipeline = [
                            {"$match": {"grado": self.assigned_grade, "seccion": self.assigned_section}},
                            {"$project": {"area_data": f"$areas_de_formacion.{self.selected_area}"}},
                            {"$unwind": "$area_data"},
                            {"$project": {"momentos": {"$objectToArray": "$area_data"}}},
                            {"$unwind": "$momentos"},
                            {"$unwind": "$momentos.v.actividades"},
                            {"$match": {"momentos.v.actividades.id": act_key}},
                            {"$limit": 1},
                            {"$replaceRoot": {"newRoot": "$momentos.v.actividades"}}
                        ]
                        activity_doc = next(iter(col.aggregate(pipeline)), None)
                        
                        descripcion = activity_doc.get("descripcion") if activity_doc else act_key
                        fecha = activity_doc.get("date") if activity_doc else ""

                        inferred.append({"id": act_key, "name": descripcion, "descripcion": descripcion, "date": fecha})

            # Optionally sort inferred activities by the id/descripcion for deterministic order
            inferred.sort(key=lambda a: str(a.get("id") or a.get("descripcion") or ""))
            if inferred:
                logging.info(f"[MaestraState] inferred {len(inferred)} activities for area '{self.selected_area}' from student grades")
            
            self.activities = inferred # Asignar las actividades inferidas para que la UI las use
            return inferred
        except Exception as e:
            logging.exception(f"[MaestraState] Error inferring activities: {e}")
            return []

    @rx.var
    def is_literal_grading(self) -> bool:
        """Determina si el grado asignado usa calificaciones literales A-E.

        Devuelve True para grados numéricos menores a 9 (Inicial/Primaria).
        """
        if not self.assigned_grade:
            return False
        try:
            return int(self.assigned_grade) < 9
        except Exception:
            return False

    # --- Event Handlers ---
    def _load_indicadores_json(self):
        if not self.indicadores:
            try:
                with open("assets/indicadores_de_actuacion.json", "r", encoding="utf-8") as f:
                    self.indicadores = json.load(f)
            except Exception as e:
                logging.error(f"Error loading indicadores_de_actuacion.json: {e}")

    def _load_sugerencias_indicadores_json(self):
        """Loads the suggested indicators from indicadores.json."""
        if not self.sugerencias_indicadores:
            try:
                with open("assets/indicadores.json", "r", encoding="utf-8") as f:
                    self.sugerencias_indicadores = json.load(f)
            except Exception as e:
                logging.error(f"Error loading indicadores.json: {e}")
    def _reset_report_builder(self):
        # self.selected_ciclo = ""  # <-- No reiniciar el ciclo, ya que depende del grado del profesor, no de la edición.
        self.fortaleza_verbo = ""
        self.fortaleza_frecuencia = ""
        self.fortaleza_logro = ""
        self.refuerzo_verbo = ""
        self.refuerzo_frecuencia = ""
        self.refuerzo_area = ""
        self.recomendacion_inicio = ""
        self.recomendacion_texto = ""

    @rx.event
    def set_selected_action(self, action: Union[str, List[str]]):
        self.selected_action = action

    @rx.event
    def set_selected_momento(self, momento: str):
        self.selected_momento = momento

    @rx.event
    def set_new_activity_name(self, name: str):
        """Sets the name for the new activity to be added."""
        self.new_activity_name = name

    @rx.event
    def set_new_activity_indicator(self, indicator: str):
        """Sets the indicator for the new activity."""
        self.new_activity_indicator = indicator

    @rx.event
    def open_activity_dialog(self):
        """Opens the dialog to add a new activity."""
        self.show_activity_dialog = True

    @rx.event
    def close_activity_dialog(self):
        """Closes the dialog and resets activity fields."""
        self.show_activity_dialog = False
        self.is_editing_activity = False
        self.new_activity_indicator = ""
    @rx.event
    def set_selected_area(self, area: str):
        self.selected_area = area
        # Recargar actividades para la nueva área seleccionada
        self.load_activities_for_area()

    @rx.event
    def set_fortaleza_verbo(self, verbo: str):
        self.fortaleza_verbo = verbo

    @rx.event
    def set_fortaleza_frecuencia(self, frecuencia: str):
        self.fortaleza_frecuencia = frecuencia

    @rx.event
    def set_fortaleza_logro(self, logro: str):
        self.fortaleza_logro = logro

    @rx.event
    def set_refuerzo_verbo(self, verbo: str):
        self.refuerzo_verbo = verbo

    @rx.event
    def set_refuerzo_frecuencia(self, frecuencia: str):
        self.refuerzo_frecuencia = frecuencia

    @rx.event
    def set_refuerzo_area(self, area: str):
        self.refuerzo_area = area

    @rx.event
    def set_recomendacion_inicio(self, inicio: str):
        self.recomendacion_inicio = inicio

    @rx.event
    def set_recomendacion_texto(self, texto: str):
        self.recomendacion_texto = texto

    @rx.event
    def add_fortaleza_to_report(self):
        if not self.informe_fortalezas_preview:
            return
        current_text = self.editing_student.informe_fortalezas
        new_sentence = f"{self.informe_fortalezas_preview}.".capitalize()
        if current_text:
            self.editing_student.informe_fortalezas = f"{current_text} {new_sentence}"
        else:
            self.editing_student.informe_fortalezas = new_sentence
        self.fortaleza_verbo = ""
        self.fortaleza_frecuencia = ""
        self.fortaleza_logro = ""

    @rx.event
    def add_refuerzo_to_report(self):
        if not self.informe_refuerzo_preview:
            return
        current_text = self.editing_student.informe_areas_a_reforzar
        new_sentence = f"{self.informe_refuerzo_preview}.".capitalize()
        if current_text:
            self.editing_student.informe_areas_a_reforzar = f"{current_text} {new_sentence}"
        else:
            self.editing_student.informe_areas_a_reforzar = new_sentence
        self.refuerzo_verbo = ""
        self.refuerzo_frecuencia = ""
        self.refuerzo_area = ""

    @rx.event
    def add_recomendacion_to_report(self):
        if not self.informe_recomendacion_preview:
            return
        current_text = self.editing_student.informe_recomendaciones
        new_sentence = f"{self.informe_recomendacion_preview}.".capitalize()
        if current_text:
            self.editing_student.informe_recomendaciones = f"{current_text} {new_sentence}"
        else:
            self.editing_student.informe_recomendaciones = new_sentence
        self.recomendacion_inicio = ""
        self.recomendacion_texto = ""

    @rx.event
    def clear_report_section(self, section: str):
        if hasattr(self.editing_student, section):
            setattr(self.editing_student, section, "")

    @rx.event
    async def select_student(self, student_id: str):
        self._load_indicadores_json()
        self._load_sugerencias_indicadores_json()

        if self.editing_student.id == student_id:
            self.cancel_editing()
            return

        student_data = next((s for s in self.students if s.id == student_id), None)
        if not student_data:
            return

        # Cargar los datos del "libro de calificaciones" desde la colección correcta
        try:
            col = get_collection("calificaciones_inic_prim")
            gradebook_data = col.find_one({"estudiante_cedula": student_data.cedula})
        except Exception as e:
            logging.error(f"Error fetching gradebook data: {e}")
            gradebook_data = None

        # Crear una nueva instancia del estudiante para asegurar la actualización de la UI
        self.editing_student = Student(**student_data.dict())

        if gradebook_data:
            resumen = gradebook_data.get("resumen_actuacion", {})
            self.editing_student.informe_fortalezas = resumen.get("fortalezas", "")
            self.editing_student.informe_areas_a_reforzar = resumen.get("a_reforzar", "") # type: ignore
            self.editing_student.informe_recomendaciones = resumen.get("recomendaciones", "")

            # Aplanar la estructura de calificaciones antes de asignarla
            grades_for_ui = {}
            areas_de_formacion = gradebook_data.get("areas_de_formacion", {})
            for area, momentos in areas_de_formacion.items():
                if area not in grades_for_ui:
                    grades_for_ui[area] = {}
                if not isinstance(momentos, dict):
                    continue
                for momento, data in momentos.items():
                    if not isinstance(data, dict) or "actividades" not in data:
                        continue
                    for actividad in data.get("actividades", []):
                        # Añadir verificación para manejar datos inconsistentes (actividad puede ser str o dict)
                        if isinstance(actividad, dict):
                            act_id = actividad.get("id")
                            if act_id:
                                grades_for_ui[area][act_id] = actividad.get("calificacion", "")
                            else:
                                descripcion_key = actividad.get("descripcion", "").strip()
                                if descripcion_key:
                                    grades_for_ui[area][descripcion_key] = actividad.get("calificacion", "")
                        elif isinstance(actividad, str) and actividad.strip():
                            # Si la actividad es solo un string, úsalo como clave (sin calificación)
                            grades_for_ui[area][actividad.strip()] = ""
            self.editing_student.grades = grades_for_ui
        else:
            # Si no hay datos en el libro, nos aseguramos de que los campos estén vacíos
            self.editing_student.informe_areas_a_reforzar = ""
            self.editing_student.informe_recomendaciones = ""
            self.editing_student.grades = {}
        self.load_activities_for_area()

    @rx.event
    def update_editing_student(self, field: str, value: str):
        setattr(self.editing_student, field, value)

    @rx.event
    def toggle_custom_indicator(self):
        """Toggles the view for adding a custom indicator."""
        self.is_custom_indicator = not self.is_custom_indicator

    @rx.event
    def set_custom_activity_indicator(self, indicator: str):
        """Sets the text for the custom indicator."""
        self.custom_activity_indicator = indicator
    
    @rx.event
    def set_new_activity_date(self, date: str):
        """Sets the date for the new activity."""
        self.new_activity_date = date

    @rx.event
    def add_new_activity(self):
        """Adds a new activity to the current area for all students in the class."""
        description = self.custom_activity_indicator.strip() if self.is_custom_indicator else self.new_activity_indicator.strip()
        if not self.selected_area or not description or not self.new_activity_date:
            return

        activity_id = str(int(time.time() * 1000))
        new_activity = {
            "id": activity_id,
            "descripcion": description,
            "date": self.new_activity_date,
            "calificacion": ""  # Se añade con calificación vacía
        }

        # Actualizar la representación local (aplanada) para la UI
        for student in self.students:
            student.grades.setdefault(self.selected_area, {})
            # La representación aplanada usa id -> calificacion (siempre que tengamos id)
            student.grades[self.selected_area][activity_id] = ""

        # Actualizar la lista de actividades de la UI (lee desde DB)
        self.load_activities_for_area()

        # Persistir la nueva actividad en la colección anidada para todos los estudiantes
        try:
            col = get_collection("calificaciones_inic_prim")
            path_to_momento = f"areas_de_formacion.{self.selected_area}.{self.selected_momento}"
            path_to_activities = f"{path_to_momento}.actividades"

            # 1. Asegurarse de que el objeto del momento exista antes de hacer $push.
            # Esto previene errores si el momento no ha sido creado aún.
            # Usamos un filtro para actualizar solo los documentos que NO tienen el momento definido.
            col.update_many(
                {
                    "grado": self.assigned_grade, "seccion": self.assigned_section,
                    path_to_momento: {"$exists": False}
                },
                {"$set": {path_to_momento: {"actividades": []}}}
            )
            # 2. Ahora que el momento existe, insertar la nueva actividad de forma segura.
            col.update_many(
                {"grado": self.assigned_grade, "seccion": self.assigned_section},
                {"$push": {path_to_activities: {**new_activity, "calificacion": ""}}}
            )
        except Exception as e:
            logging.error(f"Error adding new activity to DB: {e}")

        self.close_activity_dialog()
        self.custom_activity_indicator = ""
        self.new_activity_indicator = ""
        self.new_activity_date = ""
        self.is_custom_indicator = False

    def load_activities_for_area(self):
        """Loads activities for the selected area from the first student to create a template for the UI."""
        self.activities = [] # Limpiar actividades anteriores
        if not self.selected_area:
            return

        try:
            col = get_collection("calificaciones_inic_prim")
            # Usamos un pipeline de agregación para extraer todas las actividades únicas para el área seleccionada en la clase.
            pipeline = [
                {"$match": {"grado": self.assigned_grade, "seccion": self.assigned_section}},
                {"$project": {"area_data": f"$areas_de_formacion.{self.selected_area}"}},
                {"$unwind": "$area_data"},
                {"$project": {"momentos": {"$objectToArray": "$area_data"}}},
                {"$unwind": "$momentos"},
                {"$unwind": "$momentos.v.actividades"},
                {"$group": {"_id": "$momentos.v.actividades.descripcion", "doc": {"$first": "$momentos.v.actividades"}}},
                {"$replaceRoot": {"newRoot": "$doc"}}
            ]
            activities_list = list(col.aggregate(pipeline))
            
            # Deduplicar por id o descripcion y mantener orden
            seen = set()
            deduped: list[dict] = []
            for act in activities_list:
                # Asegurar que 'name' esté presente para la UI
                if "descripcion" in act and "name" not in act:
                    act["name"] = act["descripcion"]

                key = act.get("id") or act.get("descripcion")
                if key and key not in seen:
                    seen.add(key)
                    deduped.append(act)

            # Normalizar actividad descripción para deduplicar
            def _norm(s: str) -> str:
                return (s or "").strip().lower()

            seen = set()
            deduped: list[dict] = []
            for act in activities_list:
                key = act.get("id") or act.get("descripcion")
                key_norm = _norm(key) if key else None
                if key_norm and key_norm not in seen:
                    seen.add(key_norm)
                    deduped.append(act)

            self.activities = deduped
            logging.info(f"[MaestraState] load_activities_for_area -> activities for area '{self.selected_area}': {self.activities}")
        except Exception as e:
            logging.error(f"Error loading activities for area from DB: {e}")

    @rx.event
    def confirm_delete_activity(self, activity: dict[str, Any]):
        """Shows the confirmation dialog to delete an activity."""
        self.show_delete_confirmation = True
        self.activity_to_delete = activity

    @rx.event
    def start_edit_activity(self, activity: dict[str, Any]):
        """Pre-populates the activity dialog for editing."""
        self.activity_to_delete = activity  # Reutilizamos este estado para saber qué actividad se edita
        self.new_activity_date = activity.get("date", "")
        self.new_activity_indicator = activity.get("descripcion", "")
        self.is_custom_indicator = True  # Forzar vista personalizada para editar la descripción
        self.custom_activity_indicator = activity.get("descripcion", "")
        self.is_editing_activity = True
        self.show_activity_dialog = True

    @rx.event
    def cancel_delete(self):
        """Closes the delete confirmation dialog."""
        self.show_delete_confirmation = False
        self.activity_to_delete = {}

    @rx.event
    def delete_activity(self):
        """Deletes the selected activity from the current area and from all students."""
        activity_id = self.activity_to_delete.get("id")
        activity_desc = self.activity_to_delete.get("descripcion")
        if not self.selected_area or not (activity_id or activity_desc):
            return

        # Update local state (remove from activities list)
        self.activities = [act for act in self.activities if act.get("id") != activity_id]

        # Remove flattened entries from each student's grades (prefer id key)
        for s in self.students:
            if self.selected_area in s.grades:
                if activity_id and activity_id in s.grades[self.selected_area]:
                    try:
                        del s.grades[self.selected_area][activity_id]
                    except KeyError:
                        pass
                elif activity_desc and activity_desc in s.grades[self.selected_area]:
                    try:
                        del s.grades[self.selected_area][activity_desc]
                    except KeyError:
                        pass

        # Update database: eliminar por id si existe, si no usar descripcion
        try:
            col = get_collection("calificaciones_inic_prim")
            path_to_activities = f"areas_de_formacion.{self.selected_area}.{self.selected_momento}.actividades"
            if activity_id:
                col.update_many(
                    {"grado": self.assigned_grade, "seccion": self.assigned_section},
                    {"$pull": {path_to_activities: {"id": activity_id}}}
                )
            elif activity_desc:
                col.update_many(
                    {"grado": self.assigned_grade, "seccion": self.assigned_section},
                    {"$pull": {path_to_activities: {"descripcion": activity_desc}}}
                )
        except Exception as e:
            logging.error(f"Error deleting activity from DB: {e}")

        self.cancel_delete()

    @rx.event
    def set_student_grade_local(self, student_id: str, activity_key: str, grade: str):
        """Updates a student's grade for a specific activity in the local state only."""
        student = next((s for s in self.students if s.id == student_id), None)
        if not student:
            return
        logging.info(f"[MaestraState] set_student_grade_local called student_id={student_id} activity_key={activity_key} grade={grade}")

        # Ensure the area dictionary exists
        student.grades.setdefault(self.selected_area, {})
        # Update the grade in the flattened structure for the UI
        student.grades[self.selected_area][activity_key] = grade.upper()

        # Mark the grade as pending (use a set for this state)
        if student.cedula not in self.pending_grades:
            self.pending_grades[student.cedula] = set()
        self.pending_grades[student.cedula].add(activity_key)

        # Also update the editing_student if it's the same one
        if self.editing_student and self.editing_student.id == student_id:
            self.editing_student.grades.setdefault(self.selected_area, {})
            self.editing_student.grades[self.selected_area][activity_key] = grade.upper()

    def _recalculate_completion_percentage(self, student_cedula: str):
        """Helper to recalculate and update the completion percentage for a single student."""
        student_in_state = next((s for s in self.students if s.cedula == student_cedula), None)
        if not student_in_state:
            return

        try:
            calificaciones_col = get_collection("calificaciones_inic_prim")
            calificaciones_doc = calificaciones_col.find_one({"estudiante_cedula": student_cedula})

            total_tasks = len(self.areas_formacion) + 1
            completed_tasks = 0

            if calificaciones_doc:
                # 1. Check descriptive report
                resumen = calificaciones_doc.get("resumen_actuacion", {})
                if resumen.get("fortalezas") and resumen.get("a_reforzar") and resumen.get("recomendaciones"):
                    completed_tasks += 1
                
                # 2. Contar áreas que tengan al menos una calificación no vacía.
                graded_areas_count = 0
                if "areas_de_formacion" in calificaciones_doc:
                    for area_data in calificaciones_doc["areas_de_formacion"].values():
                        area_has_grade = False
                        if isinstance(area_data, dict):
                            for momento_data in area_data.values():
                                if isinstance(momento_data, dict):
                                    for actividad in momento_data.get("actividades", []):
                                        # La calificación debe existir y no ser una cadena vacía.
                                        if actividad.get("calificacion"):
                                            area_has_grade = True
                                            break
                                if area_has_grade:
                                    break
                        if area_has_grade:
                            graded_areas_count += 1
                completed_tasks += graded_areas_count
            
            new_percentage = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0
            student_in_state.completion_percentage = round(new_percentage)
        except Exception as e:
            logging.error(f"Error recalculating completion percentage for {student_cedula}: {e}")
    @rx.event
    def save_student_grade(self, student_cedula: str, activity_key: str):
        """Saves a single grade to the database."""
        student = next((s for s in self.students if s.cedula == student_cedula), None)
        if not student or self.selected_area not in student.grades or activity_key not in student.grades[self.selected_area]:
            logging.warning(f"[MaestraState] Grade not found in local state for student {student_cedula}, activity {activity_key}")
            return

        grade_to_save = student.grades[self.selected_area][activity_key]

        def _norm(val: Any) -> str:
            try:
                return str(val).strip().lower()
            except Exception:
                return ""

        try:
            col = get_collection("calificaciones_inic_prim")
            doc = col.find_one({"estudiante_cedula": student_cedula})
            if not doc:
                logging.error(f"[MaestraState] DB document not found for cedula {student_cedula} during grade save.")
                return

            area_data = doc.get("areas_de_formacion", {}).get(self.selected_area, {})
            found_and_updated = False
            path_to_activities = f"areas_de_formacion.{self.selected_area}.{self.selected_momento}.actividades"
            for momento, momento_data in area_data.items():
                if isinstance(momento_data, dict) and "actividades" in momento_data:
                    for i, actividad in enumerate(momento_data.get("actividades", [])):
                        # Match by ID first, then by normalized description
                        act_id = actividad.get("id")
                        act_desc = actividad.get("descripcion")
                        if isinstance(actividad, dict) and (act_id == activity_key or _norm(act_desc) == _norm(activity_key)):
                            # Actividad encontrada, construir la ruta exacta y actualizar.
                            path_to_calificacion = f"areas_de_formacion.{self.selected_area}.{momento}.actividades.{i}.calificacion"
                            col.update_one(
                                {"estudiante_cedula": student_cedula},
                                {"$set": {path_to_calificacion: grade_to_save}}
                            )
                            found_and_updated = True
                            break  # Salir del bucle de actividades
                if found_and_updated:
                    # Si se guardó correctamente, eliminar de pendientes y salir del bucle de momentos
                    if student_cedula in self.pending_grades and activity_key in self.pending_grades[student_cedula]:
                        self.pending_grades[student_cedula].remove(activity_key)
                        if not self.pending_grades[student_cedula]:
                            del self.pending_grades[student_cedula]
                    # Recalculate completion percentage
                    self._recalculate_completion_percentage(student_cedula)
                    break  # Salir del bucle de momentos
            if not found_and_updated:
                logging.warning(f"[MaestraState] Could not find activity '{activity_key}' in DB for student {student_cedula} to save grade. Will attempt to push a new actividad entry.")
                try:
                    # Fallback: push the activity into the momento array so the grade is persisted.
                    col.update_one(
                        {"estudiante_cedula": student_cedula},
                        {"$push": {path_to_activities: {"id": activity_key, "descripcion": activity_key, "fecha": "", "calificacion": grade_to_save}}}
                    )
                    # Remove pending flag if present
                    if student_cedula in self.pending_grades and activity_key in self.pending_grades[student_cedula]:
                        self.pending_grades[student_cedula].remove(activity_key)
                        if not self.pending_grades[student_cedula]:
                            del self.pending_grades[student_cedula]
                    # Recalculate
                    self._recalculate_completion_percentage(student_cedula)
                    logging.info(f"[MaestraState] Pushed new actividad for student {student_cedula} activity {activity_key}")
                except Exception as e:
                    logging.error(f"[MaestraState] Error pushing new actividad for {student_cedula}: {e}")
        except Exception as e:
            logging.error(f"[MaestraState] Error saving individual grade: {e}")

    @rx.event
    async def save_student_changes(self):
        if not self.editing_student.id:
            return

        # Asegurarse de que esta lógica solo se aplique para grados de Inicial y Primaria (menores a 9)
        if not (self.assigned_grade and int(self.assigned_grade) < 9):
            logging.warning(f"Intento de guardado para un grado no soportado ({self.assigned_grade}) en calificaciones_inic_prim.")
            return

        try:
            col = get_collection("calificaciones_inic_prim")

            # Asegurarse de que las calificaciones más recientes (de la tabla) se guarden.
            student_to_save = next((s for s in self.students if s.id == self.editing_student.id), None)
            if not student_to_save:
                return
            
            # --- Reconstrucción de la estructura anidada para la DB ---
            # El estado local `student_to_save.grades` es aplanado {area: {act_id: grade}}.
            # La DB espera una estructura anidada {area: {momento: {actividades: [...]}}}.
            # Debemos reconstruir la estructura anidada antes de guardar.

            # 1. Obtener la estructura actual de la DB para no perder actividades.
            existing_doc = col.find_one({"estudiante_cedula": self.editing_student.cedula})
            if existing_doc and "areas_de_formacion" in existing_doc:
                areas_de_formacion_db = existing_doc["areas_de_formacion"]
            else:
                # Si no existe, empezamos con la estructura inicial.
                areas_de_formacion_db = {area: {} for area in self.areas_formacion}

            # 2. Iterar sobre las calificaciones locales (aplanadas) y actualizar la estructura anidada.
            local_grades = student_to_save.grades
            for area, activities in local_grades.items():
                if area not in areas_de_formacion_db:
                    areas_de_formacion_db[area] = {}
                
                for activity_key, grade in activities.items():
                    found_and_updated = False
                    # Buscar la actividad en los momentos existentes de la DB.
                    if isinstance(areas_de_formacion_db.get(area), dict):
                        for momento, momento_data in areas_de_formacion_db[area].items():
                            if isinstance(momento_data, dict) and "actividades" in momento_data:
                                for i, actividad_db in enumerate(momento_data.get("actividades", [])):
                                    if isinstance(actividad_db, dict) and (actividad_db.get("id") == activity_key or actividad_db.get("descripcion") == activity_key):
                                        # Actualizar la calificación en la estructura que irá a la DB.
                                        areas_de_formacion_db[area][momento]["actividades"][i]["calificacion"] = grade
                                        found_and_updated = True
                                        break
                            if found_and_updated:
                                break

            # 3. Construir el documento final para la actualización.
            update_data = {
                "estudiante_cedula": self.editing_student.cedula,
                "grado": self.assigned_grade,
                "seccion": self.assigned_section,
                "resumen_actuacion": {
                    "fortalezas": self.editing_student.informe_fortalezas,
                    "a_reforzar": self.editing_student.informe_areas_a_reforzar,
                    "recomendaciones": self.editing_student.informe_recomendaciones,
                },
                "areas_de_formacion": areas_de_formacion_db # Usar la estructura anidada reconstruida.
            }

            # Usar la cédula como identificador único y upsert=True para crear/actualizar.
            col.update_one(
                {"estudiante_cedula": self.editing_student.cedula},
                {"$set": update_data},
                upsert=True,
            )

            for i, s in enumerate(self.students):
                if s.id == self.editing_student.id:
                    self.students[i] = self.editing_student
                    break
            
            # Recalcular el porcentaje de completado para el estudiante editado
            self._recalculate_completion_percentage(self.editing_student.cedula)
            self.cancel_editing() # Reset editing state
            yield rx.toast("Información actualizada correctamente.", position="bottom-right", duration=3000)
        except Exception as e:
            logging.exception(f"Error al guardar: {e}")
            yield rx.toast(f"Error al guardar: {str(e)}", position="bottom-right")

    @rx.event
    def cancel_editing(self):
        """Resets the editing student state."""
        self.editing_student = Student(id="", cedula="", name="", initials="", grade="", section="", completion_percentage=0.0, contact_email="", parent_name="", parent_phone="", informe_fortalezas="", informe_areas_a_reforzar="", informe_recomendaciones="", grades={}) # type: ignore
        self._reset_report_builder()

    @rx.event
    async def load_assigned_students(self):
        self.is_loading_students = True
        self._load_indicadores_json()
        self._load_sugerencias_indicadores_json()
        yield

        auth_state = await self.get_state(AuthState)
        if not auth_state.user:
            self.is_loading_students = False
            return

        # Store teacher's name locally in this state
        nombres = auth_state.user.get("nombres", "")
        apellidos = auth_state.user.get("apellidos", "")
        self.teacher_name = f"{nombres} {apellidos}".strip()

        assignment = next((a for a in auth_state.user.get("asignaciones", []) if a.get("nivel") == "Primaria" and a.get("area") == "Aula"), None)

        if not assignment:
            logging.warning(f"No 'Aula' assignment found for user {auth_state.user.get('email')}")
            self.is_loading_students = False
            return

        self.assigned_grade = assignment.get("grado", "")
        self.assigned_section = assignment.get("seccion", "")

        try:
            grade_num = int(self.assigned_grade)
            # Grade mapping: 1-2 is Inicial, 3-8 is Primaria
            if 1 <= grade_num <= 2:
                self.areas_formacion = INICIAL_AREAS
            elif 3 <= grade_num <= 8:
                self.areas_formacion = PRIMARIA_AREAS
            else:
                self.areas_formacion = []

            # Lógica de selección de ciclo actualizada
            if 1 <= grade_num <= 2: # Grupo 1 y 2 (Educación Inicial)
                self.selected_ciclo = "educacion_inicial_4_5_anos"
            elif 3 <= grade_num <= 5:  # 1er, 2do, 3er Grado
                self.selected_ciclo = "primer_ciclo_1_3_grado"
            elif 6 <= grade_num <= 8:  # 4to, 5to, 6to Grado
                self.selected_ciclo = "segundo_ciclo_4_6_grado"
            else:
                self.selected_ciclo = ""
        except (ValueError, TypeError):
            self.selected_ciclo = ""
            self.areas_formacion = []
        
        try:
            col = get_collection("2025-2026")
            
            # --- Lógica para mostrar el nombre del grado correctamente ---
            grade_num = int(self.assigned_grade)
            if grade_num == 1:
                display_grade_str = "Grupo 1"
            elif grade_num == 2:
                display_grade_str = "Grupo 2"
            elif grade_num == 3:
                display_grade_str = "1er Grado"
            else:
                # Para 2do, 3ro, 4to, 5to, 6to
                display_grade_str = f"{grade_num - 2}do Grado"

            cursor = col.find({"estudiante_grado": int(self.assigned_grade), "estudiante_seccion": self.assigned_section})
            calificaciones_col = get_collection("calificaciones_inic_prim")
            loaded = []
            for doc in cursor:
                first_name = doc.get("estudiante_nombres", "").split(" ")[0]
                last_name = doc.get("estudiante_apellidos", "").split(" ")[0]
                full_name = f"{first_name} {last_name}".title()
                initials = f"{first_name[0]}{last_name[0]}" if first_name and last_name else ""
                
                # Cargar calificaciones existentes para este estudiante
                cedula = doc.get("estudiante_cedula", "")
                calificaciones_doc = calificaciones_col.find_one({"estudiante_cedula": cedula})

                # --- Calcular el Porcentaje de Culminación ---
                total_tasks = len(self.areas_formacion) + 1  # +1 para el informe descriptivo
                completed_tasks = 0
                
                # 1. Verificar si el informe está completo
                if calificaciones_doc:
                    resumen = calificaciones_doc.get("resumen_actuacion", {})
                    if resumen.get("fortalezas") and resumen.get("a_reforzar") and resumen.get("recomendaciones"):
                        completed_tasks += 1
                
                # 2. Contar áreas con al menos una calificación
                graded_areas_count = 0
                if calificaciones_doc and "areas_de_formacion" in calificaciones_doc:
                    for area_data in calificaciones_doc["areas_de_formacion"].values():
                        if isinstance(area_data, dict) and any(momento.get("actividades") for momento in area_data.values() if isinstance(momento, dict)):
                            graded_areas_count += 1
                completed_tasks += graded_areas_count
                completion_percentage = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0

                # Aplanar la estructura de calificaciones para la UI, que espera un dict simple.
                grades_for_ui = {}
                if calificaciones_doc:
                    areas_de_formacion = calificaciones_doc.get("areas_de_formacion", {})
                    for area, momentos in areas_de_formacion.items():
                        if area not in grades_for_ui:
                            grades_for_ui[area] = {}
                        if not isinstance(momentos, dict):
                            continue
                        for momento, data in momentos.items():
                            if not isinstance(data, dict) or "actividades" not in data:
                                continue
                            for actividad in data.get("actividades", []):
                                # Añadir verificación para manejar datos inconsistentes (actividad puede ser str o dict)
                                if isinstance(actividad, dict):
                                    # Prefer using activity 'id' as the key
                                    act_id = actividad.get("id")
                                    if act_id:
                                        grades_for_ui[area][act_id] = actividad.get("calificacion", "")
                                    else:
                                        # Fallback to descripcion when no id
                                        descripcion_key = actividad.get("descripcion", "").strip()
                                        if descripcion_key:
                                            grades_for_ui[area][descripcion_key] = actividad.get("calificacion", "")
                                else:
                                    # Si la actividad es solo un string, úsalo como clave (sin calificación)
                                    if isinstance(actividad, str) and actividad.strip():
                                        grades_for_ui[area][actividad.strip()] = ""
                loaded.append(Student(
                    id=str(doc.get("_id")),
                    cedula=doc.get("estudiante_cedula", ""),
                    name=full_name,
                    initials=initials, # type: ignore
                    grade=display_grade_str,
                    section=self.assigned_section,
                    completion_percentage=round(completion_percentage),
                    contact_email=doc.get("contact_email", ""),
                    parent_name=doc.get("parent_name", ""),
                    parent_phone=doc.get("parent_phone", ""),
                    informe_fortalezas="",
                    informe_areas_a_reforzar="",
                    informe_recomendaciones="",
                    grades=grades_for_ui.copy())
                ) # type: ignore
            
            # Ordenar la lista de estudiantes por cédula numéricamente
            loaded.sort(key=lambda s: int(s.cedula) if s.cedula.isdigit() else float('inf'))

            self.students = loaded
            if self.students:
                # Log a sample of flattened grades for the first student to help debugging
                sample = self.students[0]
                logging.info(f"[MaestraState] load_assigned_students -> first student cedula={sample.cedula}, grades_sample={sample.grades}")

            # --- Creación inicial de registros en la colección de calificaciones ---
            # Pre-poblar las áreas de formación basadas en el grado del profesor.
            initial_areas_de_formacion = {area: {} for area in self.areas_formacion}

            for student in loaded:
                # Usamos update_one con upsert=True para crear el documento solo si no existe.
                # $setOnInsert previene la sobreescritura de datos existentes.
                calificaciones_col.update_one(
                    {"estudiante_cedula": student.cedula},
                    {
                        "$setOnInsert": {
                            "grado": self.assigned_grade,
                            "seccion": self.assigned_section,
                            "resumen_actuacion": {"fortalezas": "", "a_reforzar": "", "recomendaciones": ""},
                            "areas_de_formacion": initial_areas_de_formacion
                        }
                    },
                    upsert=True
                )

        except Exception as e:
            logging.exception(f"Error loading maestra students: {e}")
            self.students = []
        self.is_loading_students = False