import sqlite3
from datetime import date
from pathlib import Path

import streamlit as st


# Demo genérica de portafolio: los registros se guardan localmente
# en una base SQLite dentro de esta carpeta.
DB_PATH = Path(__file__).resolve().parent / "demo_auditoria.db"

CRITERIA = [
    ("Espacio de trabajo", "Los escritorios tienen suficiente iluminación.", 1),
    ("Espacio de trabajo", "Las sillas pueden ajustarse para el usuario.", 2),
    ("Equipos", "Cada equipo tiene una etiqueta de identificación.", 2),
    ("Equipos", "Los cables están organizados para evitar tropiezos.", 1),
    ("Documentación", "Las instrucciones de uso están disponibles para el equipo.", 2),
    ("Documentación", "Las tareas pendientes tienen una persona responsable.", 3),
    ("Comunicación", "El equipo conoce el canal para reportar incidencias.", 1),
    ("Seguimiento", "Las incidencias tienen una fecha de revisión.", 1),
]

RESULTS = ["Sin revisar", "Cumple", "No cumple", "No aplica"]


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_db():
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                audit_date TEXT NOT NULL,
                location TEXT NOT NULL,
                auditor TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS answers (
                audit_id INTEGER NOT NULL,
                criterion_id INTEGER NOT NULL,
                result TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                photo BLOB,
                PRIMARY KEY (audit_id, criterion_id),
                FOREIGN KEY (audit_id) REFERENCES audits(id)
            )
            """
        )


def list_audits():
    with connect() as connection:
        return connection.execute(
            """
            SELECT id, audit_date, location, auditor
            FROM audits
            ORDER BY id DESC
            """
        ).fetchall()


def create_audit(audit_date, location, auditor):
    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO audits (audit_date, location, auditor)
            VALUES (?, ?, ?)
            """,
            (audit_date.isoformat(), location, auditor),
        )
        return cursor.lastrowid


def load_answers(audit_id):
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT criterion_id, result, note, photo
            FROM answers
            WHERE audit_id = ?
            """,
            (audit_id,),
        ).fetchall()

    return {
        criterion_id: {"result": result, "note": note, "photo": photo}
        for criterion_id, result, note, photo in rows
    }


def save_answers(audit_id, answers):
    with connect() as connection:
        for answer in answers:
            connection.execute(
                """
                INSERT INTO answers
                    (audit_id, criterion_id, result, note, photo)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(audit_id, criterion_id) DO UPDATE SET
                    result = excluded.result,
                    note = excluded.note,
                    photo = COALESCE(excluded.photo, answers.photo)
                """,
                (
                    audit_id,
                    answer["criterion_id"],
                    answer["result"],
                    answer["note"],
                    answer["photo"],
                ),
            )


def calculate_score(answers):
    """Demo: No aplica se excluye del denominador; los pendientes no cuentan."""
    applicable = [
        (criterion_id, points)
        for criterion_id, (_, _, points) in enumerate(CRITERIA, start=1)
        if answers.get(criterion_id, {}).get("result") != "No aplica"
    ]

    reviewed = [
        (criterion_id, points)
        for criterion_id, points in applicable
        if answers.get(criterion_id, {}).get("result") in ("Cumple", "No cumple")
    ]

    possible_points = sum(points for _, points in reviewed)
    earned_points = sum(
        points
        for criterion_id, points in reviewed
        if answers[criterion_id]["result"] == "Cumple"
    )

    percentage = (
        (earned_points / possible_points * 100)
        if possible_points
        else None
    )

    return len(reviewed), len(CRITERIA), percentage


def traffic_light(percentage):
    if percentage is None:
        return "Sin calificación"
    if percentage >= 90:
        return "Verde"
    if percentage >= 85:
        return "Amarillo"
    return "Rojo"


st.set_page_config(page_title="Demo de auditoría", layout="wide")
initialize_db()

st.title("Demo de auditoría operativa")
st.caption(
    "Proyecto demostrativo con criterios y datos ficticios. "
    "Los resultados no representan una auditoría real."
)

with st.expander("Reglas de cálculo de esta demo"):
    st.write(
        "Cumple suma los puntos del criterio; No cumple suma cero; "
        "No aplica se excluye del denominador. Los criterios sin revisar "
        "no entran todavía en la calificación. Verde: ≥90%; "
        "amarillo: ≥85% y <90%; rojo: <85%."
    )

st.header("Crear auditoría")
with st.form("new_audit"):
    audit_date = st.date_input("Fecha", value=date.today())
    location = st.text_input("Unidad de demostración", placeholder="Sucursal Centro")
    auditor = st.text_input("Auditor de demostración", placeholder="Nombre de ejemplo")
    create_button = st.form_submit_button("Crear auditoría")

if create_button:
    if not location.strip() or not auditor.strip():
        st.error("Completa la unidad y el nombre del auditor.")
    else:
        new_id = create_audit(audit_date, location.strip(), auditor.strip())
        st.session_state["selected_audit_id"] = new_id
        st.success("Auditoría de demostración creada.")

audits = list_audits()

if not audits:
    st.info("Crea una auditoría de demostración para comenzar.")
    st.stop()

labels = {
    audit_id: f"#{audit_id} · {audit_date} · {location} · {auditor}"
    for audit_id, audit_date, location, auditor in audits
}

selected_id = st.selectbox(
    "Selecciona una auditoría",
    options=[row[0] for row in audits],
    format_func=lambda audit_id: labels[audit_id],
    key="selected_audit_id",
)

saved = load_answers(selected_id)
captured_answers = []

st.header("Captura de criterios")
with st.form(f"capture_{selected_id}"):
    for criterion_id, (section, description, points) in enumerate(CRITERIA, start=1):
        old = saved.get(criterion_id, {})
        old_result = old.get("result", "Sin revisar")
        if old_result not in RESULTS:
            old_result = "Sin revisar"

        st.subheader(f"{section} · Criterio {criterion_id} · {points} punto(s)")
        st.write(description)

        result = st.radio(
            "Resultado",
            RESULTS,
            index=RESULTS.index(old_result),
            horizontal=True,
            key=f"result_{selected_id}_{criterion_id}",
        )

        old_photo = old.get("photo")
        if old_photo:
            st.image(old_photo, caption="Evidencia guardada", width=250)

        photo = st.file_uploader(
            "Foto de evidencia (opcional)",
            type=["jpg", "jpeg", "png"],
            key=f"photo_{selected_id}_{criterion_id}",
        )

        note = st.text_area(
            "Observaciones (opcional)",
            value=old.get("note", ""),
            key=f"note_{selected_id}_{criterion_id}",
        )

        captured_answers.append(
            {
                "criterion_id": criterion_id,
                "result": result,
                "note": note,
                "photo": photo.getvalue() if photo else None,
            }
        )

    save_button = st.form_submit_button("Guardar auditoría", type="primary")

if save_button:
    save_answers(selected_id, captured_answers)
    st.success("Auditoría guardada en esta computadora.")
    st.rerun()

current_answers = load_answers(selected_id)
reviewed, total, percentage = calculate_score(current_answers)

st.header("Resumen de la auditoría")
col1, col2, col3 = st.columns(3)
col1.metric("Criterios revisados", f"{reviewed} / {total}")
col2.metric(
    "Cumplimiento",
    "—" if percentage is None else f"{percentage:.1f}%",
)
col3.metric("Semáforo", traffic_light(percentage))

st.caption(
    "Cálculo ilustrativo para portafolio; las reglas son configurables "
    "y deben acordarse con cada cliente antes de usarse en operación."
)