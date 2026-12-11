import streamlit as st
import mysql.connector
import pandas as pd

# 1. Configuración visual de la pestaña (SIEMPRE PRIMERO)
st.set_page_config(page_title="Colección BAFC-H", page_icon="🍄", layout="wide")

# 2. Mostramos el logo oficial en pantalla
st.image("logo_BAFCH.JPG", width=150)

# 3. Diseño total: Título, fondo, logo y carteles
st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fredericka+the+Great&display=swap" rel="stylesheet">
    
    <style>
    /* Aplicar la textura de fondo a toda la aplicación */
    .stApp {
        background-image: url("FONDO.png");
        background-repeat: repeat;
        background-size: auto;
    }
    
    /* Estilo del título */
    .titulo-personalizado {
        font-family: 'Fredericka the Great', serif !important;
        color: #A9B709 !important;
        font-size: 48px !important;
        font-weight: normal !important;
        margin-top: 15px !important;
        margin-bottom: 5px !important;
    }

    /* Estilo específico para el LOGO */
    div[data-testid="stImage"] img {
        border: 3px solid #826F52 !important;
        box-shadow: 5px 5px 15px rgba(0, 0, 0, 0.3) !important;
        border-radius: 5px !important;
        padding: 2px !important;
        background-color: white !important; /* Por si el logo tiene fondo transparente */
    }
    
    /* Fondo del cartel de información (st.info) */
    div[data-testid="stAlert"] {
        background-color: #826F52 !important;
        border: none !important;
    }
    
    /* Texto adentro del cartel */
    div[data-testid="stAlert"] p {
        color: #A9B709 !important;
        font-weight: bold !important;
    }
    
    /* Color del iconito de información */
    div[data-testid="stAlert"] svg {
        fill: #A9B709 !important;
    }
    </style>
    
    <h1 class="titulo-personalizado">Búsqueda Avanzada - Colección BAFC-H</h1>
    """,
    unsafe_allow_html=True
)

st.markdown("Bienvenido al portal de consulta pública.")

# Conexión a la base de datos
@st.cache_resource
def iniciar_conexion():
    return mysql.connector.connect(
        host=st.secrets["mysql"]["host"],
        user=st.secrets["mysql"]["user"],
        password=st.secrets["mysql"]["password"],
        database=st.secrets["mysql"]["database"],
        port=st.secrets["mysql"]["port"]
    )

conexion = iniciar_conexion()
conexion.ping(reconnect=True)
# Barra de búsqueda + Filtro por Tipo de Material en dos columnas
col_busqueda, col_tipo = st.columns([3, 1])

with col_busqueda:
criterio = st.text_input("🔍 Escribí tu búsqueda (separa los términos con espacios):", "")

with col_tipo:
    filtro_tipo = st.selectbox(
        "🏷️ Filtrar por Tipo de material:",
        [
            "Todos",
            "Solo materiales tipo (cualquiera)",
            "HOLOTIPO",
            "ISOTIPO",
            "PARATIPO",
            "NEOTIPO",
            "LECTOTIPO",
            "SINTIPO"
        ]
    )

# Ejecutar búsqueda si hay texto escrito O si se eligió un filtro de tipo específico
if criterio.strip() or filtro_tipo != "Todos":
    condiciones_and = []
    parametros_sql = []

# 1. Condiciones de texto libre (si se escribió algo)
if criterio.strip():
    conectores = ["de", "del", "en", "el", "la", "los", "las", "y"]
    palabras = [p for p in criterio.split() if p.lower() not in conectores]
    
         
# 2. Para cada palabra, buscamos en estas 11 columnas
        for palabra in palabras:
            bloque_or = """
            (ScientificName LIKE %s 
             OR recordedBy LIKE %s 
             OR CatalogNumber LIKE %s 
             OR Locality LIKE %s 
             OR StateProvince LIKE %s 
             OR previousIdentifications LIKE %s
             OR Continent LIKE %s
             OR identifiedBy LIKE %s
             OR typeStatus LIKE %s
             OR `living culture` LIKE %s
             OR Country LIKE %s)
            """
            condiciones_and.append(bloque_or)
            
            # El comodín % permite encontrar la palabra en cualquier parte del texto
            termino = f"%{palabra}%"
            
            # Multiplicamos el parámetro x11 para que coincida EXACTAMENTE con los 11 "%s" de arriba
            parametros_sql.extend([termino] * 11)

# 2. Condición por Tipo de material (TypeStatus)
    if filtro_tipo == "Solo materiales tipo (cualquiera)":
        condiciones_and.append("(TypeStatus IS NOT NULL AND TRIM(TypeStatus) <> '')")
    elif filtro_tipo != "Todos":
        condiciones_and.append("TypeStatus LIKE %s")
        parametros_sql.append(f"%{filtro_tipo}%")
        
# 3. Unimos todo y armamos la orden final
        query = f"""
        SELECT CatalogNumber, previousIdentifications, ScientificName, recordedBy, Locality, Country
        FROM BAFCH_Darwincore_principal 
        WHERE {" AND ".join(condiciones_and)}
        LIMIT 5000
        """
        
        # Ejecutamos la consulta (usamos tuple() por seguridad con MySQL)
        df = pd.read_sql(query, conexion, params=tuple(parametros_sql))
        
        # 4. Mostramos los resultados
        st.write(f"Se encontraron **{len(df)}** registros que coinciden con tu búsqueda:")
        st.dataframe(df, use_container_width=True, hide_index=True)
    
    # 3. Botón de descarga en CSV (codificado en UTF-8 con BOM para que Excel abra bien tildes y eñes)
        if not df.empty:
            csv_data = df.to_csv(index=False, sep=";").encode("utf-8-sig")
            st.download_button(
                label="📥 Descargar resultados (CSV para Excel)",
                data=csv_data,
                file_name="resultados_BAFC_H.csv",
                mime="text/csv"
            )
    
    else:
        st.warning("Por favor, ingresá términos de búsqueda válidos.")
else:
    st.info("Ejemplo: Escribí 'Agaricus Argentina' para ver las colecciones de ese género en el país.")
# --- PIE DE PÁGINA (Autoría y Licencia) ---
st.markdown("---") # Esto dibuja una línea horizontal sutil para separar el buscador del final

st.markdown(
    """
    <div style="text-align: center; margin-top: 50px;">
        <p style="color: #826F52; font-size: 16px; margin-bottom: 5px;">
            <strong>Colección BAFC-H</strong> - Facultad de Ciencias Exactas y Naturales, UBA
        </p>
        <p style="color: #826F52; font-size: 16px; margin-top: 0; margin-bottom: 15px;">
            Instituto de Micología y Botánica (InMiBo)
        </p>
        <p style="color: #3E362E; font-size: 14px;">
            Desarrollo y diseño de base de datos por <strong>Susana Pereira</strong>.
        </p>
        <div style="margin-top: 15px;">
            <a rel="license" href="http://creativecommons.org/licenses/by-nc/4.0/" target="_blank">
                <img alt="Licencia Creative Commons" style="border-width:0; margin-bottom: 5px;" src="https://i.creativecommons.org/l/by-nc/4.0/88x31.png" />
            </a>
            <br />
            <span style="color: #3E362E; font-size: 12px;">
                Esta obra y sus datos están bajo una 
                <a rel="license" href="http://creativecommons.org/licenses/by-nc/4.0/" target="_blank" style="color: #A9B709; text-decoration: none; font-weight: bold;">
                    Licencia Creative Commons Atribución-NoComercial 4.0 Internacional
                </a>.
            </span>
        </div>
    </div>
    """, 
    unsafe_allow_html=True
)
