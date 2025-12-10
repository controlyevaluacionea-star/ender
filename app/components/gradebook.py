import reflex as rx
from typing import Callable, Any, ClassVar
from app.states.maestra_state import MaestraState
from app.components.student_loader import DraggableRow
from reflex.vars.base import Var

# Tipos de fábrica de callbacks: reciben student Var y activity Var y devuelven un event handler
SetGradeFactory = Callable[[object, dict], Callable[[str], None]]
SaveGradeFactory = Callable[[object, dict], Callable[[], None]]
StartEditActivityFn = Callable[[dict], None]
ConfirmDeleteActivityFn = Callable[[dict], None]
ToggleAddActivityFn = Callable[[bool], None]


def grade_input(student, activity, set_grade_factory: SetGradeFactory, save_grade_factory: SaveGradeFactory, is_literal_grading_var, pending_grades_var):
    # Prepare optional save handler only if provided
    save_handler = None
    try:
        if save_grade_factory:
            save_handler = save_grade_factory(student, activity)
    except Exception:
        save_handler = None

    # Build on_change handler. Prefer provided factory; otherwise, if MaestraState
    # is available, call its event to update the grade (keeps behavior similar to student_loader).
    on_change_handler = None
    if set_grade_factory:
        on_change_handler = lambda val: set_grade_factory(student, activity)(val)
    else:
        try:
            if 'MaestraState' in globals():
                on_change_handler = lambda val: MaestraState.update_student_grade(student.id, rx.cond((activity.get("id") != None) & (activity.get("id") != ""), activity.get("id"), activity.get("name")), val)
        except Exception:
            on_change_handler = None

    # Compute a safe default_value: avoid indexing Vars (which would raise VarTypeError)
    try:
        # If either `student` or `activity` is a Reflex Var, build a JS expression
        # that looks up the saved grade at runtime. This avoids evaluating Python
        # dicts at compile time while still showing stored grades in the UI.
        if any(hasattr(x, "_js_expr") for x in (student, activity)):
            # Build a JS expression that:
            # 1) reads candidate keys from activity (id/name/descripcion)
            # 2) checks student.grades for direct matches across areas
            # 3) inspects nested momentos.actividades for matching id or descripcion
            js_expr = (
                "(function(){try{const s=%s;const a=%s;if(!s||!s.grades) return '';" \
                "const cand=[a.id||a.name||a.descripcion];for(let c of cand){if(c!=null&&c!==undefined&&Object.prototype.hasOwnProperty.call(s.grades,c))return s.grades[c]||'';}" \
                "for(const areaKey in s.grades){const areaObj=s.grades[areaKey];if(areaObj&&typeof areaObj==='object'){for(const c of cand){if(c!=null&&c!==undefined&&Object.prototype.hasOwnProperty.call(areaObj,c))return areaObj[c]||'';}for(const mKey in areaObj){const m=areaObj[mKey];if(m&&m.actividades){for(const act of m.actividades||[]){if(act&&act.id&&(act.id===(a.id||a.name||a.descripcion)))return act.calificacion||'';let desc=(act.descripcion||act.name||'').toString().trim().toLowerCase();let acand=(a.descripcion||a.name||'').toString().trim().toLowerCase();if(desc&&acand&&desc===acand) return act.calificacion||'';}}}}}return ''; }catch(e){return '';}})()" % (student._js_expr, activity._js_expr)
            )
            default_val = Var(_js_expr=js_expr)
        else:
            # student is a plain object at compile-time; compute default from its grades dict
            # Try several lookup strategies to handle different DB shapes:
            # 1) direct key by id/name/descripcion
            # 2) search each area map for a matching id -> grade
            # 3) search nested 'momentos' -> 'actividades' for matching descripcion
            def _norm(s: str) -> str:
                try:
                    return (s or "").strip().lower()
                except Exception:
                    return ""

            candidates = [activity.get("id"), activity.get("name"), activity.get("descripcion")]
            candidates = [c for c in candidates if c]

            def _grade_from_area_obj(area_obj) -> str | None:
                # area_obj may be a flat dict {act_id: grade} or a dict of momentos
                if isinstance(area_obj, dict):
                    # direct mapping
                    for c in candidates:
                        if c in area_obj and isinstance(area_obj[c], (str, int)):
                            return str(area_obj[c] or "")
                    # nested: look into each momento.v.actividades-like structure
                    for momento_val in area_obj.values():
                        if isinstance(momento_val, dict):
                            for actividad in momento_val.get("actividades", []):
                                # match by id first
                                if actividad.get("id") and actividad.get("id") in candidates:
                                    return str(actividad.get("calificacion", "") or "")
                                # then match by normalized descripcion/name
                                desc = actividad.get("descripcion") or actividad.get("name")
                                if _norm(desc) and any(_norm(desc) == _norm(c) for c in candidates):
                                    return str(actividad.get("calificacion", "") or "")
                return None

            default_val = ""
            if hasattr(student, "grades"):
                grades_root = student.grades
            else:
                grades_root = student.get("grades", {}) if isinstance(student, dict) else {}

            # If grades_root appears to be already the per-area map, search in the selected area maps
            if isinstance(grades_root, dict):
                # Try direct lookup across all areas
                for area_obj in grades_root.values():
                    try:
                        found = _grade_from_area_obj(area_obj)
                        if found is not None:
                            default_val = found
                            break
                    except Exception:
                        continue
            # Ensure string
            default_val = str(default_val or "")
    except Exception:
        default_val = ""

    input_props = {
            "type": "text",
            "on_change": on_change_handler,
            "class_name": "w-[40px] text-center bg-transparent border-none outline-none text-sm font-medium text-gray-700 p-1 transition-colors placeholder-gray-300 uppercase",
            "placeholder": rx.cond(is_literal_grading_var, "A-E", "-"),
            "max_length": rx.cond(is_literal_grading_var, 1, 2),
            "default_value": default_val,
    }
    # The save_handler from save_grade_factory is intended to be called on_blur.
    # It should be a handler that persists the state, which is what update_student_grade does.
    if save_handler:
        input_props["on_blur"] = save_handler

    # Determine class_name: if pending_grades_var is a reactive Var-like with 'contains',
    # use rx.cond to apply pending style; otherwise use a static normal class.
    try:
        has_pending_api = pending_grades_var is not None and hasattr(pending_grades_var, "contains")
    except Exception:
        has_pending_api = False

    if has_pending_api:
        class_name_expr = rx.cond(
            pending_grades_var.contains(student.cedula) & pending_grades_var[student.cedula].contains(rx.cond(activity.get("id"), activity.get("id"), activity.get("name"))),
            "w-32 flex justify-center p-2 border-r border-gray-100 last:border-r-0 bg-yellow-100/70 transition-colors",
            "w-32 flex justify-center p-2 border-r border-gray-100 last:border-r-0 transition-colors",
        )
    else:
        class_name_expr = "w-32 flex justify-center p-2 border-r border-gray-100 last:border-r-0 transition-colors"

    return rx.el.div(
        rx.el.input(**input_props),
        class_name=class_name_expr,
    )

def activity_header(activity, start_edit_activity_fn: StartEditActivityFn, confirm_delete_activity_fn: ConfirmDeleteActivityFn):
    return rx.popover.root(
        rx.popover.trigger(
            rx.button(
                rx.el.span(
                    rx.cond(
                        (activity.get("descripcion") != None) & (activity.get("descripcion") != ""),
                        activity.get("descripcion"),
                        rx.cond((activity.get("name") != None) & (activity.get("name") != ""), activity.get("name"), activity.get("id", "")),
                    ),
                    class_name="truncate max-w-[90px]",
                ),
                rx.icon("chevron-down", size=12, class_name="ml-1 shrink-0 text-gray-400 group-hover:text-gray-600"),
                variant="ghost", color_scheme="gray", size="1",
                class_name="w-32 shrink-0 px-2 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider bg-gray-50 border-r border-gray-200 last:border-r-0 flex items-center justify-center group hover:bg-gray-100",
            )
        ),
        rx.popover.content(
            rx.el.div(
                # Botón de Editar
                rx.el.button(
                    rx.icon("pencil", size=14, class_name="mr-2"),
                    "Editar",
                    on_click=start_edit_activity_fn(activity) if start_edit_activity_fn else None,
                    class_name="flex items-center w-full text-left px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100 rounded-md",
                ),
                # Botón de Eliminar
                rx.el.button(
                    rx.icon("trash-2", size=14, class_name="mr-2 text-red-500"),
                    rx.el.span("Eliminar", class_name="text-red-500"),
                    on_click=confirm_delete_activity_fn(activity) if confirm_delete_activity_fn else None,
                    class_name="flex items-center w-full text-left px-3 py-1.5 text-sm hover:bg-red-50 rounded-md",
                ),
                class_name="flex flex-col gap-1 p-1.5 bg-white border border-gray-200 rounded-lg shadow-lg w-32",
            ),
            side="top",
            align="center",
        ),
    )


def student_row(
    student,
    idx,
    activities=None,
    set_grade_factory: SetGradeFactory = None,
    save_grade_factory: SaveGradeFactory = None,
    start_edit_activity_fn: StartEditActivityFn = None,
    confirm_delete_activity_fn: ConfirmDeleteActivityFn = None,
    pending_grades_var=None,
    dragged_student_id_var=None,
    set_dragged_student_id_fn=None,
    reorder_students_fn=None,
    is_literal_grading_var=False,
    average_field_name: str = "average_display",
):
    """Renders a single student row in the gradebook."""
    # Determine display index safely: if `idx` is a Reflex Var, avoid Python arithmetic.
    # If idx is a Var, construct a Var expression that adds 1 in JS land.
    if hasattr(idx, "_js_expr"):
        try:
            display_idx = Var(_js_expr=f"({idx._js_expr} + 1)")
        except Exception:
            display_idx = idx
    else:
        display_idx = (idx + 1)

    # Determine iterable for activities without using Python boolean ops on Vars
    if hasattr(activities, "_js_expr"):
        activities_iter = activities
    else:
        activities_iter = activities or []

    return DraggableRow.create(
            rx.el.div(
                rx.el.span(display_idx, class_name="text-gray-400 font-semibold text-xs group-hover:hidden"),
                rx.icon("grip-horizontal", class_name="h-4 w-4 text-gray-400 hidden group-hover:block"),
                class_name="w-12 shrink-0 flex items-center justify-center border-r border-gray-100 p-3 cursor-grab active:cursor-grabbing",
            ),
            rx.el.div(
                rx.el.div(student.name, class_name="font-medium text-gray-900 truncate text-xs"),
                class_name="flex-1 min-w-0 flex items-center px-4 py-3 border-r border-gray-100", # Changed to flex-1
            ),
            rx.foreach(
                activities_iter,
                lambda activity: grade_input(student, activity, set_grade_factory, save_grade_factory, is_literal_grading_var, pending_grades_var),
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.span(
                        getattr(student, average_field_name, ""),
                        class_name=rx.cond(
                            getattr(student, "average_numeric", 0) >= 10,
                            "inline-flex items-center justify-center w-8 h-6 bg-green-100 text-green-700 text-xs font-bold rounded",
                            rx.cond(
                                getattr(student, "average_numeric", 0) > 0,
                                "inline-flex items-center justify-center w-8 h-6 bg-red-100 text-red-700 text-xs font-bold rounded",
                                "text-gray-300 font-medium text-xs",
                            ),
                        ),
                    ),
                    class_name="flex items-center justify-center w-full",
                ),
                class_name="w-24 shrink-0 flex items-center justify-center px-4 py-3 border-l border-gray-100",
            ),
            class_name="flex w-full bg-white border-b border-gray-100 hover:bg-gray-50 group transition-colors font-['Helvetica',_sans-serif]",
            draggable=True,
            on_drag_start=set_dragged_student_id_fn(student.cedula) if set_dragged_student_id_fn else None,
            on_drop=reorder_students_fn(dragged_student_id_var, student.cedula) if reorder_students_fn else None,
            on_drag_over=rx.prevent_default,
            key=student.cedula,
        )


def gradebook_table(students, activities, set_grade_factory: SetGradeFactory, save_grade_factory: SaveGradeFactory, start_edit_activity_fn: StartEditActivityFn, confirm_delete_activity_fn: ConfirmDeleteActivityFn, pending_grades_var, is_literal_grading_var=False, dragged_student_id_var=None, set_dragged_student_id_fn=None, reorder_students_fn=None):
    """Renders only the gradebook table (headers + rows)."""
    header = rx.el.div(
        rx.el.div(
            rx.el.div("N°", class_name="w-12 shrink-0 px-2 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-r border-gray-100 last:border-r-0"),
            rx.el.div("Nombre del Estudiante", class_name="flex-1 min-w-0 px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider border-r border-gray-100 last:border-r-0"),
            rx.foreach(activities, lambda activity: activity_header(activity, start_edit_activity_fn, confirm_delete_activity_fn)),
            rx.el.div("Prom", class_name="w-24 shrink-0 px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider border-l border-gray-100"),
            class_name="flex w-full border-b bg-gray-50 sticky top-0 z-20 font-['Helvetica',_sans-serif]",
        ),
    )

    body = rx.el.div(
        rx.foreach(
            students,
            lambda student, idx: student_row(
                student=student,
                idx=idx,
                activities=activities,
                set_grade_factory=set_grade_factory,
                save_grade_factory=save_grade_factory,
                start_edit_activity_fn=start_edit_activity_fn,
                confirm_delete_activity_fn=confirm_delete_activity_fn,
                pending_grades_var=pending_grades_var,
                dragged_student_id_var=dragged_student_id_var,
                set_dragged_student_id_fn=set_dragged_student_id_fn,
                reorder_students_fn=reorder_students_fn,
                is_literal_grading_var=is_literal_grading_var,
            ),
        ),
        class_name="flex flex-col w-full divide-y divide-gray-100",
    )

    table_wrapper = rx.el.div(
        header,
        body,
        class_name="border rounded-xl shadow-sm bg-white overflow-hidden",
    )

    return table_wrapper
