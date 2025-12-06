import streamlit as st
import pandas as pd
import pickle
import numpy as np

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN E IMPORTACIÓN DE RECURSOS
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Sistema de Cribado TEA", page_icon="🧩", layout="centered")

@st.cache_resource
def load_resources():
    # Cargamos los archivos listados en tu directorio
    try:
        with open('modelo.pkl', 'rb') as f_model:
            model = pickle.load(f_model)
        with open('encoders.pkl', 'rb') as f_enc:
            encoders = pickle.load(f_enc)
        return model, encoders
    except FileNotFoundError:
        return None, None

model, encoders = load_resources()

if model is None:
    st.error("⚠️ Error crítico: No se encuentran 'modelo.pkl' o 'encoders.pkl'. Verifica que los archivos estén en la misma carpeta que app.py.")
    st.stop()

# -----------------------------------------------------------------------------
# 2. DEFINICIÓN DE PREGUNTAS Y OPCIONES (AQ-10 Español)
# -----------------------------------------------------------------------------
# Preguntas extraídas del documento oficial [cite: 5]
PREGUNTAS_AQ10 = [
    "1. Con frecuencia percibo pequeños sonidos cuando los demás no lo hacen",
    "2. Usualmente me concentro en toda la película en lugar de pequeños detalles",
    "3. Se me facilita hacer más de una cosa a la vez",
    "4. Si hay una interrupción, puedo volver inmediatamente a donde estaba",
    "5. Se me facilita 'leer entre líneas' cuando alguien me habla",
    "6. Puedo decir cuando alguien me está escuchando o cuando se está aburriendo",
    "7. Cuando estoy leyendo una historia, se me dificulta identificar las intenciones de los personajes",
    "8. Me gusta coleccionar información acerca de categorías de cosas (ejemplo: tipos de autos, de aves, de trenes, tipos de plantas, etc.)",
    "9. Se me facilita saber lo que alguien está pensando o sintiendo simplemente mirándole a la cara",
    "10. Se me dificulta distinguir las intenciones de la gente"
]

OPCIONES = [
    "Definitivamente de acuerdo",
    "Ligeramente de acuerdo",
    "Ligeramente en desacuerdo",
    "Definitivamente en desacuerdo"
]

# Lógica de Puntuación 
# Items que suman 1 punto si la respuesta es ACUERDO (Definitivamente o Ligeramente)
ITEMS_ACUERDO = [1, 7, 8, 10]
# Items que suman 1 punto si la respuesta es DESACUERDO (Definitivamente o Ligeramente)
ITEMS_DESACUERDO = [2, 3, 4, 5, 6, 9]

def calcular_puntaje(indice_pregunta, respuesta):
    """
    Calcula el puntaje (0 o 1) basado en el índice de la pregunta (1-10) y la respuesta seleccionada.
    """
    if respuesta is None:
        return 0
    
    es_acuerdo = "de acuerdo" in respuesta
    es_desacuerdo = "en desacuerdo" in respuesta
    
    # Lógica para ítems 1, 7, 8, 10 
    if indice_pregunta in ITEMS_ACUERDO:
        return 1 if es_acuerdo else 0
    
    # Lógica para ítems 2, 3, 4, 5, 6, 9 
    if indice_pregunta in ITEMS_DESACUERDO:
        return 1 if es_desacuerdo else 0
        
    return 0

# -----------------------------------------------------------------------------
# 3. INTERFAZ DE USUARIO
# -----------------------------------------------------------------------------
st.title("Sistema de Cribado de TEA")
st.markdown("""
Esta herramienta utiliza Inteligencia Artificial para estimar la probabilidad de rasgos del espectro autista basándose en el test **AQ-10 (Adultos)**.
> *Nota: Este sistema es una herramienta de apoyo y **no sustituye un diagnóstico clínico profesional**.*
""")

with st.form("form_evaluacion"):
    
    # --- SECCIÓN 1: DATOS DEMOGRÁFICOS ---
    st.subheader("1. Datos Demográficos")
    
    col1, col2 = st.columns(2)
    
    with col1:
        age = st.number_input("Edad (Años)", min_value=1, max_value=100, value=18)
        
        # Mapeo para visualización en español -> valor interno en inglés/formato modelo
        sex_options = {"Masculino": "M", "Femenino": "F"}
        sex_label = st.selectbox("Sexo", list(sex_options.keys()))
        sex_val = sex_options[sex_label]
        
        # Opciones basadas en el entrenamiento
        eth_options = {
            "Blanco-Europeo": "White-European",
            "Latino/Hispano": "Hispanic",
            "Asiático": "Asian",
            "Medio Oriente": "Middle Eastern",
            "Negro": "Black",
            "Sur de Asia": "South Asian",
            "Mestizo": "Mixed",
            "Pasifika": "Pasifika",
            "Nativo Indio": "Native Indian",
            "Turco": "Turkish",
            "Otros": "Others",
        }
        ethnicity_label = st.selectbox("Grupo Étnico", list(eth_options.keys()))
        ethnicity_val = eth_options[ethnicity_label]

    with col2:
        jaundice_label = st.selectbox("¿Nació con ictericia?", ["No", "Sí"])
        jaundice_val = "YES" if jaundice_label == "Sí" else "NO"
        
        family_asd_label = st.selectbox("¿Familiares directos con TEA?", ["No", "Sí"])
        family_asd_val = "YES" if family_asd_label == "Sí" else "NO"
        
        # # Mapeo basado en categorías de entrenamiento
        # who_options = {
        #     "Uno mismo": "Self",
        #     "Familiar": "Family Member",
        #     "Profesional de Salud": "Health Care Professional",
        #     "Otro": "Others" # 'Other' o 'Others' según tu limpieza de datos
        # }
        # who_label = st.selectbox("¿Quién completa el test?", list(who_options.keys()))
        # who_val = who_options[who_label]

    st.markdown("---")
    
    # --- SECCIÓN 2: CUESTIONARIO AQ-10 ---
    st.subheader("2. Cuestionario AQ-10")
    st.write("Seleccione la opción que mejor describa su comportamiento:")
    
    respuestas_usuario = {}
    
    # Renderizamos las 10 preguntas
    for i, pregunta in enumerate(PREGUNTAS_AQ10, start=1):
        st.markdown(f"**{pregunta}**")
        respuestas_usuario[i] = st.radio(
            f"Respuesta {i}", 
            OPCIONES, 
            index=None, 
            key=f"p{i}", 
            label_visibility="collapsed",
            horizontal=True
        )
        st.write("") # Espacio visual

    submit_btn = st.form_submit_button("🔍 ANALIZAR RESULTADOS", type="primary")

# -----------------------------------------------------------------------------
# 4. LÓGICA DE PROCESAMIENTO
# -----------------------------------------------------------------------------
if submit_btn:
    # 1. Validar que todas las preguntas fueron respondidas
    if any(r is None for r in respuestas_usuario.values()):
        st.warning("⚠️ Por favor, responda todas las preguntas del cuestionario AQ-10.")
        st.stop()

    # 2. Calcular puntajes A1-A10
    scores_calculados = {}
    for i in range(1, 11):
        scores_calculados[f'A{i}'] = calcular_puntaje(i, respuestas_usuario[i])
    
    # 3. Preparar DataFrame (Mismos nombres de columnas que en el entrenamiento)
    input_dict = {
        'A1': [scores_calculados['A1']], 
        'A2': [scores_calculados['A2']], 
        'A3': [scores_calculados['A3']],
        'A4': [scores_calculados['A4']], 
        'A5': [scores_calculados['A5']], 
        'A6': [scores_calculados['A6']],
        'A7': [scores_calculados['A7']], 
        'A8': [scores_calculados['A8']], 
        'A9': [scores_calculados['A9']],
        'A10': [scores_calculados['A10']],
        'Age_Years': [age],
        'Sex': [sex_val],
        'Ethnicity': [ethnicity_val],
        'Jaundice': [jaundice_val],
        'Family_mem_with_ASD': [family_asd_val],
        # 'Who_completed_the_test': 'Self'
    }
    
    df_input = pd.DataFrame(input_dict)

    # 4. Codificación (Label Encoding)
    # Importante: Manejar excepciones si una categoría no fue vista en el entrenamiento
    cat_cols = ['Sex', 'Ethnicity', 'Jaundice', 'Family_mem_with_ASD', 'Who_completed_the_test']
    
    try:
        for col in cat_cols:
            if col in encoders:
                encoder = encoders[col]
                # Normalización rápida para evitar errores de mayúsculas/espacios
                val_original = df_input[col].iloc[0]
                
                # Intentar transformar. Si falla, usar una clase por defecto o 'Others'
                try:
                    df_input[col] = encoder.transform(df_input[col])
                except ValueError:
                    # Fallback simple: Si el valor no existe en el encoder (ej. 'Latino' vs 'Hispanic'),
                    # intentamos asignar el valor más común o 'Others' si existe.
                    # En producción esto debe ser más robusto.
                    if 'Others' in encoder.classes_:
                        df_input[col] = encoder.transform(['Others'])
                    else:
                        # Si no hay 'Others', usamos la clase 0 (arbitrario para no romper)
                        df_input[col] = 0
                        st.warning(f"Nota: La categoría '{val_original}' en '{col}' fue ajustada automáticamente.")

        # 5. Predicción
        prediction = model.predict(df_input)[0]
        probability = model.predict_proba(df_input)[0][1]
        
        print("Predicción:", prediction)
        print("Probabilidad TEA:", probability)

        # 6. Mostrar Resultados
        st.markdown("---")
        st.subheader("📋 Informe de Resultados")
        
        col_resultado, col_score_aq = st.columns(2)
        
        with col_score_aq:
            puntaje_aq = sum(scores_calculados.values())
            st.metric("Puntaje AQ-10", f"{puntaje_aq}/10")

        with col_resultado:
            st.write("Probabilidad estimada por IA:")
            
            # Semáforo de riesgo
            if probability < 0.35:
                st.success(f"### RIESGO BAJO ({probability:.1%})")
                st.write("No se detectan patrones significativos de TEA.")
            elif probability < 0.70:
                st.warning(f"### RIESGO MEDIO ({probability:.1%})")
                st.write("Se detectan algunos patrones. Se recomienda seguimiento.")
            else:
                st.error(f"### RIESGO ALTO ({probability:.1%})")
                st.write("Patrones altamente compatibles con TEA. Se sugiere evaluación profesional.")
        
        # Aviso legal importante
        st.markdown("---")
        st.info("""
        ⚠️ **AVISO IMPORTANTE:**
        
        Este resultado **NO constituye un diagnóstico médico certificado**. Es una estimación estadística 
        basada en análisis de datos mediante Inteligencia Artificial, cuyo único propósito es servir como 
        herramienta de **orientación inicial**.
        
        **Esta evaluación debe utilizarse exclusivamente para:**
        - Ayudarle a decidir si es conveniente consultar con un especialista
        - Identificar posibles señales que ameriten atención profesional
        
        **Para un diagnóstico definitivo**, es imprescindible acudir con un profesional de la salud 
        especializado en Trastornos del Espectro Autista (psicólogo clínico, psiquiatra o neurólogo).
        """)

    except Exception as e:
        st.error(f"Ocurrió un error al procesar los datos: {e}")
        st.write("Detalle técnico:", e)