import reflex as rx
from reflex.vars.base import Var
from app.states.auth_state import AuthState
from app.states.main_state import MainState, TeacherData
from app.states.coordinator_state import CoordinatorState, SUBJECT_ABBREVIATIONS
from app.components.shared import dashboard_loading, header
from app.components.sidebar import sidebar
from app.pages.profile_page import profile_view 


def stat_card(
    label: str, value: str, icon: str, icon_class: str, bg_class: str
) -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.icon(icon, class_name=icon_class, size=18),
            class_name=f"h-9 w-9 rounded-full {bg_class} flex items-center justify-center mb-2",
        ),
        rx.el.div(
            rx.el.p(label, class_name="text-xs font-medium text-gray-500"),
            rx.el.h3(value, class_name="text-lg font-bold text-gray-900"),
        ),
        class_name="bg-white p-3 rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-shadow flex-1",
    )


def stats_section() -> rx.Component:
    return rx.el.div(
        stat_card("PG", CoordinatorState.class_average.to_string(), "calculator", "text-blue-600", "bg-blue-100"),
        stat_card("Nota Más Alta", CoordinatorState.highest_average.to_string(), "trophy", "text-emerald-600", "bg-emerald-100"),
        stat_card("Nota Más Baja", CoordinatorState.lowest_average.to_string(), "trending-down", "text-red-600", "bg-red-100"),
        stat_card("Tasa de Aprobación", CoordinatorState.passing_rate, "users", "text-violet-600", "bg-violet-100"),
        stat_card("Inasistencias", CoordinatorState.total_absences.to_string(), "user-x", "text-orange-600", "bg-orange-100"),
        stat_card("Asistencias", CoordinatorState.total_attendances.to_string(), "user-check", "text-cyan-600", "bg-cyan-100"),
        class_name="flex gap-4 w-full items-stretch",
    )


def subject_header(subject: str) -> rx.Component:
    display = SUBJECT_ABBREVIATIONS.get(subject, subject)
    return rx.el.th(
        rx.el.div(display, class_name="whitespace-normal break-words text-sm", title=subject),
        class_name="px-3 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-l border-gray-100 min-w-[60px] sticky top-0 bg-gray-50 z-30",
    )


def score_cell(student: dict, subject: str, score: float) -> rx.Component:
    is_high_school = CoordinatorState.selected_grade.contains("Año")
    formatted_score = rx.cond(score.to(int) < 10, "0" + score.to_string(), score.to_string())
    
    input_component = rx.cond(
        is_high_school,
        rx.input(
            value=rx.cond(score == "N/A", "", formatted_score),
            on_change=CoordinatorState.set_average_local(student["id"], subject),
            on_blur=CoordinatorState.save_average(student["id"], subject),
            type="number",
            class_name=rx.cond(
                rx.cond(score == "N/A", 0, score.to(int)) >= 10,
                "w-12 text-center bg-transparent font-medium text-gray-800 focus:bg-white focus:ring-2 focus:ring-indigo-200 rounded-md",
                "w-12 text-center bg-transparent font-bold text-red-600 focus:bg-white focus:ring-2 focus:ring-red-200 rounded-md"
            ),
            padding="1",
        ),
        rx.input(
            value=rx.cond(score == "N/A", "", score),
            on_change=CoordinatorState.set_primary_grade_local(student["id"], subject),
            on_blur=CoordinatorState.save_primary_grade(student["id"], subject),
            type="text",
            max_length=1,
            class_name="w-12 text-center bg-transparent font-medium text-gray-800 focus:bg-white focus:ring-2 focus:ring-indigo-200 rounded-md uppercase",
            padding="1",
        ),
    )
    return rx.el.td(input_component, class_name="px-4 py-3 text-center whitespace-normal break-words border-l border-gray-100")


def student_row(student: dict, index: int) -> rx.Component:
    try:
        if hasattr(index, "_js_expr"):
            display_idx = Var(_js_expr=f"({index._js_expr} + 1)")
        else:
            display_idx = str(index + 1)
    except Exception:
        display_idx = str(index)

    return rx.el.tr(
        rx.el.td(
            rx.el.div(display_idx, class_name="text-sm text-gray-700"),
            class_name="px-3 py-4 text-sm sticky left-0 bg-white z-10 border-r border-gray-100 text-center w-12",
        ),
        rx.el.td(
            rx.el.div(
                rx.el.span(student["name"], title=student.get("name", ""), class_name="font-medium text-gray-900 whitespace-nowrap truncate max-w-full"),
                rx.el.button(
                    rx.icon("file-spreadsheet", size=14),
                    on_click=CoordinatorState.generate_student_report(student["id"]),
                    class_name="ml-3 text-gray-400 hover:text-indigo-600 transition-colors",
                    title="Generar Boletín Informativo",
                ),
                rx.el.button(
                    rx.icon("bar-chart-2", size=14),
                    on_click=lambda: rx.redirect(f"/student-performance?student_id={student['id']}"),
                    class_name="ml-2 text-gray-400 hover:text-green-600 transition-colors",
                    title="Ver Rendimiento Individual",
                ),
                class_name="flex items-center",
            ),
            class_name="px-6 py-4 whitespace-nowrap text-sm sticky left-12 bg-white z-10 border-r border-gray-100 shadow-[4px_0_8px_-4px_rgba(0,0,0,0.05)] w-72 max-w-[420px]",
        ),
        rx.foreach(CoordinatorState.subjects, lambda subject: score_cell(student, subject, student["averages"].get(subject, "N/A"))),
        rx.cond(
            CoordinatorState.subjects.length() > 0,
            rx.fragment(
                    rx.el.td(
                        rx.input(
                            value=student["absences"].to_string(),
                            on_change=CoordinatorState.set_attendance_local(student["id"], "absences"),
                            on_blur=CoordinatorState.save_attendance(student["id"], "absences"),
                            type="number",
                            class_name="w-12 text-center bg-transparent font-medium text-orange-600 focus:bg-white focus:ring-2 focus:ring-orange-200 rounded-md",
                            padding="1",
                        ),
                        class_name="px-3 py-2 text-center whitespace-normal break-words border-l border-gray-100",
                    ),
                    rx.el.td(
                        rx.input(
                            value=student["attendances"].to_string(),
                            on_change=CoordinatorState.set_attendance_local(student["id"], "attendances"),
                            on_blur=CoordinatorState.save_attendance(student["id"], "attendances"),
                            type="number",
                            class_name="w-12 text-center bg-transparent font-medium text-cyan-600 focus:bg-white focus:ring-2 focus:ring-cyan-200 rounded-md",
                            padding="1",
                        ),
                        class_name="px-3 py-2 text-center whitespace-normal break-words border-l border-gray-100",
                    ),
            ),
        ),
        rx.cond(
            (CoordinatorState.subjects.length() > 0) | (CoordinatorState.selected_grade.contains("Grado")),
            rx.el.td(
                rx.cond(student["overall_average"] != "N/A", rx.el.div(
                    rx.el.span(
                        rx.cond(student["overall_average"].to(int) < 10, "0" + student["overall_average"].to_string(), student["overall_average"].to_string()),
                        class_name=rx.cond(student["overall_average"].to(int) >= 10, "inline-flex items-center justify-center w-12 h-6 bg-green-100 text-green-700 text-xs font-bold rounded", "inline-flex items-center justify-center w-12 h-6 bg-red-100 text-red-700 text-xs font-bold rounded"),
                    ),
                    class_name="flex justify-center",
                )),
                class_name="px-4 py-3 whitespace-normal break-words text-center border-l border-gray-200 bg-gray-50 sticky right-0 z-10 shadow-[-4px_0_8px_-4px_rgba(0,0,0,0.05)]",
            ),
        ),
        class_name="hover:bg-gray-50 transition-colors",
    )


def results_table() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    rx.el.h3("Reporte de Rendimiento Académico", class_name="text-lg font-bold text-gray-900"),
                    rx.el.span(f"{CoordinatorState.students_data.length()} Estudiantes", class_name="ml-3 px-2.5 py-0.5 rounded-full bg-gray-100 text-gray-600 text-xs font-medium border border-gray-200"),
                    class_name="flex items-center",
                ),
                rx.el.div(
                    # BOTON IMPRIMIR LOTE
                    rx.el.button(
                        rx.icon("printer", class_name="h-4 w-4 mr-2"),
                        "Imprimir Lote",
                        on_click=CoordinatorState.generate_batch_report,
                        class_name="flex items-center px-4 py-1.5 text-sm font-bold text-white bg-indigo-600 hover:bg-indigo-700 shadow-md transition-colors rounded-lg mr-3",
                    ),
                    rx.popover.root(
                        rx.popover.trigger(
                            rx.button(
                                rx.icon("download", class_name="h-4 w-4 mr-2 text-white"),
                                "Exportar",
                                variant="solid",
                                class_name="flex items-center px-3 py-1.5 text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 shadow-md transition-colors rounded-lg",
                            )
                        ),
                        rx.popover.content(
                            rx.el.div(
                                rx.el.p("Exportar como", class_name="text-xs font-semibold text-gray-500 px-3 pt-2 pb-1"),
                                rx.el.div(class_name="h-px bg-gray-100 my-1"),
                                rx.el.button(rx.el.div(rx.icon("file-text", class_name="h-4 w-4 text-indigo-600 mr-2"), "PDF", class_name="flex items-center w-full"), on_click=CoordinatorState.export_report, class_name="flex items-center px-3 py-2 text-sm text-gray-700 hover:bg-indigo-50 rounded-md transition-colors"),
                                rx.el.button(rx.el.div(rx.icon("grid", class_name="h-4 w-4 text-indigo-600 mr-2"), "Excel", class_name="flex items-center w-full"), on_click=CoordinatorState.export_report_excel, class_name="flex items-center px-3 py-2 text-sm text-gray-700 hover:bg-indigo-50 rounded-md transition-colors"),
                                rx.el.div(class_name="h-px bg-gray-100 my-1"),
                                rx.el.button("Cancelar", class_name="flex items-center px-3 py-2 text-sm text-gray-600 hover:bg-gray-50 rounded-md transition-colors"),
                                class_name="flex flex-col gap-1 p-1.5 bg-white border border-gray-200 rounded-lg shadow-lg w-44",
                            ),
                            side="bottom", align="end",
                        ),
                    ),
                    class_name="flex items-center"
                ),
                class_name="p-6 border-b border-gray-200 flex items-center justify-between bg-white rounded-t-xl",
            ),
            rx.el.div(
                    rx.el.table(
                        rx.el.thead(
                        rx.el.tr(
                                rx.el.th("N°", class_name="px-3 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider sticky left-0 top-0 bg-gray-50 z-30 border-r border-gray-200 shadow-[4px_0_8px_-4px_rgba(0,0,0,0.05)] w-12"),
                                rx.el.th("Nombre del Estudiante", class_name="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider sticky left-12 top-0 bg-gray-50 z-20 border-r border-gray-200 shadow-[4px_0_8px_-4px_rgba(0,0,0,0.05)] w-56 max-w-[360px]"),
                            rx.cond(
                                CoordinatorState.subjects.length() > 0,
                                rx.fragment(
                                    rx.foreach(CoordinatorState.subjects, subject_header),
                                    rx.el.th("Inas.", class_name="px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-l border-gray-100 sticky top-0 bg-gray-50 z-40"),
                                    rx.el.th("Asis.", class_name="px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-l border-gray-100 sticky top-0 bg-gray-50 z-40"),
                                    rx.el.th("PG", class_name="px-4 py-3 text-center text-xs font-bold text-gray-700 uppercase tracking-wider sticky right-0 top-0 bg-gray-100 z-40 border-l border-gray-200 shadow-[-4px_0_8px_-4px_rgba(0,0,0,0.05)]"),
                                ),
                                rx.fragment(),
                            )
                        ),
                        class_name="bg-gray-50 shadow-sm ring-1 ring-gray-100",
                    ),
                    rx.el.tbody(
                        rx.foreach(CoordinatorState.students_data, lambda student, idx: student_row(student, idx)),
                        class_name="bg-white divide-y divide-gray-200",
                    ),
                    class_name="w-full table-fixed",
                ),
                class_name="overflow-x-auto max-h-[60vh] overflow-y-auto",
            ),
            class_name="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden animate-fade-in",
        )
    )


def coordinator_view() -> rx.Component:
    """The main view for the coordinator dashboard."""
    return rx.el.div(
        rx.el.div(
            rx.el.h3("Seleccione un grado y sección para ver el rendimiento académico", class_name="text-lg font-bold text-gray-900 mb-4"),
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.label("Grado", class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5"),
                        # CORRECCION: Uso de rx.select para evitar "caja dentro de caja"
                        rx.select(
                            CoordinatorState.grade_options,
                            placeholder="Seleccionar Grado",
                            value=CoordinatorState.selected_grade,
                            on_change=CoordinatorState.set_selected_grade,
                            class_name="w-full",
                            size="3" # Tamaño adecuado
                        ),
                        class_name="w-full sm:w-64",
                    ),
                    rx.el.div(
                        rx.el.label("Sección", class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5"),
                        # CORRECCION: Uso de rx.select
                        rx.select(
                            CoordinatorState.section_options,
                            placeholder="...",
                            value=CoordinatorState.selected_section,
                            on_change=CoordinatorState.set_selected_section,
                            class_name="w-full",
                            size="3"
                        ),
                        class_name="w-full sm:w-64",
                    ),
                    rx.el.div(
                        rx.el.label("\xa0", class_name="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5"),
                        rx.el.button(
                            rx.cond(
                                CoordinatorState.is_loading_data,
                                rx.el.div(rx.spinner(size="2", class_name="text-white mr-2"), "Cargando...", class_name="flex items-center"),
                                rx.el.div(rx.icon("search", class_name="h-4 w-4 mr-2"), "Ver Reporte", class_name="flex items-center"),
                            ),
                            on_click=CoordinatorState.load_students_for_section,
                            disabled=CoordinatorState.is_loading_data | (CoordinatorState.selected_grade == "") | (CoordinatorState.selected_section == ""),
                            class_name="h-[42px] px-6 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium rounded-lg transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center min-w-[140px]",
                        ),
                        class_name="w-full sm:w-auto",
                    ),
                    class_name="flex flex-col sm:flex-row items-start sm:items-end gap-4",
                ),
            ),
            class_name="bg-white p-6 rounded-xl border border-gray-200 shadow-sm mb-8",
        ),
        rx.cond(
            CoordinatorState.students_data.length() > 0,
            rx.el.div(stats_section(), results_table(), class_name="flex flex-col gap-6"),
            rx.cond(
                CoordinatorState.is_loading_data,
                rx.el.div(rx.spinner(size="3", class_name="text-indigo-600 mb-4"), rx.el.p("Procesando registros académicos...", class_name="text-gray-500"), class_name="flex flex-col items-center justify-center py-12 bg-white rounded-xl border border-gray-100 shadow-sm"),
                rx.el.div(rx.icon("bar-chart-2", class_name="h-12 w-12 text-gray-300 mb-4"), rx.el.h3("No Hay Datos Para Mostrar", class_name="text-lg font-medium text-gray-900"), rx.el.p("Utilice los filtros de arriba para cargar los datos.", class_name="text-gray-500 text-center max-w-xs mt-1"), class_name="flex flex-col items-center justify-center py-20 bg-white rounded-xl border border-gray-200 border-dashed shadow-sm"),
            ),
        ),
        class_name="max-w-[1600px] mx-auto w-full animate-fade-in",
    )


def coordinator_dashboard() -> rx.Component:
    return rx.box(
        rx.cond(
            MainState.is_loading,
            dashboard_loading(),
            rx.box(
                sidebar(),
                rx.box(
                    header(),
                    rx.box(
                        rx.match(
                            MainState.current_view,
                            ("coordinator_overview", coordinator_view()),
                            ("profile", profile_view()),
                            coordinator_view(),
                        ),
                        as_="main",
                        class_name="flex-1 p-4 md:p-8 overflow-y-auto bg-gray-50",
                    ),
                    class_name=MainState.main_content_class,
                ),
                class_name="flex h-screen w-full overflow-hidden",
            ),
        ),
        class_name="font-['Open_Sans']",
    )