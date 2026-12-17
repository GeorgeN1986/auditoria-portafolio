# Demo de auditoría operativa

Aplicación web de demostración para capturar auditorías con checklist, evidencia fotográfica, observaciones y semáforo de cumplimiento.

> Proyecto demostrativo con criterios y datos ficticios. No representa una auditoría real.

## Funciones
- Crear auditorías por fecha, unidad y auditor.
- Capturar resultado por criterio: Cumple, No cumple, No aplica o Sin revisar.
- Adjuntar foto de evidencia (JPG/PNG) y observaciones.
- Guardar localmente en SQLite y consultar auditorías previas.
- Calcular cumplimiento y semáforo (verde ≥90%, amarillo ≥85% y <90%, rojo <85%).

## Reglas de cálculo (configurables)
- Cumple suma los puntos del criterio; No cumple suma cero.
- No aplica se excluye del denominador.
- Los criterios sin revisar no entran en la calificación.

## Cómo ejecutarla
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```
Luego abre http://localhost:8501.

## Tecnologías
Python, Streamlit y SQLite.

## Privacidad
Los datos se guardan localmente en `demo_auditoria.db`, archivo excluido del repositorio mediante `.gitignore`.