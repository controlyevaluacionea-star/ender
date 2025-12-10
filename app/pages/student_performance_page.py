import reflex as rx
from app.states.student_performance_state import StudentPerformanceState


def stat_card(
    label: str,
    value: str,
    icon_name: str,
    subtext: str = "",
    trend_color: str = "text-gray-400",
) -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.icon(icon_name, class_name="h-6 w-6 text-blue-600"),
                class_name="p-3 bg-blue-50 rounded-lg",
            ),
            rx.el.div(
                rx.el.p(label, class_name="text-sm font-medium text-gray-500"),
                rx.el.h3(value, class_name="text-2xl font-bold text-gray-900 mt-1"),
            ),
            class_name="flex items-start gap-4",
        ),
        rx.cond(
            subtext != "",
            rx.el.div(
                rx.el.span(
                    subtext, class_name=f"text-xs font-medium {trend_color} mt-4 block"
                )
            ),
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm hover:shadow-md transition-shadow",
    )


def grades_bar_chart() -> rx.Component:
    return rx.el.div(
        rx.el.h3(
            "Comparativa: Estudiante vs Sección",
            class_name="text-lg font-semibold mb-4",
        ),
        rx.cond(
            StudentPerformanceState.bar_chart_data.length() > 0,
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(
                    horizontal=True, vertical=False, class_name="opacity-25"
                ),
                rx.recharts.graphing_tooltip(
                    separator=" : ",
                    content_style={
                        "backgroundColor": "white",
                        "borderRadius": "8px",
                        "border": "1px solid #e5e7eb",
                        "boxShadow": "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                    },
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    interval="preserveStartEnd",
                    tick={"fontSize": 12, "fill": "#6B7280"},
                    angle=-45,
                    text_anchor="end",
                    height=100,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    domain=rx.cond(StudentPerformanceState.is_high_school, [0, 20], [0, 6]),
                    tick_count=rx.cond(StudentPerformanceState.is_high_school, 5, 7),
                    tick_line=False,
                    axis_line=False,
                    tick={"fontSize": 12, "fill": "#9CA3AF"},
                ),
                rx.recharts.bar(
                    data_key="Estudiante",
                    fill=rx.color("blue", 9),
                    radius=[4, 4, 0, 0],
                    bar_size=40,
                ),
                rx.recharts.bar(
                    data_key="Sección",
                    fill=rx.color("gray", 3),
                    radius=[4, 4, 0, 0],
                    bar_size=40,
                ),
                data=StudentPerformanceState.bar_chart_data,
                width="100%",
                height=400,
                margin={"bottom": 20, "left": -20, "top": 20, "right": 20},
            ),
            rx.el.div(
                rx.el.p(
                    "No hay datos suficientes para mostrar la gráfica",
                    class_name="text-gray-400 text-sm text-center italic",
                ),
                class_name="h-[350px] flex items-center justify-center",
            ),
        ),
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    class_name="w-3 h-3 rounded-full",
                    style={"backgroundColor": rx.color("blue", 9)},
                ),
                rx.el.span("Estudiante", class_name="text-sm text-gray-600"),
                class_name="flex items-center gap-2",
            ),
            rx.el.div(
                rx.el.div(
                    class_name="w-3 h-3 rounded-full",
                    style={"backgroundColor": rx.color("gray", 3)},
                ),
                rx.el.span("Sección", class_name="text-sm text-gray-600"),
                class_name="flex items-center gap-2",
            ),
            class_name="flex gap-4 justify-center mt-4",
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
    )


def grades_area_chart() -> rx.Component:
    return rx.el.div(
        rx.el.h3("Perfil de Rendimiento", class_name="text-lg font-semibold mb-4"),
        rx.cond(
            StudentPerformanceState.area_chart_data.length() > 0,
            rx.recharts.area_chart(
                rx.recharts.cartesian_grid(
                    horizontal=True, vertical=False, class_name="opacity-25"
                ),
                rx.recharts.graphing_tooltip(
                    label_style={"color": "gray"},
                    content_style={
                        "backgroundColor": "white",
                        "borderRadius": "8px",
                        "border": "1px solid #e5e7eb",
                        "boxShadow": "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                    },
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    type_="category",
                    hide=True,
                    interval="preserveStartEnd",
                ),
                rx.recharts.y_axis(domain=rx.cond(StudentPerformanceState.is_high_school, [0, 20], [0, 6]), hide=True),
                rx.recharts.area(
                    data_key="Puntaje",
                    stroke=rx.color("purple", 9),
                    fill=rx.color("purple", 4),
                    type_="monotone",
                    stroke_width=3,
                    fill_opacity=0.3,
                ),
                data=StudentPerformanceState.area_chart_data,
                width="100%",
                height=350,
                margin={"left": 0, "right": 0},
            ),
            rx.el.div(
                rx.el.p(
                    "No hay datos de perfil disponibles",
                    class_name="text-gray-400 text-sm text-center italic",
                ),
                class_name="h-[350px] flex items-center justify-center",
            ),
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
    )


def grades_table_row(item: dict) -> rx.Component:
    return rx.el.tr(
        rx.el.td(
            rx.el.span(item["area"], class_name="font-medium"),
            class_name="px-4 py-3 text-sm text-gray-900",
        ),
        rx.el.td(item["activity"], class_name="px-4 py-3 text-sm text-gray-500"),
        rx.el.td(
            rx.cond(
                StudentPerformanceState.is_high_school,
                # --- CORRECCIÓN AQUI ---
                # Se usa item["score"] en lugar de item["grade"] para bachillerato
                rx.el.span(
                    item["score"],
                    class_name=rx.cond(
                        item["score"] >= 15, # Ejemplo: 15-20 es bueno
                        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800",
                        rx.cond(
                            item["score"] >= 10, # Ejemplo: 10-14 es aceptable
                            "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800",
                            "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800", # Ejemplo: <10 es reprobado
                        ),
                    ),
                ),
                # --- FIN CORRECCIÓN ---
                rx.el.span(
                    item["grade"],
                    class_name=rx.cond(
                        item["grade"] == "A", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800",
                        rx.cond(item["grade"] == "B", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800",
                        rx.cond(item["grade"] == "C", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800",
                        rx.cond(item["grade"] == "D", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-800",
                        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800", # Para E y '-'
                    ))))
                ),
            ),
            class_name="px-4 py-3", # type: ignore
        ),
        rx.el.td(item["score"], class_name="px-4 py-3 text-sm text-gray-500"),
        class_name="border-b border-gray-50 last:border-none hover:bg-gray-50 transition-colors",
    )


def detailed_grades_table() -> rx.Component:
    return rx.el.div(
        rx.el.h3(
            "Detalle de Calificaciones",
            class_name="text-lg font-semibold mb-4 px-6 pt-6",
        ),
        rx.el.div(
            rx.el.table(
                rx.el.thead(
                    rx.el.tr(
                        rx.el.th(
                            "Área de Formación",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Actividad",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Calificación",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Puntaje",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                    ),
                    class_name="bg-gray-50/50",
                ),
                rx.el.tbody(rx.foreach(StudentPerformanceState.detailed_grades, grades_table_row)),
                class_name="w-full table-auto",
            ),
            class_name="overflow-x-auto",
        ),
        class_name="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden",
    )


def navigation_controls() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.button(
                rx.icon("chevron-left", class_name="h-4 w-4"),
                on_click=StudentPerformanceState.prev_student,
                disabled=StudentPerformanceState.current_student_index <= 0,
                class_name="p-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 transition-colors",
            ),
            rx.el.select(
                rx.foreach(
                    StudentPerformanceState.student_select_options,
                    lambda x: rx.el.option(x, value=x),
                ),
                on_change=StudentPerformanceState.select_student_by_option,
                value=rx.cond(
                    StudentPerformanceState.student_select_options.length() > 0,
                    StudentPerformanceState.student_select_options[
                        StudentPerformanceState.current_student_index
                    ],
                    "",
                ),
                class_name="block w-full max-w-xs pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-lg bg-white",
            ),
            rx.el.button(
                rx.icon("chevron-right", class_name="h-4 w-4"),
                on_click=StudentPerformanceState.next_student,
                disabled=(
                    StudentPerformanceState.current_student_index
                    >= StudentPerformanceState.total_students - 1
                )
                | (StudentPerformanceState.total_students == 0),
                class_name="p-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 transition-colors",
            ), # type: ignore
            class_name="flex items-center gap-2",
        ),
        rx.el.div(
            rx.el.span(
                rx.el.span(
                    f"Estudiante {StudentPerformanceState.current_student_index + 1} / {StudentPerformanceState.total_students}",
                    class_name="font-semibold",
                ),
                rx.cond(
                    StudentPerformanceState.grade_level != "",
                    rx.el.span(f" • {StudentPerformanceState.grade_level}"),
                ),
                rx.cond(
                    StudentPerformanceState.section != "",
                    rx.el.span(f" • Sección {StudentPerformanceState.selected_section}"),
                ),
                class_name="text-sm font-medium text-gray-600 bg-white px-4 py-1.5 rounded-full border border-gray-200 shadow-sm",
            ),
            class_name="hidden md:block",
        ),
        class_name="flex flex-col sm:flex-row items-center justify-between w-full gap-4 bg-gray-50/50 p-4 rounded-xl border border-gray-100 mb-6",
    )


def student_profile() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.image(
                src=StudentPerformanceState.student_photo_url,
                class_name="h-28 w-28 rounded-full bg-gray-100 mb-4 mx-auto object-cover border-4 border-white shadow-md",
            ),
            rx.el.h2(
                StudentPerformanceState.student_name,
                class_name="text-xl font-bold text-gray-900 text-center leading-tight",
            ),
            rx.el.p(
                StudentPerformanceState.student_info_str,
                class_name="text-xs font-medium text-gray-500 text-center mt-2 uppercase tracking-wide",
            ),
            rx.el.div(
                rx.el.button(
                    rx.icon("mail", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                rx.el.button(
                    rx.icon("phone", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                rx.el.button(
                    rx.icon("download", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                class_name="flex gap-3 mt-6 justify-center",
            ),
            class_name="flex flex-col items-center p-8 bg-white rounded-xl border border-gray-100 shadow-sm h-full",
        ),
        class_name="h-full",
    )


def sidebar_item(label: str, icon_name: str, active: bool = False) -> rx.Component:
    return rx.el.div(
        rx.icon(
            icon_name,
            class_name=f"h-5 w-5 {rx.cond(active, 'text-blue-600', 'text-gray-400')}",
        ),
        rx.el.span(
            label,
            class_name=f"font-medium {rx.cond(active, 'text-blue-700', 'text-gray-600')}",
        ),
        class_name=f"flex items-center gap-3 px-3 py-2 rounded-lg cursor-pointer transition-colors {rx.cond(active, 'bg-blue-50', 'hover:bg-gray-50')}",
    )


def sidebar() -> rx.Component:
    return rx.el.aside(
        rx.el.div(
            rx.el.div(
                rx.icon("graduation-cap", class_name="h-8 w-8 text-blue-600"),
                rx.el.h1("EduVision", class_name="text-xl font-bold text-gray-900"),
                class_name="flex items-center gap-3 px-2 mb-8",
            ),
            rx.el.div(
                rx.el.p(
                    "MENU PRINCIPAL",
                    class_name="text-xs font-bold text-gray-400 mb-4 px-2 tracking-wider",
                ),
                rx.el.nav(
                    sidebar_item("Dashboard", "layout-dashboard", True),
                    sidebar_item("Estudiantes", "users"),
                    sidebar_item("Calificaciones", "clipboard-list"),
                    sidebar_item("Reportes", "file-text"),
                    class_name="flex flex-col gap-1",
                ),
                class_name="mb-8",
            ),
            rx.el.div(
                rx.el.p(
                    "ESTADO ACTUAL",
                    class_name="text-xs font-bold text-gray-400 mb-4 px-2 tracking-wider",
                ),
                rx.el.div(
                    rx.el.div(
                        rx.el.p(
                            "Total Estudiantes", class_name="text-xs text-gray-500"
                        ),
                        rx.el.p(
                            StudentPerformanceState.total_students.to_string(),
                            class_name="text-lg font-bold text-gray-900",
                        ),
                    ),
                    class_name="bg-gray-50 p-4 rounded-lg border border-gray-100",
                ),
            ),
            class_name="p-6 h-full overflow-y-auto",
        ),
        class_name="hidden lg:block w-64 h-screen border-r border-gray-200 bg-white sticky top-0 left-0 shrink-0",
    )


def literal_card(item: dict) -> rx.Component:
    return rx.el.div(
        rx.el.h4(
            item["name"],
            class_name="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 h-8 overflow-hidden",
        ),
        rx.el.div(
            rx.el.span(
                item["literal"],
                class_name=rx.cond(
                    item["literal"] == "A",
                    "text-4xl font-bold text-green-600",
                    rx.cond(
                        item["literal"] == "B",
                        "text-4xl font-bold text-blue-600",
                        rx.cond(
                            item["literal"] == "-",
                            "text-4xl font-bold text-gray-300",
                            "text-4xl font-bold text-yellow-600",
                        ),
                    ),
                ),
            ),
            class_name="flex items-center justify-center h-16 bg-gray-50 rounded-lg border border-gray-100",
        ),
        class_name="bg-white p-4 rounded-xl border border-gray-100 shadow-sm hover:shadow-md transition-all",
    )


def dashboard_primary_view() -> rx.Component:
    return rx.el.div(
        rx.el.div(student_profile(), class_name="col-span-12 lg:col-span-3"),
        rx.el.div(
            rx.el.div(
                stat_card(
                    "Promedio General",
                    StudentPerformanceState.average_literal,
                    "award",
                    "Calificación Global",
                    "text-blue-600",
                ),
                stat_card(
                    "Asistencia",
                    "100%",
                    "calendar-check",
                    "Asistencia Perfecta",
                    "text-green-600",
                ),
                stat_card(
                    "Nivel", StudentPerformanceState.student_level, "book", "Etapa Escolar", "text-purple-600"
                ),
                class_name="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6",
            ),
            rx.el.div(
                rx.foreach(StudentPerformanceState.primary_literals_data, literal_card),
                class_name="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-4 mb-6",
            ),
            rx.el.div(
                rx.el.h3(
                    "Resumen de Actuación (IA)", class_name="text-lg font-semibold mb-3"
                ),
                rx.el.div(
                    rx.el.p(
                        "El resumen de actuación generado por IA aparecerá aquí en la próxima actualización.",
                        class_name="text-gray-600 italic",
                    ),
                    class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
                ),
            ),
            class_name="col-span-12 lg:col-span-9",
        ),
        class_name="grid grid-cols-12 gap-6",
    )


def subject_averages_list() -> rx.Component:
    """A component to display a list of subject averages."""
    return rx.el.div(
        rx.el.h3("Promedio por Área", class_name="text-lg font-semibold mb-4"),
        rx.el.div(
            rx.foreach(
                StudentPerformanceState.subject_averages.items(),
                lambda item: rx.el.div(
                    rx.el.span(item[0], class_name="font-medium text-gray-700"),
                    rx.el.span(
                        item[1].to_string(),
                        class_name="font-bold text-lg text-blue-600",
                    ),
                    class_name="flex justify-between items-center p-3 bg-gray-50 rounded-lg",
                ),
            ),
            class_name="space-y-2",
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm h-full",
    )


def dashboard_compact_high_school() -> rx.Component:
    """A compact, single-screen view for High School students."""
    return rx.el.div(
        rx.el.div(student_profile(), class_name="col-span-12 xl:col-span-3 h-full"),
        rx.el.div(
            rx.el.div(
                stat_card(
                    "Promedio",
                    StudentPerformanceState.current_average.to_string(),
                    "graduation-cap",
                    "",
                    "text-blue-600",
                ),
                stat_card(
                    "Promedio Sección",
                    StudentPerformanceState.bar_chart_data.length().to_string(), # Placeholder, needs better calculation
                    "users",
                    "",
                    "text-purple-600",
                ),
                stat_card("Ranking", "Top 10", "trending-up", "", "text-green-600"),
                stat_card("Materias", "12", "book-open", "", "text-gray-500"),
                class_name="grid grid-cols-2 lg:grid-cols-4 gap-4",
            ),
            rx.el.div(
                rx.el.div(grades_bar_chart(), class_name="h-full"),
                rx.el.div(subject_averages_list(), class_name="h-full"),
                class_name="grid grid-cols-1 lg:grid-cols-2 gap-4 h-[400px]",
            ),
            detailed_grades_table(),
            class_name="col-span-12 xl:col-span-9 flex flex-col gap-4 h-full",
        ),
        class_name="grid grid-cols-12 gap-4 h-full overflow-hidden",
    )


@rx.page(route="/student-performance", on_load=StudentPerformanceState.initialize_view)
def student_performance_page() -> rx.Component:
    return rx.el.div(
        rx.cond(
            StudentPerformanceState.is_loading,
            rx.el.div(
                rx.spinner(size="3"),
                class_name="fixed inset-0 bg-white/80 z-50 flex items-center justify-center",
            ),
        ),
        sidebar(),
        rx.el.main(
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.h1(
                            "Panel de Rendimiento",
                            class_name="text-2xl font-bold text-gray-900",
                        ),
                        rx.el.p(
                            "Visualización detallada del progreso académico",
                            class_name="text-sm text-gray-500 mt-1",
                        ),
                    ),
                    rx.el.a(
                        rx.el.button(
                            rx.icon("arrow-left", class_name="mr-2"),
                            "Volver al Panel",
                            class_name="flex items-center px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors text-sm font-medium shadow-sm",
                        ),
                        href="/dashboard/coordinator",
                    ),
                    class_name="flex justify-between items-start mb-6",
                ),
                rx.cond(
                    StudentPerformanceState.has_students,
                    rx.el.div(
                        navigation_controls(),
                        rx.cond(
                            StudentPerformanceState.is_high_school,
                            dashboard_compact_high_school(),
                            dashboard_primary_view(),
                        ),
                        class_name="flex flex-col gap-4 h-full",
                    ),
                    rx.cond(
                        StudentPerformanceState.is_initialized,
                        rx.el.div(
                            rx.icon(
                                "user-x", class_name="h-16 w-16 text-gray-300 mb-4"
                            ),
                            rx.el.h3(
                                "No se encontraron estudiantes",
                                class_name="text-xl font-semibold text-gray-900",
                            ),
                            rx.el.p(
                                "Intenta ajustar los filtros de grado y sección para ver resultados.",
                                class_name="text-gray-500 mt-2",
                            ),
                            class_name="flex flex-col items-center justify-center h-[50vh] bg-white rounded-xl border border-gray-100 shadow-sm",
                        ),
                    ),
                ),
                class_name="max-w-[1800px] mx-auto px-4 sm:px-6 lg:px-8 py-6 h-[calc(100vh-2rem)] flex flex-col",
            ),
            class_name="flex-1 min-h-screen bg-gray-50 overflow-hidden",
        ),
        class_name="flex min-h-screen bg-gray-50 font-['Inter'] overflow-hidden",
    )