import reflex as rx
from app.states.auth_state import AuthState
from app.states.maestra_state import MaestraState, Student
from app.components.shared import dashboard_loading, header
from reflex.components.radix.themes.layout.box import Box
from app.utils.mongo import get_collection
from app.components.gradebook import gradebook_table
import logging


def get_grade_value(student: Student, area: str, activity_name: str) -> str:
    """Return the grade for a given student/area/activity as a string.

    This avoids returning Reflex EventSpecs to component props. If no grade
    exists, return an empty string so the input `value` prop receives a
    valid `str`.
    """
    def _norm(s: str) -> str:
        return (s or "").strip().lower()

    # If any argument is a Reflex Var (present during compile/render time),
    # avoid performing Python-level dict access or DB lookups — return
    # an empty string so the input `value` prop stays valid and the
    # compiler doesn't try to encode Var objects for pymongo.
    if any(hasattr(x, "_js_expr") for x in (student, area, activity_name)):
        return ""

    try:
        # Accede de forma segura al diccionario de calificaciones del estudiante.
        # La estructura ya está aplanada en el estado como {area: {activity_name: grade}}.
        area_obj = student.grades.get(area, {})
        if isinstance(area_obj, dict):
            if activity_name in area_obj:
                found = str(area_obj.get(activity_name, "") or "")
                logging.info(f"[get_grade_value] Found grade in flattened for cedula={getattr(student,'cedula',None)} area={area} activity={activity_name} -> {found}")
                return found
            # Revisar estructura anidada por momento
            for momento_val in area_obj.values():
                if isinstance(momento_val, dict):
                    for actividad in momento_val.get("actividades", []):
                        if _norm(actividad.get("descripcion")) == _norm(activity_name):
                            found = str(actividad.get("calificacion", "") or "")
                            logging.info(f"[get_grade_value] Found grade in nested for cedula={getattr(student,'cedula',None)} area={area} activity={activity_name} -> {found}")
                            return found

        # Fallback: buscar por estudiante_cedula directamente en la colección de calificaciones
        try:
            col = get_collection("calificaciones_inic_prim")
            logging.info(f"[get_grade_value] Fallback DB lookup cedula={getattr(student,'cedula',None)} area={area} activity={activity_name}")
            doc = col.find_one({"estudiante_cedula": student.cedula})
            if doc:
                area_obj_db = doc.get("areas_de_formacion", {}).get(area, {})
                if isinstance(area_obj_db, dict):
                    for momento_val in area_obj_db.values():
                        if isinstance(momento_val, dict):
                            for actividad in momento_val.get("actividades", []):
                                if _norm(actividad.get("descripcion")) == _norm(activity_name):
                                    found = str(actividad.get("calificacion", "") or "")
                                    logging.info(f"[get_grade_value] Found grade in DB for cedula={student.cedula} area={area} activity={activity_name} -> {found}")
                                    return found
            else:
                logging.info(f"[get_grade_value] No DB document found for cedula={getattr(student,'cedula',None)}")
        except Exception as e:
            logging.exception(f"[get_grade_value] DB lookup failed: {e}")

        return ""
    except (AttributeError, TypeError):
        # Si student.grades no existe o hay algún otro problema, devuelve una cadena vacía.
        return ""
 

def _get_activity_identifier_var(activity) -> rx.Var[str]:
    """Helper to get the activity identifier (id or name) as a Reflex Var."""
    activity_id_var = activity.get("id")
    activity_name_var = activity.get("name")
    return rx.cond(activity_id_var != "", activity_id_var, activity_name_var)

 
def student_card(student: Student) -> rx.Component:
    """A card component displaying student information."""
    is_selected = MaestraState.editing_student.id == student.id
    return rx.el.div(
        rx.el.div( # type: ignore
            rx.el.div(
                rx.el.span(student.initials, class_name="text-xl font-bold"),
                class_name="h-14 w-14 rounded-full flex items-center justify-center border-2 border-white shadow-sm shrink-0",
                style={
                    "background_color": f"var(--{AuthState.selected_pastel_color}-3)",
                    "color": f"var(--{AuthState.selected_pastel_color}-11)",
                }
            ),
            rx.el.div(
                rx.el.h3(
                    student.name,
                    class_name="text-base font-bold text-gray-900 line-clamp-1",
                ),
                rx.el.p(
                    f"{student.grade} - {student.section}",
                    class_name="text-xs font-medium text-gray-500",
                ),
                class_name="flex flex-col",
            ),
            class_name="flex items-center gap-4 mb-4",
        ),
        rx.el.div(
            rx.el.div(
                rx.el.span(
                    "Progreso de Carga",
                    class_name="text-xs font-semibold text-gray-400 uppercase tracking-wide",
                ),
                rx.el.span(
                    f"{student.completion_percentage}%",
                    class_name=rx.cond(
                        student.completion_percentage == 100,
                        "px-2.5 py-0.5 rounded-full bg-green-100 text-green-700 text-xs font-bold",
                        "px-2.5 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-bold",
                    ),
                ),
                class_name="flex items-center justify-between w-full",
            ),
            class_name="pt-4 border-t border-gray-100",
        ),
        on_click=lambda: MaestraState.select_student(student.id),
        class_name=rx.cond(
            is_selected,
            "p-5 rounded-xl border-2 shadow-md cursor-pointer transition-all duration-200 transform scale-[1.02]",
            "bg-white p-5 rounded-xl border border-gray-200 shadow-sm hover:shadow-md cursor-pointer transition-all duration-200",
        ),
        style=rx.cond(
            is_selected,
            {"background_color": f"var(--{AuthState.selected_pastel_color}-2)", "border_color": f"var(--{AuthState.selected_pastel_color}-7)"},
            {"_hover": {"border_color": f"var(--{AuthState.selected_pastel_color}-4)"}},
        ),
    )


def report_builder_section(title: str, icon: str, color: str, preview_var: rx.Var, on_add, children: list[rx.Component]) -> rx.Component:
    """A reusable component for a section of the report builder."""
    return rx.el.div(
        rx.el.div(
            rx.icon(icon, size=18, class_name=f"text-{color}-700"),
            rx.el.h5(title, class_name=f"text-sm font-bold text-{color}-800"),
            class_name="flex items-center gap-2 mb-3",
        ),
        *children,
        rx.el.div(
            rx.el.p(preview_var, class_name="text-xs text-gray-500 italic flex-1"),
            rx.el.button(
                rx.icon("plus", size=14),
                on_click=on_add,
                size="1",
                variant="soft",
                color_scheme=AuthState.selected_pastel_color,
                high_contrast=True,
            ),
            class_name="flex items-center gap-2 mt-2 p-2 bg-gray-50 rounded-md",
        ),
        class_name=f"p-4 border border-{color}-200 bg-{color}-50 rounded-lg",
    )
def edit_student_panel() -> rx.Component:
    """Side panel for editing student details with slide-in animation."""
    is_open = MaestraState.editing_student.id != ""

    return rx.el.div(
        # Overlay
        rx.el.div(
            class_name=rx.cond(
                is_open,
                "absolute inset-0 bg-gray-900/20 backdrop-blur-sm transition-opacity duration-300 opacity-100 pointer-events-auto",
                "absolute inset-0 bg-gray-900/0 backdrop-blur-none transition-opacity duration-300 opacity-0 pointer-events-none",
            ),
            on_click=MaestraState.cancel_editing,
        ),
        # Panel
        rx.el.div(
            # Header
            rx.el.div(
                rx.el.h3(
                    rx.icon("clipboard-pen", size=20, class_name="mr-2"),
                    "Constructor de Informes",
                    class_name="flex items-center text-lg font-bold text-gray-900",
                ),
                rx.el.button(
                    rx.icon("x", size=20),
                    on_click=MaestraState.cancel_editing,
                    class_name="text-gray-500 hover:text-gray-700 p-1.5 hover:bg-gray-100 rounded-full transition-colors",
                ),
                class_name="flex items-center justify-between p-6 border-b border-gray-100 bg-white sticky top-0 z-10",
            ),
            # Body (profile + tabs)
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.div(
                            rx.el.span(MaestraState.editing_student.initials, class_name="text-xl font-bold"),
                            class_name="h-16 w-16 rounded-full flex items-center justify-center border-2 border-white shadow-md shrink-0",
                            style={
                                "background_color": f"var(--{AuthState.selected_pastel_color}-3)",
                                "color": f"var(--{AuthState.selected_pastel_color}-11)",
                            },
                        ),
                        rx.el.div(
                            rx.el.h4(MaestraState.editing_student.name, class_name="text-lg font-bold text-gray-900"),
                            rx.el.p(f"{MaestraState.editing_student.grade} - Sección {MaestraState.editing_student.section}", class_name="text-sm text-gray-500"),
                        ),
                        class_name="flex items-center gap-4",
                    ),
                    class_name="p-6 bg-gray-50 border-b border-gray-200",
                ),
                rx.el.div(
                    rx.cond(
                        MaestraState.selected_ciclo != "",
                        rx.tabs.root(
                            rx.tabs.list(
                                rx.tabs.trigger(rx.el.div(rx.icon("star", size=14, class_name="mr-1.5"), "Fortalezas", class_name="flex items-center"), value="fortalezas"),
                                rx.tabs.trigger(rx.el.div(rx.icon("pencil", size=14, class_name="mr-1.5"), "A reforzar", class_name="flex items-center"), value="reforzar"),
                                rx.tabs.trigger(rx.el.div(rx.icon("lightbulb", size=14, class_name="mr-1.5"), "Recomendaciones", class_name="flex items-center"), value="recomendaciones"),
                            ),
                            rx.tabs.content(
                                report_builder_section(
                                    "Fortalezas (Logros)",
                                    "thumbs-up",
                                    "green",
                                    MaestraState.informe_fortalezas_preview,
                                    MaestraState.add_fortaleza_to_report,
                                    [
                                        rx.el.select(rx.el.option("Verbo de Acción", value="", disabled=True), rx.foreach(MaestraState.verbos_accion, lambda v: rx.el.option(v, value=v)), on_change=MaestraState.set_fortaleza_verbo, value=MaestraState.fortaleza_verbo, class_name="w-full p-2 border rounded-md mb-2 bg-white"),
                                        rx.el.select(rx.el.option("Indicador de Frecuencia", value="", disabled=True), rx.foreach(MaestraState.indicadores_frecuencia_positiva, lambda f: rx.el.option(f, value=f)), on_change=MaestraState.set_fortaleza_frecuencia, value=MaestraState.fortaleza_frecuencia, class_name="w-full p-2 border rounded-md mb-2 bg-white"),
                                        rx.el.select(rx.el.option("Logro / Fortaleza", value="", disabled=True), rx.foreach(MaestraState.logros_fortalezas, lambda l: rx.el.option(l, value=l)), on_change=MaestraState.set_fortaleza_logro, value=MaestraState.fortaleza_logro, class_name="w-full p-2 border rounded-md bg-white"),
                                    ],
                                ),
                                rx.el.textarea(value=MaestraState.editing_student.informe_fortalezas, on_change=lambda v: MaestraState.update_editing_student("informe_fortalezas", v), placeholder="Informe de fortalezas generado...", class_name="w-full text-sm p-2 border rounded-md mt-4 min-h-[120px] bg-white"),
                                rx.el.button("Limpiar", on_click=lambda: MaestraState.clear_report_section("informe_fortalezas"), size="1", variant="ghost", color_scheme="gray", class_name="mt-1 text-xs"),
                                value="fortalezas", class_name="pt-4",
                            ),
                            rx.tabs.content(
                                report_builder_section(
                                    "Áreas a Reforzar",
                                    "target",
                                    "yellow",
                                    MaestraState.informe_refuerzo_preview,
                                    MaestraState.add_refuerzo_to_report,
                                    [
                                        rx.el.select(rx.el.option("Verbo a Reforzar", value="", disabled=True), rx.foreach(MaestraState.verbos_a_reforzar, lambda v: rx.el.option(v, value=v)), on_change=MaestraState.set_refuerzo_verbo, value=MaestraState.refuerzo_verbo, class_name="w-full p-2 border rounded-md mb-2 bg-white"),
                                        rx.el.select(rx.el.option("Indicador de Frecuencia", value="", disabled=True), rx.foreach(MaestraState.indicadores_frecuencia_negativa, lambda f: rx.el.option(f, value=f)), on_change=MaestraState.set_refuerzo_frecuencia, value=MaestraState.refuerzo_frecuencia, class_name="w-full p-2 border rounded-md mb-2 bg-white"),
                                        rx.el.select(rx.el.option("Área a Reforzar", value="", disabled=True), rx.foreach(MaestraState.areas_a_reforzar, lambda a: rx.el.option(a, value=a)), on_change=MaestraState.set_refuerzo_area, value=MaestraState.refuerzo_area, class_name="w-full p-2 border rounded-md bg-white"),
                                    ],
                                ),
                                rx.el.textarea(value=MaestraState.editing_student.informe_areas_a_reforzar, on_change=lambda v: MaestraState.update_editing_student("informe_areas_a_reforzar", v), placeholder="Informe de áreas a reforzar generado...", class_name="w-full text-sm p-2 border rounded-md mt-4 min-h-[120px] bg-white"),
                                rx.el.button("Limpiar", on_click=lambda: MaestraState.clear_report_section("informe_areas_a_reforzar"), size="1", variant="ghost", color_scheme="gray", class_name="mt-1 text-xs"),
                                value="reforzar", class_name="pt-4",
                            ),
                            rx.tabs.content(
                                report_builder_section(
                                    "Recomendaciones",
                                    "book-open",
                                    "blue",
                                    MaestraState.informe_recomendacion_preview,
                                    MaestraState.add_recomendacion_to_report,
                                    [
                                        rx.el.select(rx.el.option("Frase de Inicio", value="", disabled=True), rx.foreach(MaestraState.frases_recomendacion_inicio, lambda f: rx.el.option(f, value=f)), on_change=MaestraState.set_recomendacion_inicio, value=MaestraState.recomendacion_inicio, class_name="w-full p-2 border rounded-md mb-2 bg-white"),
                                        rx.el.select(rx.el.option("Recomendación", value="", disabled=True), rx.foreach(MaestraState.recomendaciones_ser_convivir, lambda r: rx.el.option(r, value=r)), on_change=MaestraState.set_recomendacion_texto, value=MaestraState.recomendacion_texto, class_name="w-full p-2 border rounded-md bg-white"),
                                    ],
                                ),
                                rx.el.textarea(value=MaestraState.editing_student.informe_recomendaciones, on_change=lambda v: MaestraState.update_editing_student("informe_recomendaciones", v), placeholder="Informe de recomendaciones generado...", class_name="w-full text-sm p-2 border rounded-md mt-4 min-h-[120px] bg-white"),
                                rx.el.button("Limpiar", on_click=lambda: MaestraState.clear_report_section("informe_recomendaciones"), size="1", variant="ghost", color_scheme="gray", class_name="mt-1 text-xs"),
                                value="recomendaciones", class_name="pt-4",
                            ),
                            default_value="fortalezas",
                            class_name="w-full",
                        )
                    ),
                    class_name="p-6 pb-24",
                ),
                # Make the scrolling area occupy remaining height
                class_name="flex-1 overflow-y-auto",
            ),
            # Footer actions
            rx.el.div(
                rx.button(
                    "Cancelar",
                    variant="soft",
                    color_scheme="gray",
                    on_click=MaestraState.cancel_editing,
                    high_contrast=True,
                ),
                rx.button(
                    rx.el.div(
                        rx.icon("save", size=16, class_name="mr-2"),
                        "Guardar Cambios",
                        class_name="flex items-center",
                    ),  # type: ignore
                    variant="solid",
                    color_scheme=AuthState.selected_pastel_color,
                    on_click=MaestraState.save_student_changes,
                ),
                class_name="flex justify-end gap-3 p-4 border-t border-gray-100 bg-white absolute bottom-0 left-0 right-0 z-10",
            ),
            class_name=rx.cond(
                is_open,
                "w-full max-w-md bg-white h-full shadow-2xl flex flex-col relative z-50 ml-auto border-l border-gray-100 transition-transform duration-300 ease-out translate-x-0 pointer-events-auto",
                "w-full max-w-md bg-white h-full shadow-2xl flex flex-col relative z-50 ml-auto border-l border-gray-100 transition-transform duration-300 ease-in translate-x-full pointer-events-none",
            ),
        ),
        class_name="fixed inset-0 z-50 flex justify-end pointer-events-none overflow-hidden",
    )


def add_activity_dialog() -> rx.Component:
    """A dialog to add a new evaluative activity."""
    return rx.dialog.root(
        rx.dialog.trigger(
            rx.button(
                rx.icon("plus", class_name="mr-2"),
                "Añadir Actividad",
                color_scheme=AuthState.selected_pastel_color,
                class_name="h-11",
                on_click=MaestraState.open_activity_dialog,
            )
        ),
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(
                    MaestraState.is_editing_activity,
                    "Editar Actividad Evaluativa",
                    "Añadir Nueva Actividad Evaluativa"
                )
            ),
            rx.dialog.description(
                "Completa los detalles de la nueva actividad para el área de formación seleccionada.",
                class_name="mb-4",
            ),
            rx.flex(
                rx.text("Fecha de Evaluación", as_="div", size="2", mb="1", weight="bold"),
                rx.input(
                    type="date",
                    on_change=MaestraState.set_new_activity_date,
                    value=MaestraState.new_activity_date,
                ),
                rx.text("Seleccionar Indicador de Evaluación", as_="div", size="2", mt="3", mb="1", weight="bold"),
                rx.cond(
                    ~MaestraState.is_custom_indicator,
                    rx.select.root(
                        rx.select.trigger(placeholder="Seleccionar de la lista..."),
                        rx.select.content(
                            rx.foreach(
                                MaestraState.suggested_indicators,
                                lambda indicador: rx.select.item(indicador, value=indicador)
                            )
                        ),
                        color_scheme=AuthState.selected_pastel_color,
                        on_change=MaestraState.set_new_activity_indicator,
                        value=MaestraState.new_activity_indicator,
                    )
                ),
                rx.cond(
                    MaestraState.is_custom_indicator,
                    rx.text_area(
                        placeholder="Escribe el nuevo indicador de evaluación...",
                        on_change=MaestraState.set_custom_activity_indicator,
                        value=MaestraState.custom_activity_indicator,
                    )
                ),
                rx.button(
                    rx.cond(MaestraState.is_custom_indicator, "Seleccionar de la lista", "Añadir indicador personalizado"),
                    on_click=MaestraState.toggle_custom_indicator,
                    variant="ghost", size="1", mt="2"
                ),
                direction="column", spacing="3",
            ),
            rx.flex(
                rx.dialog.close(rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=MaestraState.close_activity_dialog)),
                rx.dialog.close(rx.button("Guardar Actividad", on_click=MaestraState.add_new_activity, color_scheme=AuthState.selected_pastel_color)),
                spacing="3", mt="4", justify="end",
            ),
        ),
        open=MaestraState.show_activity_dialog,
    )

def delete_confirmation_dialog() -> rx.Component:
    """A confirmation dialog for deleting an activity."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Eliminar Actividad"),
            rx.dialog.description(
                "¿Estás seguro de que quieres eliminar esta actividad? Todas las calificaciones asociadas se perderán. Esta acción no se puede deshacer.",
                class_name="mb-4",
            ),
            rx.flex(
                rx.dialog.close(rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=MaestraState.cancel_delete)),
                rx.dialog.close(rx.button("Eliminar", on_click=MaestraState.delete_activity, color_scheme="red")),
                spacing="3", mt="4", justify="end",
            ),
        ),
        open=MaestraState.show_delete_confirmation,
    )


def evaluation_registry_view() -> rx.Component:
    return rx.el.div(
        rx.el.h2("Registro de Evaluación por Área", class_name="text-2xl font-bold text-gray-900 mb-4"),
        rx.card(
            rx.el.div(
                rx.el.div(
                    rx.el.label(
                        "Área de Formación",
                        class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5",
                    ),
                    rx.el.select(
                        rx.el.option("Seleccionar Área", value="", disabled=True),
                        rx.foreach(
                            MaestraState.areas_formacion,
                            lambda area: rx.el.option(area, value=area),
                        ),
                        value=MaestraState.selected_area,
                        on_change=MaestraState.set_selected_area,
                        color_scheme=AuthState.selected_pastel_color,
                        class_name="w-full bg-white border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-emerald-500 focus:border-emerald-500 block p-2.5 transition-colors shadow-sm h-11",
                    ),
                    class_name="flex-1",
                ),
                rx.cond(
                    MaestraState.selected_area != "",
                    add_activity_dialog(),
                ),
                class_name="flex items-end gap-4",
            ),
            class_name="mb-6",
        ),
        rx.cond(
            MaestraState.selected_area != "",
            rx.el.div(
                # Tabla de Estudiantes y Calificaciones
                rx.el.div(
                    rx.cond(
                        MaestraState.students.length() > 0,
                        rx.el.div(
                            # Use shared gradebook table component (parametrized)
                            gradebook_table(
                                MaestraState.students,
                                MaestraState.current_area_activities,
                                set_grade_factory=lambda student, activity: (lambda val: MaestraState.set_student_grade_local(student.id, _get_activity_identifier_var(activity), val)),
                                save_grade_factory=lambda student, activity: MaestraState.save_student_grade(student.cedula, _get_activity_identifier_var(activity)),
                                start_edit_activity_fn=MaestraState.start_edit_activity,
                                confirm_delete_activity_fn=MaestraState.confirm_delete_activity,
                                pending_grades_var=MaestraState.pending_grades,
                                is_literal_grading_var=MaestraState.is_literal_grading,
                                dragged_student_id_var=None,
                                set_dragged_student_id_fn=None,
                                reorder_students_fn=None,
                            ),
                            class_name="overflow-x-auto rounded-lg border border-gray-200 shadow-sm",
                        ),
                        # Mensaje si no hay estudiantes
                        rx.el.div(
                            rx.icon("users", class_name="h-12 w-12 text-gray-300 mb-4"),
                            rx.el.h3("No se encontraron estudiantes", class_name="text-lg font-medium text-gray-900"),
                            rx.el.p("Verifica que tienes estudiantes asignados a tu grado/sección.", class_name="text-gray-500 text-center mt-1"),
                            class_name="flex flex-col items-center justify-center py-24 bg-white rounded-xl border border-gray-200 shadow-sm border-dashed",
                        )
                    ),
                ),
            ),
            rx.el.div(
                rx.icon("arrow-left", class_name="h-12 w-12 text-gray-300 mb-4"),
                rx.el.h3("Selecciona un Área de Formación", class_name="text-lg font-medium text-gray-900"),
                rx.el.p("Para ver el registro de evaluación, selecciona un área del menú desplegable.", class_name="text-gray-500 text-center mt-1"),
                class_name="flex flex-col items-center justify-center py-24 bg-white rounded-xl border border-gray-200 shadow-sm border-dashed",
            )
        ),
        delete_confirmation_dialog(),
    )


def maestra_dashboard() -> rx.Component:
    """The dashboard page for maestras (homeroom/guidance)."""
    return rx.box(
        rx.el.div(
            header(),
            rx.el.main(
                rx.el.div(
                    rx.el.div(
                        rx.el.h1(
                            rx.cond(
                                MaestraState.teacher_first_name,
                                f"Bienvenida, {MaestraState.teacher_first_name}",
                                "Bienvenida"
                            ),
                            class_name="text-2xl font-bold text-gray-900",
                        ),
                        rx.el.p(
                            "Gestiona los perfiles e información académica de los estudiantes.",
                            class_name="text-gray-500 mt-1",
                        ),
                        class_name="mb-8",
                    ),
                    rx.el.div(
                        # Selector para pantallas grandes (desktop)
                        rx.el.div(
                            rx.segmented_control.root(
                                rx.segmented_control.item("Resumen de Actuación", value="Resumen de Actuación"),
                                rx.segmented_control.item("Registro de Evaluación", value="Registro de Evaluación por Área"),
                                value=MaestraState.selected_action,
                                on_change=MaestraState.set_selected_action,
                                radius="full",
                                color_scheme=AuthState.selected_pastel_color,
                                size="2",
                            ),
                            display=["none", "none", "flex", "flex"] # Oculto en móvil y tablet, visible en desktop
                        ),
                        # Selector para pantallas pequeñas (móvil/tablet)
                        rx.el.div(
                            rx.select.root(
                                rx.select.trigger(placeholder="Seleccionar vista..."),
                                rx.select.content(
                                    rx.select.item("Resumen de Actuación", value="Resumen de Actuación"),
                                    rx.select.item("Registro de Evaluación", value="Registro de Evaluación por Área"),
                                ),
                                value=MaestraState.selected_action,
                                color_scheme=AuthState.selected_pastel_color,
                                on_change=MaestraState.set_selected_action,
                            ),
                            display=["flex", "flex", "none", "none"] # Visible en móvil y tablet, oculto en desktop
                        ),
                        class_name="w-full flex justify-center mb-8 px-4 md:px-0"
                    ),
                    rx.match(
                        MaestraState.selected_action,
                        ("Resumen de Actuación", 
                            rx.card(
                                rx.cond(
                                    MaestraState.students.length() > 0,
                                    rx.el.div(
                                        rx.el.div(
                                            rx.el.h2(
                                                "Listado de Estudiantes",
                                                class_name="text-lg font-bold text-gray-900",
                                            ),
                                            rx.el.span(
                                                f"{MaestraState.students.length()} Estudiantes",
                                                class_name="px-2.5 py-0.5 rounded-full bg-gray-100 text-gray-600 text-xs font-medium border border-gray-200",
                                            ),
                                            class_name="flex items-center gap-3 mb-6",
                                        ),
                                        rx.el.div(
                                            rx.foreach(MaestraState.students, student_card),
                                            class_name="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 animate-fade-in",
                                        ),
                                    ),
                                    rx.cond(
                                        MaestraState.is_loading_students,
                                        rx.el.div(
                                            rx.spinner(
                                                size="3"
                                            ),
                                            rx.el.p(
                                                "Cargando perfiles de estudiantes...",
                                                class_name="text-gray-500",
                                            ),
                                            class_name="flex flex-col items-center justify-center py-24",
                                        ),
                                        rx.el.div(
                                            rx.icon(
                                                "users",
                                                class_name="h-12 w-12 text-gray-300 mb-4",
                                            ),
                                            rx.el.h3(
                                                "No se encontraron estudiantes",
                                                class_name="text-lg font-medium text-gray-900",
                                            ),
                                            rx.el.p(
                                                "No se encontraron registros de estudiantes para su clase asignada.",
                                                class_name="text-gray-500 text-center mt-1",
                                            ),
                                            class_name="flex flex-col items-center justify-center py-24",
                                        ),
                                    ),
                                ),
                            )
                        ),
                        ("Registro de Evaluación por Área", evaluation_registry_view()),
                        rx.el.div(),
                    ),
                    class_name="max-w-7xl mx-auto w-full", # Contenedor principal más estándar
                ),
                class_name="flex-1 p-8 overflow-y-auto bg-gray-50",
            ),
            class_name="flex flex-col h-screen w-full",
        ),
        edit_student_panel(),
        class_name="font-['Open_Sans']",
    )