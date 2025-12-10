import reflex as rx
from app.states.coordinator_state import CoordinatorState, BoletinData, SubjectReportData, FormationAreaReport

# =============================================================================
# 1. ESTILOS CSS
# =============================================================================

def print_style() -> rx.Component:
    return rx.el.style(
        """
        .boletin-font { font-family: 'Segoe UI', Roboto, sans-serif; color: #1a202c; line-height: 1.1; }
        .font-serif-header { font-family: 'Times New Roman', Times, serif; }
        .bg-striped-diagonal {
            background-color: #f3f4f6;
            background-image: repeating-linear-gradient(45deg, #9ca3af, #9ca3af 2px, transparent 2px, transparent 6px);
            background-size: 10px 10px;
        }
        @media print {
            @page { size: 279mm 216mm; margin: 0mm; }
            body { margin: 0 !important; padding: 0 !important; }
            .no-print { display: none !important; }
            .page-break { page-break-after: always; display: block; height: 0; }
            .print-container { width: 279mm !important; height: 216mm !important; margin: 0 !important; }
        }
        """
    )

ROW_HEIGHT_CLASS = "h-[25px]" 
PADDING_Y_CLASS = "py-[2px]" 

# =============================================================================
# LOGICA VISUAL
# =============================================================================

def get_area_style(area_name: rx.Var[str], property_type: str) -> rx.Var[str]:
    """Define colores e iconos según el nombre de la materia."""
    n = area_name.lower()
    
    return rx.cond(
        n.contains("matem"),
        {"bg": "bg-blue-50", "border": "border-blue-200", "text": "text-blue-800", "icon": "calculator"}[property_type],
        rx.cond(
            n.contains("lengua") | n.contains("comunic") | n.contains("castellano"),
            {"bg": "bg-emerald-50", "border": "border-emerald-200", "text": "text-emerald-800", "icon": "book-open-text"}[property_type],
            rx.cond(
                n.contains("natural") | n.contains("ambiente") | n.contains("biolog"),
                {"bg": "bg-green-50", "border": "border-green-200", "text": "text-green-800", "icon": "flask-conical"}[property_type],
                rx.cond(
                    n.contains("social") | n.contains("historia") | n.contains("patria") | n.contains("geograf"),
                    {"bg": "bg-amber-50", "border": "border-amber-200", "text": "text-amber-800", "icon": "globe"}[property_type],
                    rx.cond(
                        n.contains("ingl") | n.contains("idioma"),
                        {"bg": "bg-violet-50", "border": "border-violet-200", "text": "text-violet-800", "icon": "languages"}[property_type],
                        rx.cond(
                            n.contains("física") | n.contains("deporte"),
                            {"bg": "bg-rose-50", "border": "border-rose-200", "text": "text-rose-800", "icon": "trophy"}[property_type],
                            rx.cond(
                                n.contains("arte") | n.contains("cultura") | n.contains("creat"),
                                {"bg": "bg-fuchsia-50", "border": "border-fuchsia-200", "text": "text-fuchsia-800", "icon": "palette"}[property_type],
                                rx.cond(
                                    n.contains("valores") | n.contains("fe") | n.contains("dios") | n.contains("orientac") | n.contains("conviv"),
                                    {"bg": "bg-cyan-50", "border": "border-cyan-200", "text": "text-cyan-800", "icon": "users"}[property_type],
                                    # Default
                                    {"bg": "bg-slate-50", "border": "border-slate-200", "text": "text-slate-700", "icon": "book"}[property_type]
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    
def format_subject_name(name: rx.Var[str]) -> rx.Var[str]:
    n = name.lower()
    return rx.cond(
        n.contains("geograf"), "GEOG., HIST. Y CIUDADANÍA",
        rx.cond(n.contains("soberan"), "F. SOBERANÍA NAC.",
        rx.cond(n.contains("orientac"), "ORIENTACIÓN Y CONV.",
        rx.cond(n.contains("creación"), "GRUPOS DE CRP",
        rx.cond(n.contains("natural"), "CS. NATURALES",
        rx.cond(n.contains("educ") & n.contains("física"), "EDUC. FÍSICA",
        name.upper())))))
    )

def get_qualitative_grade(score: rx.Var[str] | str) -> rx.Var[str]:
    score_int = rx.Var.create(score).to(int)
    return rx.cond(
        (rx.Var.create(score).to_string() == "") | (rx.Var.create(score).to_string() == "N/A"), "-",
        rx.cond(score_int <= 9, "INSUFICIENTE",
        rx.cond(score_int <= 12, "ACEPTABLE",
        rx.cond(score_int <= 14, "SUFICIENTE",
        rx.cond(score_int <= 17, "DISTINGUIDO", "SOBRESALIENTE"))))
    )

# --- FUNCIÓN BLINDADA PARA TEXTO DINÁMICO ---
def get_automated_feedback_text(avg: rx.Var, mom: rx.Var) -> rx.Component:
    """
    Genera el mensaje de retroalimentación asegurando que la nota sea un número válido.
    Maneja comas decimales (15,5) y valores nulos para evitar errores JS.
    """
    # 1. LIMPIEZA DE DATOS
    avg_str = avg.to_string()
    
    # Si es "N/A" o vacio, usamos "-1" para que caiga en la ultima condicional (seguro)
    # Si no, reemplazamos comas por puntos (ej: "15,5" -> "15.5") y convertimos a float
    avg_clean = rx.cond(
        (avg_str == "N/A") | (avg_str == ""),
        -1.0,
        avg_str.replace(",", ".").to(float)
    )

    # 2. PREPARACIÓN DE TEXTOS (Concatenación para reactividad)
    mom_str = mom.to_string()
    
    txt_inicio = "Se observó un desempeño "
    txt_momento = " durante el " + mom_str + "° momento pedagógico. "
    
    msg_sobresaliente = txt_inicio + "SOBRESALIENTE" + txt_momento + "¡Tu dedicación y esfuerzo son admirables! "
    msg_distinguido   = txt_inicio + "DISTINGUIDO" + txt_momento + "¡Estás haciendo un gran trabajo, sigue así! "
    msg_suficiente    = txt_inicio + "SUFICIENTE" + txt_momento + "Te animamos a reforzar tus hábitos de estudio para alcanzar nuevas metas. "
    msg_deficiente    = "Se observó un rendimiento que requiere atención en el " + mom_str + "° momento pedagógico. Es importante comprometerse más con las actividades escolares. "
    
    navidad = "Reciba nuestros mejores deseos de paz y alegría. ¡Feliz Navidad y un próspero Año Nuevo 2026!"

    # 3. RETORNO DEL COMPONENTE TEXTO
    return rx.text(
        rx.cond(
            avg_clean >= 19,
            msg_sobresaliente + navidad,
            rx.cond(
                avg_clean >= 16,
                msg_distinguido + navidad,
                rx.cond(
                    avg_clean >= 14,
                    msg_suficiente + navidad,
                    msg_deficiente + navidad
                )
            )
        ),
        class_name="text-[11px] text-gray-800 leading-snug p-2 font-medium text-justify"
    )

# =============================================================================
# COMPONENTES COMUNES
# =============================================================================

def custom_header_dynamic(moment: rx.Var[str]) -> rx.Component:
    return rx.el.div(
        rx.el.div(rx.image(src="/logo-simple.png", class_name="h-16 w-auto object-contain mix-blend-multiply"), class_name="flex-shrink-0 w-[15%] flex justify-center"),
        rx.el.div(
            rx.el.h3("U.E.P. ARQUIDIOCESANA BILINGÜE", class_name="text-[10px] tracking-widest text-gray-600 font-medium mb-0.5"),
            rx.el.h1("PBRO. ENDER ENRIQUE ÁVILA", class_name="text-[18px] font-bold text-gray-800 leading-none font-serif-header whitespace-nowrap"),
            rx.el.div(rx.el.span("Inscrito en el M.P.P.E | Código: PD01362312 | RIF: J-306523200"), class_name="text-[10px] text-gray-500 mt-1 font-light"),
            class_name="flex flex-col items-center justify-center text-center w-[60%]"
        ),
        rx.el.div(
            rx.el.div("INFORME", class_name="text-[17px] font-black text-gray-900 leading-none tracking-tight"),
            rx.el.div("PEDAGÓGICO", class_name="text-[17px] font-black text-blue-900 leading-none tracking-tight"),
            rx.el.div(f"{moment}° MOMENTO", class_name="mt-1 text-[10px] font-bold text-white bg-gray-800 px-2 py-0.5 rounded-full uppercase"),
            class_name="flex flex-col items-end justify-center w-[25%]"
        ),
        class_name="flex flex-row justify-between items-center w-full px-0 py-2 mb-2 border-b border-dashed border-gray-300 flex-shrink-0 h-[80px]"
    )

def student_info_dynamic(student: BoletinData) -> rx.Component:
    label_style = "text-[8px] font-bold text-gray-500 uppercase block mb-0.5"
    value_style = "text-[11px] font-bold text-gray-900 uppercase block leading-none truncate"
    cell_style = "border-r border-gray-200 last:border-0 px-2 py-1.5 flex flex-col justify-center"
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.span("Estudiante:", class_name=label_style),
                rx.el.div(rx.el.span(student.full_name, class_name="text-[13px] font-black text-gray-900 uppercase tracking-wide leading-none"), class_name="flex items-baseline"),
                class_name="w-full px-2 py-1.5 border-b border-gray-200"
            ),
            class_name="flex w-full"
        ),
        rx.el.div(
            rx.el.div(rx.el.span("Cédula", class_name=label_style), rx.el.span(student.cedula, class_name=value_style), class_name=f"{cell_style} w-[25%]"),
            rx.el.div(rx.el.span("Grado / Secc.", class_name=label_style), rx.el.span(f"{student.grade} '{student.section}'", class_name=value_style), class_name=f"{cell_style} w-[25%]"),
            rx.el.div(rx.el.span("Año Escolar", class_name=label_style), rx.el.span(student.school_year, class_name=value_style), class_name=f"{cell_style} w-[25%]"),
            rx.el.div(rx.el.span("Fecha", class_name=label_style), rx.el.span("16/12/2025", class_name=value_style), class_name=f"{cell_style} w-[25%]"),
            class_name="flex w-full"
        ),
        class_name="mb-3 flex-shrink-0 border border-gray-300 rounded bg-white shadow-sm"
    )

# =============================================================================
# DISEÑO 1: MEDIA GENERAL (Tabla de Notas)
# =============================================================================

def academic_summary_row(subject: SubjectReportData) -> rx.Component:
    return rx.fragment(
        rx.el.td(rx.text(rx.cond(subject.m1 == "N/A", "-", subject.m1)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] border-l border-gray-200"),
        rx.el.td(rx.text(rx.cond(subject.m2 == "N/A", "-", subject.m2)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] border-l border-gray-200"),
        rx.el.td(rx.text(rx.cond(subject.m3 == "N/A", "-", subject.m3)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] border-l border-gray-200"),
    )

def subject_report_row(subject: SubjectReportData, index: int) -> rx.Component:
    # Solución valores "irreales": .to(float).to(int) evita concatenación de texto
    safe_section_avg = rx.Var.create(subject.section_average).to(float).to(int)
    
    return rx.el.tr(
        rx.el.td(rx.text(f"{index + 1}"), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-medium text-gray-600 border-r border-gray-200"),
        rx.el.td(rx.text(format_subject_name(subject.name)), class_name=f"{PADDING_Y_CLASS} px-2 text-left text-[9px] font-semibold text-gray-800 border-r border-gray-200 truncate whitespace-nowrap max-w-[120px]"),
        rx.el.td(rx.text(get_qualitative_grade(subject.m1)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[8px] font-bold text-gray-700 border-r border-gray-200 truncate"),
        rx.el.td(rx.text(rx.cond(subject.m1 == "N/A", "-", subject.m1)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[10px] font-bold text-black border-r border-gray-200"),
        
        # PROMEDIO DE SECCION REDONDEADO SEGURO
        rx.el.td(rx.text(safe_section_avg), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[10px] text-gray-500 border-r border-gray-200 bg-gray-50/50"),
        
        # COLUMNA INASISTENCIAS (0 fijo para evitar crash)
        rx.el.td(rx.text("0"), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] text-red-600 font-semibold border-r border-gray-200"),
        
        academic_summary_row(subject),
        class_name=f"border-b border-gray-100 {ROW_HEIGHT_CLASS}",
    )

def empty_report_row(index: int) -> rx.Component:
    return rx.el.tr(
        rx.el.td(f"{index + 1}"), rx.el.td("-"), rx.el.td("-"), rx.el.td("-"), rx.el.td("-"),
        rx.el.td("-"), # Celda extra para INA
        rx.el.td("-"), rx.el.td("-"), rx.el.td("-"),
        class_name=f"border-b border-gray-100 {ROW_HEIGHT_CLASS} text-gray-300 text-[9px] text-center",
    )

def general_average_row_fixed(student: BoletinData) -> rx.Component:
    m1_val = rx.cond(student.moment == "1", student.general_average, "-")
    m2_val = rx.cond(student.moment == "2", student.general_average, "-")
    m3_val = rx.cond(student.moment == "3", student.general_average, "-")
    
    # PROMEDIO GENERAL SECCION SEGURO
    safe_gen_section_avg = rx.Var.create(student.section_general_average).to(float).to(int)

    return rx.el.tr(
        rx.el.td("15", class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-bold text-gray-900 border-r border-gray-200 bg-gray-100"),
        rx.el.td("PROMEDIO GENERAL", class_name=f"{PADDING_Y_CLASS} px-2 text-right text-[9px] font-black uppercase text-gray-900 border-r border-gray-200 bg-gray-50"),
        rx.el.td(rx.text(get_qualitative_grade(student.general_average)), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[8px] font-bold text-gray-900 border-r border-gray-200 bg-gray-50"),
        rx.el.td(rx.text(student.general_average), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[11px] font-black text-black border-r border-gray-200 bg-blue-50"),
        
        # Valor corregido
        rx.el.td(rx.text(safe_gen_section_avg), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[11px] font-bold text-gray-600 border-r border-gray-200 bg-gray-100"),
        
        # Celda para INA
        rx.el.td("-", class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] text-gray-300 border-r border-gray-200 bg-gray-50"),

        rx.el.td(rx.text(m1_val), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-bold text-gray-700 border-l border-gray-200 bg-gray-50"),
        rx.el.td(rx.text(m2_val), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-bold text-gray-700 border-l border-gray-200 bg-gray-50"),
        rx.el.td(rx.text(m3_val), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-bold text-gray-700 border-l border-gray-200 bg-gray-50"),

        # Borde gris aplicado
        class_name=f"border-t-2 border-gray-400 {ROW_HEIGHT_CLASS}",
    )

def render_table_row_by_index(student: BoletinData, i: int) -> rx.Component:
    subjects = student.subjects
    return rx.cond(
        i < subjects.length(), 
        subject_report_row(subjects[i], i), 
        rx.cond(
            i == 14, 
            general_average_row_fixed(student), 
            empty_report_row(i)
        )
    )

def score_bar(score: rx.Var[str], color_class: str, is_striped: bool = False, is_average: bool = False) -> rx.Component:
    percent = (rx.Var.create(score).to(float) / 20.0) * 100
    h_bar = "h-[10px]" if is_average else "h-[9px]"
    h_track = "h-[10px]" if is_average else "h-[9px]"
    final_bar_class = "bg-striped-diagonal border-r border-gray-400" if is_striped else color_class
    return rx.cond(
        (score == "N/A") | (score == "-"),
        rx.fragment(),
        rx.el.div(
            rx.el.div(style={"width": f"{percent}%"}, class_name=f"{h_bar} {final_bar_class} rounded-r-sm transition-all duration-500 relative"),
            class_name=f"w-full bg-gray-100 rounded-sm {h_track} mb-[3px] overflow-hidden border border-gray-200"
        )
    )

def visual_performance_row(subject: SubjectReportData, index: int) -> rx.Component:
    return rx.el.tr(
        rx.el.td(rx.text(f"{index + 1}"), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-medium text-gray-600 border-r border-gray-200"),
        rx.el.td(rx.text(format_subject_name(subject.name)), class_name=f"{PADDING_Y_CLASS} px-2 text-left text-[9px] font-semibold text-gray-800 border-r border-gray-200 truncate whitespace-nowrap"),
        rx.el.td(
            rx.el.div(
                score_bar(subject.m1, "bg-blue-600"),
                score_bar(subject.section_average, "", is_striped=True),
                class_name="flex flex-col justify-center px-2 py-1 w-full"
            ),
            class_name="border-r border-gray-200 w-full align-middle"
        ),
        class_name=f"border-b border-gray-100 {ROW_HEIGHT_CLASS}",
    )

def empty_visual_row(index: int) -> rx.Component:
    return rx.el.tr(
        rx.el.td(rx.text(f"{index + 1}"), class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-medium text-gray-300 border-r border-gray-200"),
        rx.el.td(rx.text("-"), class_name=f"{PADDING_Y_CLASS} px-2 text-left text-[9px] font-semibold text-gray-300 border-r border-gray-200 truncate whitespace-nowrap"),
        rx.el.td(
            rx.el.div(class_name="flex flex-col justify-center px-2 py-1 w-full h-full"),
            class_name="border-r border-gray-200 w-full align-middle"
        ),
        class_name=f"border-b border-gray-100 {ROW_HEIGHT_CLASS}",
    )

def general_average_visual_row(g_avg: rx.Var[str], s_avg: rx.Var[str]) -> rx.Component:
    return rx.el.tr(
        rx.el.td("15", class_name=f"{PADDING_Y_CLASS} px-1 text-center text-[9px] font-bold text-gray-900 border-r border-gray-200 bg-gray-100"),
        rx.el.td("PROMEDIO GENERAL", class_name=f"{PADDING_Y_CLASS} px-2 text-left text-[9px] font-black text-gray-900 border-r border-gray-200 bg-gray-50 truncate"),
        rx.el.td(
            rx.el.div(
                score_bar(g_avg, "bg-blue-800", is_average=True),
                score_bar(s_avg, "", is_striped=True, is_average=True),
                class_name="flex flex-col justify-center px-2 py-1 w-full"
            ),
            class_name="border-t-2 border-gray-400 bg-gray-50 w-full align-middle" # Borde gris aplicado
        ),
        class_name=f"{ROW_HEIGHT_CLASS}",
    )

def render_visual_row_by_index(student: BoletinData, i: int) -> rx.Component:
    subjects = student.subjects
    return rx.cond(
        i < subjects.length(), 
        visual_performance_row(subjects[i], i), 
        rx.cond(
            i == 14, 
            general_average_visual_row(student.general_average, student.section_general_average), 
            empty_visual_row(i)
        )
    )

def chart_scale_footer() -> rx.Component:
    return rx.el.div(
        rx.el.div("", class_name="w-[40%] border-r border-gray-200"), 
        rx.el.div(
            rx.el.div(
                rx.el.span("0", class_name="absolute left-0 text-[8px] text-gray-600"),
                rx.el.span("5", class_name="absolute left-[25%] text-[8px] text-gray-600"),
                rx.el.span("10", class_name="absolute left-[50%] text-[8px] text-gray-600 font-bold"),
                rx.el.span("15", class_name="absolute left-[75%] text-[8px] text-gray-600"),
                rx.el.span("20", class_name="absolute right-0 text-[8px] text-gray-600 font-bold"),
                class_name="relative w-full h-[15px] border-t border-gray-400 mt-[1px]"
            ),
            class_name="w-[60%] px-2"
        ),
        class_name="flex w-full bg-gray-50 border-t border-gray-300"
    )

def new_legend_component() -> rx.Component:
    return rx.el.div(
        rx.image(src="/leyenda.jpg", alt="Leyenda del Boletín", class_name="w-full h-full object-contain mix-blend-multiply"),
        class_name="relative border-2 border-gray-600 rounded-xl p-1 mt-auto w-full bg-white shadow-sm h-[95px] overflow-hidden"
    )

# =============================================================================
# DISEÑO 1: RENDERIZADO DE MEDIA
# =============================================================================
def render_highschool_design(student: BoletinData) -> rx.Component:
    # PIE DE TABLA (LEYENDA)
    table_legend_footer = rx.el.div(
        rx.text("DEF: Definitiva | PS: Promedio de Sección | INA: Inasistencias | M1: 1er Momento | M2: 2do Momento | M3: 3er Momento", class_name="font-bold text-gray-600 text-center"),
        class_name="w-full bg-gray-100 border-t border-gray-300 py-1 text-[7px] uppercase tracking-wider"
    )

    return rx.el.div(
        rx.el.div(
            custom_header_dynamic(student.moment),
            rx.el.div(rx.text("BOLETÍN INFORMATIVO", class_name="text-[14px] font-black text-blue-900 text-center uppercase tracking-widest"), class_name="w-full bg-white py-1 mb-1 border-b-2 border-blue-900"),
            rx.el.div(
                rx.el.div(rx.icon("clipboard-list", class_name="w-3 h-3 mr-2 text-gray-700"), rx.text("RESUMEN DE ACTUACIÓN", class_name="text-[10px] font-bold text-gray-800 uppercase tracking-wide"), class_name="bg-gray-100 px-2 py-1 border-b border-gray-200 flex items-center w-full"),
                rx.el.div(
                    rx.el.table(
                        rx.el.thead(rx.el.tr(
                            # ANCHOS AJUSTADOS PARA NUEVA COLUMNA INA
                            rx.el.th("N°", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-700 border-b border-r border-gray-300 w-[5%]"),
                            rx.el.th("ÁREA DE FORMACIÓN", class_name="py-1 px-2 text-left text-[9px] font-bold bg-gray-50 text-gray-700 w-[27%] border-b border-r border-gray-300"),
                            rx.el.th("CUALITATIVA", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-700 border-b border-r border-gray-300 w-[18%]"),
                            rx.el.th("DEF", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-200 text-black border-b border-r border-gray-300 w-[7%]"),
                            rx.el.th("PS", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-100 text-gray-600 border-b border-r border-gray-300 w-[7%]"),
                            # COLUMNA INA
                            rx.el.th("INA", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-red-700 border-b border-r border-gray-300 w-[6%]"),
                            rx.el.th("M1", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-500 border-b border-l border-gray-300 w-[10%]"),
                            rx.el.th("M2", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-500 border-b border-l border-gray-300 w-[10%]"),
                            rx.el.th("M3", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-500 border-b border-l border-gray-300 w-[10%]"),
                        )),
                        rx.el.tbody(rx.foreach(list(range(15)), lambda i: render_table_row_by_index(student, i))),
                        class_name="w-full table-fixed border-collapse",
                    ),
                    table_legend_footer,
                    class_name="flex flex-col justify-start h-fit overflow-hidden bg-white"
                ),
                class_name="w-full border border-gray-200 rounded-lg overflow-hidden mt-1 bg-white flex flex-col shadow-sm mb-2 h-fit",
            ),
            rx.el.div(
                rx.el.div(rx.icon("file-text", class_name="w-3 h-3 mr-2 text-gray-700"), rx.text("OBSERVACIÓN GENERAL", class_name="text-[10px] font-bold text-gray-800 uppercase tracking-wide"), class_name="bg-gray-100 px-2 py-1 border-b border-gray-200 flex items-center w-full flex-shrink-0"),
                # ============================================================
                # AJUSTE AQUI: Usamos general_average (Nota) en vez de numeric_grade
                # ============================================================
                rx.el.div(
                    get_automated_feedback_text(student.general_average, student.moment),
                    class_name="bg-white flex-grow w-full h-full"
                ),
                class_name="flex flex-col flex-grow border border-gray-200 rounded-lg overflow-hidden bg-white shadow-sm mt-auto",
            ),
            class_name="flex flex-col h-full pr-5 border-r border-dashed border-gray-300 boletin-font pb-4 w-1/2 box-border"
        ),
        rx.el.div(
            student_info_dynamic(student),
            rx.el.div(
                rx.el.div(rx.icon("bar-chart-3", class_name="w-3 h-3 mr-2 text-gray-700"), rx.text(f"COMPARATIVA VISUAL", class_name="text-[10px] font-bold text-gray-800 uppercase tracking-wide"), class_name="bg-gray-100 px-2 py-1 border-b border-gray-200 flex items-center w-full"),
                rx.el.div(
                    rx.el.table(
                        rx.el.thead(rx.el.tr(rx.el.th("N°", class_name="py-1 px-1 text-center text-[9px] font-bold bg-gray-50 text-gray-700 border-b border-r border-gray-300 w-[6%]"), rx.el.th("ÁREA DE FORMACIÓN", class_name="py-1 px-2 text-left text-[9px] font-bold bg-gray-50 text-gray-700 w-[34%] border-b border-r border-gray-300"), rx.el.th("BARRAS COMPARATIVAS (0-20)", class_name="py-1 px-2 text-center text-[9px] font-bold bg-gray-50 text-gray-700 w-[60%] border-b border-gray-300"))),
                        rx.el.tbody(rx.foreach(list(range(15)), lambda i: render_visual_row_by_index(student, i))),
                        class_name="w-full table-fixed border-collapse",
                    ),
                    chart_scale_footer(),
                    class_name="w-full bg-white h-fit overflow-hidden"
                ),
                class_name="w-full border border-gray-200 rounded-lg overflow-hidden mt-1 bg-white flex flex-col shadow-sm mb-3 h-fit",
            ),
            new_legend_component(),
            class_name="flex flex-col h-full pl-5 boletin-font pt-4 pb-4 w-1/2 box-border"
        ),
        class_name="flex flex-row w-full h-full p-5 box-border"
    )

# =============================================================================
# DISEÑO 2: INICIAL / PRIMARIA (Descriptivo)
# =============================================================================

def section_header_dynamic(area_name: rx.Var[str]) -> rx.Component:
    bg_color = get_area_style(area_name, "bg")
    text_color = get_area_style(area_name, "text")
    border_color = get_area_style(area_name, "border")
    icon_name = get_area_style(area_name, "icon")
    return rx.el.div(
        rx.icon(icon_name, class_name=f"w-3.5 h-3.5 mr-1.5 {text_color}"),
        rx.text(area_name, class_name=f"text-[10px] font-bold {text_color} uppercase tracking-tight"),
        class_name=f"{bg_color} px-2 py-1 border-b {border_color} flex items-center w-full flex-shrink-0 leading-none",
    )

def formation_area_box(area: FormationAreaReport) -> rx.Component:
    border_color = get_area_style(area.name, "border")
    return rx.el.div(
        section_header_dynamic(area.name),
        rx.el.div(
            rx.text(area.description, class_name="text-[10px] text-gray-900 leading-snug text-justify whitespace-pre-wrap font-normal"),
            class_name="px-2 py-1.5 bg-white w-full h-full",
        ),
        class_name=f"w-full border {border_color} rounded overflow-hidden mb-2 flex flex-col flex-grow min-h-[40px] bg-white shadow-sm break-inside-avoid",
    )

def performance_summary_box_obj(student: BoletinData) -> rx.Component:
    full_text = student.resumen_fortalezas + " " + student.resumen_reforzar + " " + student.resumen_recomendaciones
    header = rx.el.div(
        rx.icon("star", class_name="w-3.5 h-3.5 mr-1.5 text-amber-900"),
        rx.text("Resumen de Actuación General", class_name="text-[10px] font-bold text-amber-900 uppercase tracking-tight"),
        class_name="bg-amber-50 px-2 py-1 border-b border-amber-200 flex items-center w-full flex-shrink-0 leading-none",
    )
    return rx.el.div(
        header,
        rx.el.div(
            rx.cond(
                student.is_resumen_empty, 
                rx.text("Sin observaciones.", class_name="text-[10px] text-gray-400 italic text-center py-2"),
                rx.text(full_text, class_name="text-[10px] text-gray-900 leading-snug text-justify font-normal")
            ),
            class_name="p-2 bg-white flex-grow min-h-[60px]",
        ),
        class_name="w-full border border-amber-200 rounded mb-2 flex-shrink-0 bg-white shadow-sm",
    )

def attendance_table_compact() -> rx.Component:
    header = rx.el.div(
        rx.icon("calendar", class_name="w-3.5 h-3.5 mr-1.5 text-gray-700"),
        rx.text("Control de Asistencia", class_name="text-[10px] font-bold text-gray-700 uppercase tracking-tight"),
        class_name="bg-gray-100 px-2 py-1 border-b border-gray-200 flex items-center w-full flex-shrink-0 leading-none",
    )
    return rx.el.div(
        header,
        rx.el.table(
            rx.el.thead(rx.el.tr(
                rx.el.th("Días Hábiles", class_name="px-1 py-1 text-[9px] font-bold text-gray-700 uppercase bg-gray-50 border border-gray-200"),
                rx.el.th("Asistencias", class_name="px-1 py-1 text-[9px] font-bold text-gray-700 uppercase bg-gray-50 border border-gray-200"),
                rx.el.th("Justif.", class_name="px-1 py-1 text-[9px] font-bold text-gray-700 uppercase bg-gray-50 border border-gray-200"),
                rx.el.th("Injust.", class_name="px-1 py-1 text-[9px] font-bold text-gray-700 uppercase bg-gray-50 border border-gray-200")
            )),
            rx.el.tbody(rx.el.tr(
                rx.el.td("60", class_name="px-1 py-1 text-[10px] font-semibold text-gray-900 border border-gray-200 text-center"),
                rx.el.td("58", class_name="px-1 py-1 text-[10px] font-semibold text-gray-900 border border-gray-200 text-center"),
                rx.el.td("2", class_name="px-1 py-1 text-[10px] font-semibold text-gray-900 border border-gray-200 text-center"),
                rx.el.td("0", class_name="px-1 py-1 text-[10px] font-semibold text-gray-900 border border-gray-200 text-center")
            )),
            class_name="w-full border-collapse",
        ),
        class_name="w-full mt-auto border border-gray-200 rounded overflow-hidden flex-shrink-0 mb-0",
    )

def render_initial_design(student: BoletinData) -> rx.Component:
    return rx.el.div(
        # Izquierda
        rx.el.div(
            custom_header_dynamic(student.moment),
            performance_summary_box_obj(student),
            rx.el.div(
                rx.foreach(student.left_areas, formation_area_box),
                class_name="flex flex-col w-full gap-1 flex-grow overflow-hidden", 
            ),
            class_name="w-1/2 h-full pr-5 border-r border-dashed border-gray-300 flex flex-col pt-5 pb-5 pl-5 box-border"
        ),
        # Derecha
        rx.el.div(
            student_info_dynamic(student),
            rx.el.div(
                rx.foreach(student.right_areas, formation_area_box),
                class_name="flex flex-col w-full gap-1 flex-grow overflow-hidden",
            ),
            attendance_table_compact(),
            class_name="w-1/2 h-full pl-5 flex flex-col pt-5 pb-5 pr-5 box-border"
        ),
        class_name="flex flex-row w-full h-full p-5 box-border"
    )

# =============================================================================
# RENDERIZADO MAESTRO
# =============================================================================

def render_boletin(student: BoletinData) -> rx.Component:
    """Decide qué diseño usar según el grado."""
    return rx.el.div(
        rx.cond(
            student.numeric_grade >= 9,
            render_highschool_design(student),
            render_initial_design(student)
        ),
        class_name="print-container bg-white shadow-xl print:shadow-none mx-auto mb-8 print:mb-0 relative page-break",
        style={"width": "279mm", "height": "216mm"}
    )

def boletin_page() -> rx.Component:
    """Vista individual (usando StudentState)."""
    return rx.text("Vista individual")

def batch_boletin_page() -> rx.Component:
    """Vista de lote (usando CoordinatorState)."""
    return rx.el.div(
        print_style(),
        rx.el.div(
             rx.el.a(rx.el.button("Volver al Dashboard", class_name="bg-gray-200 px-3 py-1 rounded text-sm font-bold text-gray-700"), href="/dashboard/coordinator"),
             rx.el.button("IMPRIMIR LOTE COMPLETO", on_click=rx.call_script("window.print()"), class_name="bg-blue-600 text-white px-4 py-1 rounded text-sm font-bold hover:bg-blue-700"),
             class_name="no-print flex justify-between items-center w-[279mm] mx-auto mb-4 p-3 sticky top-0 bg-white/95 backdrop-blur z-50 shadow-md border-b border-gray-200 rounded-b-lg"
        ),
        # Renderizado protegido
        rx.cond(
            CoordinatorState.batch_boletin_data,
            rx.foreach(CoordinatorState.batch_boletin_data, render_boletin),
            rx.el.div(
                rx.el.h2("Generando boletines...", class_name="text-xl font-bold text-gray-500 mb-2"),
                rx.spinner(size="3"),
                class_name="flex flex-col items-center justify-center py-20"
            )
        ),
        class_name="min-h-screen bg-gray-100 py-4 flex flex-col items-center print:bg-white print:p-0"
    )