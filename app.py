import streamlit as st
import json
import os
import pandas as pd
import requests

# --- 1. CONFIGURACIÓN DE ARCHIVOS ---
PARTIDOS_FILE = "partidos_2026.json"
PREDICCIONES_FILE = "predicciones_2026.json"

# --- 2. TU CLAVE DE LA API ---
API_KEY = "34e74abcfb334d38bf187fdb8c5ae3ae"

# --- 3. USUARIOS Y CONTRASEÑAS ---
USUARIOS = {
    "Pablo": "1234",
    "Brenda": "1234",
    "Milagros": "1234",
    "Admin": "admin123"
}

# --- DICCIONARIO DE TRADUCCIÓN (API INGLÉS -> NUESTRO SISTEMA ESPAÑOL) ---
TRADUCTOR_API = {
    "Mexico": "México", "South Africa": "Sudáfrica", "South Korea": "Corea del Sur", 
    "Czechia": "República Checa", "Czech Republic": "República Checa", "Canada": "Canadá", 
    "Bosnia and Herzegovina": "Bosnia", "United States": "Estados Unidos", "USA": "Estados Unidos",
    "Switzerland": "Suiza", "Brazil": "Brasil", "Morocco": "Marruecos", "Haiti": "Haití",
    "Scotland": "Escocia", "Turkey": "Turquía", "Türkiye": "Turquía", "Germany": "Alemania",
    "Netherlands": "Países Bajos", "Japan": "Japón", "Ivory Coast": "Costa de Marfil",
    "Côte d'Ivoire": "Costa de Marfil", "Sweden": "Suecia", "Tunisia": "Túnez", "Spain": "España",
    "Cape Verde": "Cabo Verde", "Belgium": "Bélgica", "Egypt": "Egipto", "Saudi Arabia": "Arabia Saudita",
    "New Zealand": "Nueva Zelanda", "France": "Francia", "Iraq": "Irak", "Norway": "Noruega",
    "Algeria": "Argelia", "Jordan": "Jordania", "DR Congo": "RD Congo", "Congo DR": "RD Congo",
    "England": "Inglaterra", "Croatia": "Croacia", "Panama": "Panamá", "Uzbekistan": "Uzbekistán"
}

# --- 4. SISTEMA DE LOGIN ---
if "usuario" not in st.session_state:
    st.session_state["usuario"] = None

if st.session_state["usuario"] is None:
    st.title("🔐 Bienvenido al Prode Mundial 2026")
    st.write("Por favor, selecciona tu nombre e ingresa tu PIN de 4 dígitos.")
    
    usuario_input = st.selectbox("Usuario:", [""] + list(USUARIOS.keys()))
    password_input = st.text_input("Contraseña:", type="password")
    
    if st.button("Entrar"):
        if usuario_input != "" and USUARIOS.get(usuario_input) == password_input:
            st.session_state["usuario"] = usuario_input
            st.rerun()
        else:
            st.error("❌ Usuario o contraseña incorrectos.")
    st.stop() 

if st.sidebar.button("Cerrar Sesión"):
    st.session_state["usuario"] = None
    st.rerun()

st.sidebar.markdown(f"👤 **Usuario activo:** {st.session_state['usuario']}")
st.sidebar.markdown("---")

# --- FUNCIONES DE ARCHIVOS Y PUNTUACIÓN ---
def cargar_json(archivo):
    if not os.path.exists(archivo):
        return {}
    with open(archivo, "r", encoding="utf-8") as f:
        return json.load(f)

def guardar_json(archivo, datos):
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=4)

def calcular_puntos(gl_real, gv_real, gl_pred, gv_pred):
    if gl_real is None or gv_real is None or gl_pred is None or gv_pred is None:
        return 0
    if gl_real == gl_pred and gv_real == gv_pred:
        return 3
    ganador_real = "L" if gl_real > gv_real else ("V" if gv_real > gl_real else "E")
    ganador_pred = "L" if gl_pred > gv_pred else ("V" if gv_pred > gl_real else "E")
    if ganador_real == ganador_pred:
        return 1
    return 0

# --- FUNCION DE CONEXIÓN A LA API ---
def sincronizar_api(partidos_actuales):
    url = "https://api.football-data.org/v4/competitions/WC/matches"
    headers = {'X-Auth-Token': API_KEY}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            error_msg = response.json().get('message', f'Código de error {response.status_code}')
            return False, f"Error al conectar con la API: {error_msg}"
            
        data = response.json()
        partidos_encontrados = 0
        
        for match in data.get('matches', []):
            if match['status'] in ['FINISHED', 'AWARDED']:
                eq_local_api = match['homeTeam']['name']
                eq_visita_api = match['awayTeam']['name']
                goles_l = match['score']['fullTime']['home']
                goles_v = match['score']['fullTime']['away']
                
                eq_local = TRADUCTOR_API.get(eq_local_api, eq_local_api)
                eq_visita = TRADUCTOR_API.get(eq_visita_api, eq_visita_api)
                
                for p_id, datos in partidos_actuales.items():
                    if datos['local'] == eq_local and datos['visitante'] == eq_visita:
                        partidos_actuales[p_id]['goles_l'] = goles_l
                        partidos_actuales[p_id]['goles_v'] = goles_v
                        partidos_encontrados += 1
                        
        return True, f"¡Éxito! Se sincronizaron {partidos_encontrados} partidos finalizados desde la base de datos oficial."
        
    except Exception as e:
        return False, f"Error técnico de conexión: {str(e)}"

# --- CARGA DE DATOS ---
partidos = cargar_json(PARTIDOS_FILE)
predicciones = cargar_json(PREDICCIONES_FILE)

# --- 5. INTERFAZ PRINCIPAL ---
st.title("🏆 Prode Mundial 2026")

opciones_menu = ["Tabla de Posiciones", "Cargar mis Pronósticos"]
if st.session_state["usuario"] == "Admin":
    opciones_menu.append("Cargar Resultados Reales (Admin)")

opcion = st.sidebar.radio("Ir a:", opciones_menu)

# TABLA DE POSICIONES
if opcion == "Tabla de Posiciones":
    st.header("📊 Ranking General")
    puntajes = {user: 0 for user in USUARIOS.keys() if user != "Admin"}
    
    for usuario_pred, pronosticos in predicciones.items():
        if usuario_pred in puntajes:
            for p_id, pronostico in pronosticos.items():
                if p_id in partidos:
                    p_real = partidos[p_id]
                    puntos = calcular_puntos(
                        p_real["goles_l"], p_real["goles_v"],
                        pronostico.get("goles_l"), pronostico.get("goles_v")
                    )
                    puntajes[usuario_pred] += puntos

    df_ranking = pd.DataFrame(list(puntajes.items()), columns=["Jugador", "Puntos"])
    df_ranking = df_ranking.sort_values(by="Puntos", ascending=False).reset_index(drop=True)
    df_ranking.index = df_ranking.index + 1
    st.table(df_ranking)

# CARGAR PRONÓSTICOS
elif opcion == "Cargar mis Pronósticos":
    usuario_actual = st.session_state["usuario"]
    if usuario_actual == "Admin":
        st.warning("⚠️ Eres el Admin. Ve a la pestaña de Administrador para cargar los resultados reales.")
    else:
        st.header(f"✍️ Pronósticos de {usuario_actual}")
        if usuario_actual not in predicciones:
            predicciones[usuario_actual] = {}
            
        filtro = st.radio("Método de carga:", ["Ver todos los partidos", "Filtrar por fecha"], horizontal=True)
        
        partidos_filtrados = partidos
        if filtro == "Filtrar por fecha":
            fechas_unicas = sorted(list(set(datos["fecha"] for datos in partidos.values())), key=lambda x: [int(i) for i in x.split("/")])
            fecha_sel = st.selectbox("Selecciona la fecha que deseas cargar:", fechas_unicas)
            partidos_filtrados = {p_id: datos for p_id, datos in partidos.items() if datos["fecha"] == fecha_sel}
        
        with st.form("form_predicciones"):
            nuevas_predicciones = {}
            for p_id, datos in partidos_filtrados.items():
                st.markdown(f"🗓️ **Fecha: {datos['fecha']}** | Grupo {datos['grupo']} | **{datos['local']} vs {datos['visitante']}**")
                
                pred_anterior = predicciones[usuario_actual].get(p_id, {"goles_l": 0, "goles_v": 0})
                
                col1, col2 = st.columns(2)
                with col1:
                    gl = st.number_input(f"Goles {datos['local']}", min_value=0, value=int(pred_anterior["goles_l"]), key=f"l_{p_id}")
                with col2:
                    gv = st.number_input(f"Goles {datos['visitante']}", min_value=0, value=int(pred_anterior["goles_v"]), key=f"v_{p_id}")
                
                nuevas_predicciones[p_id] = {"goles_l": gl, "goles_v": gv}
                st.write("---")
                
            if st.form_submit_button("Guardar Pronósticos"):
                predicciones[usuario_actual].update(nuevas_predicciones)
                guardar_json(PREDICCIONES_FILE, predicciones)
                st.success("¡Pronósticos guardados correctamente!")

# PANEL ADMIN
elif opcion == "Cargar Resultados Reales (Admin)" and st.session_state["usuario"] == "Admin":
    st.header("⚙️ Panel de Resultados Oficiales")
    
    st.info("🤖 **Sincronización Automática Global**")
    st.write("Conéctate a la base de datos mundial para descargar los resultados al instante.")
    if st.button("🌍 Descargar Resultados Oficiales"):
        with st.spinner('Conectando con la base de datos...'):
            exito, mensaje = sincronizar_api(partidos)
            if exito:
                guardar_json(PARTIDOS_FILE, partidos)
                st.success(mensaje)
                st.rerun()
            else:
                st.error(mensaje)
                
    st.markdown("---")
    st.subheader("Carga Manual (De Respaldo)")
    
    filtro_admin = st.radio("Filtrar partidos por:", ["Ver todos", "Por fecha"], horizontal=True, key="filter_admin")
    partidos_admin_filtrados = partidos
    if filtro_admin == "Por fecha":
        fechas_unicas_admin = sorted(list(set(datos["fecha"] for datos in partidos.values())), key=lambda x: [int(i) for i in x.split("/")])
        fecha_sel_admin = st.selectbox("Selecciona la fecha real:", fechas_unicas_admin)
        partidos_admin_filtrados = {p_id: datos for p_id, datos in partidos.items() if datos["fecha"] == fecha_sel_admin}

    with st.form("form_admin"):
        nuevos_resultados = {}
        for p_id, datos in partidos.items():
            if p_id in partidos_admin_filtrados:
                st.markdown(f"🗓️ **{datos['fecha']}** | Grupo {datos['grupo']} | **{datos['local']} vs {datos['visitante']}**")
                gl_actual = datos["goles_l"] if datos["goles_l"] is not None else 0
                gv_actual = datos["goles_v"] if datos["goles_v"] is not None else 0
                jugado = st.checkbox("Partido finalizado", value=(datos["goles_l"] is not None), key=f"jugado_{p_id}")
                
                col1, col2 = st.columns(2)
                with col1:
                    gl = st.number_input(f"Real {datos['local']}", min_value=0, value=int(gl_actual), key=f"admin_l_{p_id}")
                with col2:
                    gv = st.number_input(f"Real {datos['visitante']}", min_value=0, value=int(gv_actual), key=f"admin_v_{p_id}")
                st.write("---")
                
                nuevos_resultados[p_id] = {
                    "local": datos["local"], "visitante": datos["visitante"], "grupo": datos["grupo"], "fecha": datos["fecha"],
                    "goles_l": gl if jugado else None, "goles_v": gv if jugado else None
                }
            else:
                nuevos_resultados[p_id] = datos
            
        if st.form_submit_button("Actualizar Resultados Oficiales"):
            guardar_json(PARTIDOS_FILE, nuevos_resultados)
            st.success("Resultados manuales actualizados.")