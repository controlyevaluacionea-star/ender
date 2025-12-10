import reflex as rx
from app.states.main_state import MainState, Student, Activity
from typing import Any, Dict
from reflex.components.radix.themes.layout.box import Box
from app.components.add_activity_dialog import add_activity_dialog


def grade_input(student: Student, activity: Activity) -> rx.Component:
    """An individual grade input cell."""
    return rx.el.div(
        rx.el.input(
            type="text",
            # Usar 'cedula' como identificador único del estudiante
            on_change=lambda val: MainState.set_grade(student["cedula"], activity["id"], val),
            on_blur=MainState.save_grade(student["cedula"], activity["id"], MainState.selected_momento),
            class_name="w-[40px] text-center bg-transparent border-b border-transparent focus:border-orange-500 hover:border-gray-300 outline-none text-xs font-medium text-gray-700 p-1 transition-colors placeholder-gray-300 uppercase",
            placeholder=rx.cond(MainState.is_literal_grading, "A-E", "-"),
            max_length=rx.cond(MainState.is_literal_grading, 1, 2),
            default_value=student["grades"][activity["id"]],
        ),
        class_name=rx.cond(
            MainState.pending_grades.contains(student["cedula"]) & MainState.pending_grades[student["cedula"]].contains(activity["id"]),
            # Estilo para calificación pendiente (fondo amarillo)
            "w-32 shrink-0 flex justify-center p-2 border-r border-gray-100 last:border-r-0 bg-yellow-100 transition-colors",
            # Estilo normal
            "w-32 shrink-0 flex justify-center p-2 border-r border-gray-100 last:border-r-0 transition-colors",
        ),
    )


def activity_header(activity: Activity) -> rx.Component:
    """Header for an activity column with tooltip."""
    return rx.popover.root(
        rx.popover.trigger(
            rx.el.button(
                rx.el.span(activity["description"], class_name="truncate max-w-[90px]"),
                rx.icon("chevron-down", size=12, class_name="ml-1 shrink-0 text-gray-400 group-hover:text-gray-600"),
                variant="ghost",
                color_scheme="gray",
                size="1",
                class_name="w-32 shrink-0 px-2 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider bg-gray-50 border-r border-gray-200 last:border-r-0 flex items-center justify-center group hover:bg-gray-100",
            )
        ),
        rx.popover.content(
            rx.el.div(
                rx.el.button(
                    rx.icon("pencil", size=14, class_name="mr-2"),
                    "Editar",
                    on_click=lambda: MainState.start_edit_activity(activity),
                    class_name="flex items-center w-full text-left px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100 rounded-md",
                ),
                rx.el.button(
                    rx.icon("trash-2", size=14, class_name="mr-2 text-red-500"),
                    rx.el.span("Eliminar", class_name="text-red-500"),
                    on_click=lambda: MainState.confirm_delete_activity(activity),
                    class_name="flex items-center w-full text-left px-3 py-1.5 text-sm hover:bg-red-50 rounded-md",
                ),
                class_name="flex flex-col gap-1 p-1.5 bg-white border border-gray-200 rounded-lg shadow-lg w-32",
            ),
            side="top",
            align="center",
        ),
    )


class DraggableRow(Box):
    """Un componente Box que soporta eventos de arrastrar y soltar."""
    on_drag_start: rx.EventHandler[lambda: []]
    on_drop: rx.EventHandler[lambda: []]
    on_drag_over: rx.EventHandler[lambda e: [e]]


@rx.memo
def student_row(student: Student, idx: int) -> rx.Component:
    """A single row in the gradebook."""
    # Usar nuestro nuevo componente DraggableRow en lugar de rx.box
    return DraggableRow.create(
        rx.el.div(
            # Número de fila (visible por defecto, oculto en hover)
            rx.el.span(
                idx + 1,
                class_name="text-gray-400 font-semibold text-xs group-hover:hidden"
            ),
            # Ícono de agarre (oculto por defecto, visible en hover)
            rx.icon(
                "grip-horizontal",
                class_name="h-4 w-4 text-gray-400 hidden group-hover:block",
            ),
            class_name="w-12 shrink-0 flex items-center justify-center border-r border-gray-100 p-3 cursor-grab active:cursor-grabbing",
        ),
        rx.el.div(
            rx.el.div(
                student["nombre_completo"], class_name="font-medium text-gray-900 truncate text-xs"
            ),
            class_name="w-64 shrink-0 flex items-center px-4 py-3 border-r border-gray-100",
        ),
        rx.foreach(
            MainState.activities,
            lambda activity: grade_input(student, activity),
        ),
        rx.el.div(
            rx.el.div(
                rx.el.span(
                    student["average_display"],
                    class_name=rx.cond(
                        student["average_numeric"] >= 10,
                        "inline-flex items-center justify-center w-8 h-6 bg-green-100 text-green-700 text-xs font-bold rounded",
                        rx.cond(
                            student["average_numeric"] > 0,
                            "inline-flex items-center justify-center w-8 h-6 bg-red-100 text-red-700 text-xs font-bold rounded",
                                    "text-gray-300 font-medium text-xs",
                        ),
                    ),
                ),
                class_name="flex items-center justify-center w-full",
            ),
            class_name="w-24 shrink-0 flex items-center justify-center px-4 py-3 border-l border-gray-100 ml-auto",
        ),
        class_name="flex min-w-full bg-white border-b border-gray-100 hover:bg-gray-50 group transition-colors font-['Helvetica',_sans-serif]",
        draggable=True,
        on_drag_start=MainState.set_dragged_student_id(student["cedula"]),
        on_drop=MainState.reorder_students(MainState.dragged_student_id, student["cedula"]),
        on_drag_over=rx.prevent_default,
        key=student["cedula"],
    )


def delete_confirmation_dialog() -> rx.Component:
    """A confirmation dialog for deleting an activity."""
    return rx.cond(
        MainState.show_delete_confirmation,
        rx.el.div(
            rx.el.div(
                class_name="fixed inset-0 bg-gray-900/50 transition-opacity z-40",
                on_click=MainState.cancel_delete,
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.div(rx.icon("alert-triangle", class_name="h-6 w-6 text-red-600"), class_name="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-100"),
                        rx.el.div(
                            rx.el.h3("Eliminar Actividad", class_name="text-lg font-semibold text-gray-900 text-center"),
                            rx.el.p(
                                "¿Estás seguro de que quieres eliminar esta actividad? Todas las calificaciones asociadas se perderán. Esta acción no se puede deshacer.",
                                class_name="text-sm text-gray-500 text-center mt-2",
                            ),
                            class_name="mt-3 text-center sm:mt-5",
                        ),
                    ),
                    rx.el.div(
                        rx.el.button("Eliminar", on_click=MainState.delete_activity, class_name="w-full justify-center rounded-md bg-red-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-500"),
                        rx.el.button("Cancelar", on_click=MainState.cancel_delete, class_name="mt-3 w-full justify-center rounded-md bg-white px-3 py-2 text-sm font-semibold text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50"),
                        class_name="mt-5 sm:mt-6 grid grid-cols-1 gap-y-2",
                    ),
                    class_name="relative transform overflow-hidden rounded-lg bg-white px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-lg sm:p-6",
                ),
                class_name="fixed inset-0 z-50 flex min-h-full items-center justify-center p-4 text-center",
            ),
            class_name="relative z-50",
        ),
    )


def student_loader() -> rx.Component:
    """Component for selecting class and loading students."""
    # Top controls and selectors
    controls = rx.el.div(
        rx.el.div(
            rx.el.label(
                "Área de Formación",
                class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5",
            ),
            rx.el.select(
                rx.el.option("Seleccionar Área", value="", disabled=True),
                rx.foreach(
                    MainState.area_options,
                    lambda option: rx.el.option(option, value=option),
                ),
                value=MainState.selected_area,
                on_change=MainState.set_selected_area,
                class_name="w-full bg-white border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-orange-500 focus:border-orange-500 block p-2.5 transition-colors shadow-sm",
            ),
            class_name="w-full",
        ),
        rx.el.div(
            rx.el.label(
                "Grado",
                class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5",
            ),
            rx.el.select(
                rx.el.option("Seleccionar Grado", value="", disabled=True),
                rx.foreach(
                    MainState.grade_options,
                    lambda option: rx.el.option(option, value=option),
                ),
                value=MainState.selected_grade,
                on_change=MainState.set_selected_grade,
                disabled=~MainState.show_grade_selector,
                class_name=rx.cond(
                    MainState.show_grade_selector, "w-full bg-white border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-orange-500 focus:border-orange-500 block p-2.5 transition-colors shadow-sm", "w-full bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg block p-2.5 opacity-50 cursor-not-allowed"
                ),
            ),
            class_name="w-full transition-opacity",
        ),
        rx.el.div(
            rx.el.label(
                "Sección",
                class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5",
            ),
            rx.el.select(
                rx.el.option("Seleccionar Sección", value="", disabled=True),
                rx.foreach(
                    MainState.section_options,
                    lambda option: rx.el.option(option, value=option),
                ),
                value=MainState.selected_section,
                on_change=MainState.set_selected_section,
                disabled=~MainState.show_section_selector,
                class_name=rx.cond(
                    MainState.show_section_selector, "w-full bg-white border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-orange-500 focus:border-orange-500 block p-2.5 transition-colors shadow-sm", "w-full bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg block p-2.5 opacity-50 cursor-not-allowed"
                ),
            ),
            class_name="w-full transition-opacity",
        ),
        rx.el.div(
            rx.el.label(
                "\xa0",
                class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5",
            ),
            rx.el.button(
                rx.cond(
                    MainState.is_loading_students,
                    rx.el.div(
                        rx.spinner(size="2", class_name="text-white mr-2"),
                        "Cargando...",
                        class_name="flex items-center justify-center",
                    ),
                    rx.el.div(
                        rx.icon("users", class_name="h-4 w-4 mr-2"),
                        "Cargar Estudiantes",
                        class_name="flex items-center justify-center",
                    ),
                ),
                on_click=MainState.load_students,
                disabled=(
                    (MainState.selected_area == "") |
                    (MainState.selected_grade == "") |
                    (MainState.selected_section == "")
                ),
                class_name="h-[42px] w-full px-6 bg-orange-600 hover:bg-orange-700 text-white text-sm font-medium rounded-lg transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center",
            ),
            class_name="w-full",
        ),
        class_name="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 items-end",
    )

    # Conditional gradebook (shown when students are loaded)
    gradebook = rx.cond(
        MainState.students.length() > 0,
        rx.el.div(
            rx.el.div( # Fila superior: Contador y Botón
                rx.el.div(
                    rx.el.span(
                        f"{MainState.students.length()} Estudiantes",
                        class_name="px-2.5 py-0.5 rounded-full bg-gray-100 text-gray-600 text-xs font-medium border border-gray-200",
                    ),
                ),
                rx.el.button(
                    rx.icon("plus", class_name="h-4 w-4 mr-1.5"),
                    "Nueva Actividad",
                    on_click=lambda: MainState.toggle_add_activity_dialog(True),
                    class_name="inline-flex items-center px-3 py-1.5 bg-white border border-gray-200 text-gray-700 text-xs font-semibold rounded-lg hover:bg-gray-50 hover:border-gray-300 transition-colors shadow-sm",
                ),
                class_name="flex items-center justify-between w-full mb-4",
            ),
            rx.el.div( # Fila inferior: Botones de momento
                rx.segmented_control.root(
                    rx.segmented_control.item(rx.el.span("1er Momento", class_name="hidden sm:inline"), rx.el.span("1er Mom.", class_name="inline sm:hidden"), value="1er Momento"),
                    rx.segmented_control.item(rx.el.span("2do Momento", class_name="hidden sm:inline"), rx.el.span("2do Mom.", class_name="inline sm:hidden"), value="2do Momento"),
                    rx.segmented_control.item(rx.el.span("3er Momento", class_name="hidden sm:inline"), rx.el.span("3er Mom.", class_name="inline sm:hidden"), value="3er Momento"),
                    value=MainState.selected_momento.replace("_", " ").title(),
                    on_change=MainState.set_selected_momento,
                    color_scheme="orange",
                    radius="full",
                    size="2",
                ),
                class_name="flex justify-center w-full mb-4",
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        "N°",
                        class_name="w-12 shrink-0 px-2 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-r border-gray-100 last:border-r-0",
                    ),
                    rx.el.div(
                        "Nombre del Estudiante",
                        class_name="w-64 shrink-0 px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider border-r border-gray-100 last:border-r-0",
                    ),
                    rx.foreach(MainState.activities, activity_header),
                    rx.el.div(
                        "Prom",
                        class_name="w-24 shrink-0 px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-l border-gray-100 ml-auto",
                    ),
                    class_name="flex min-w-full border-b bg-gray-50 sticky top-0 z-20 font-['Helvetica',_sans-serif]",
                ),
                rx.el.div(
                    rx.foreach(
                        MainState.students,
                        # Usar 'cedula' como key para el bucle de renderizado
                        lambda student, idx: student_row(student=student, idx=idx),
                    ),
                    class_name="flex flex-col min-w-full divide-y divide-gray-100",
                ),
                class_name="w-full overflow-x-auto border rounded-xl shadow-sm bg-white",
            ),
            class_name="animate-fade-in",
        ),
    )

    # Compose full component: controls, gradebook (if any), dialog
    return rx.el.div(
        rx.el.div(controls, class_name="bg-white p-6 rounded-xl border border-gray-200 shadow-sm mb-8"),
        gradebook,
        add_activity_dialog(),
        delete_confirmation_dialog(),
        class_name="w-full",
    )