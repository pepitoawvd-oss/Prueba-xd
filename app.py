import streamlit as st
import os
import json
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from dotenv import load_dotenv

from utils.auth import (
    init_db, 
    registrar_usuario, 
    login_usuario, 
    obtener_datos_usuario,
    cambiar_contraseña
)
from utils.gemini_vision import extraer_texto_imagen
from utils.translator import traducir_texto, IDIOMAS
from utils.gallery import (
    init_gallery_db,
    guardar_imagen,
    obtener_imagenes_usuario,
    eliminar_imagen,
    eliminar_imagenes
)
from utils.stats import (
    obtener_estadisticas_usuario,
    exportar_datos_usuario,
    analizar_idiomas_usuario
)
from utils.assistant import (
    describir_imagen,
    analizar_imagen_avanzado
)

# =========================
# CONFIGURACIÓN GENERAL
# =========================
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(
    page_title="OCR y Traducción con Gemini",
    page_icon="🧠",
    layout="wide"
)

# =========================
# INICIALIZAR BASES DE DATOS
# =========================
init_db()
init_gallery_db()

# =========================
# SESSION STATE
# =========================
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if "usuario" not in st.session_state:
    st.session_state.usuario = None

if "usuario_id" not in st.session_state:
    st.session_state.usuario_id = None

if "texto_extraido" not in st.session_state:
    st.session_state.texto_extraido = ""

if "texto_traducido" not in st.session_state:
    st.session_state.texto_traducido = ""

if "descripcion_imagen" not in st.session_state:
    st.session_state.descripcion_imagen = ""

if "analisis_avanzado" not in st.session_state:
    st.session_state.analisis_avanzado = ""

# Añadir estado para selección de imágenes a eliminar
if "imagenes_seleccionadas" not in st.session_state:
    st.session_state.imagenes_seleccionadas = set()

# =========================
# LOGIN / REGISTRO
# =========================
if not st.session_state.autenticado:
    st.title("🔐 Acceso a la aplicación")

    opcion = st.radio("Selecciona una opción", ["Login", "Registro"])
    email = st.text_input("📧 Email")
    password = st.text_input("🔑 Contraseña", type="password")

    if opcion == "Registro":
        if st.button("📝 Registrarse"):
            try:
                registrar_usuario(email, password)
                st.success("✅ Usuario registrado. Ahora inicia sesión.")
            except Exception as e:
                st.error(str(e))

    else:
        if st.button("➡️ Iniciar sesión"):
            usuario_id = login_usuario(email, password)
            if usuario_id:
                st.session_state.autenticado = True
                st.session_state.usuario = email
                st.session_state.usuario_id = usuario_id
                st.rerun()
            else:
                st.error("❌ Email o contraseña incorrectos")

    st.stop()

# =========================
# HEADER PRINCIPAL
# =========================
st.title("🧠 OCR y Traducción con Gemini")
st.caption(f"Usuario: {st.session_state.usuario}")

if st.button("🚪 Cerrar sesión"):
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

st.divider()

# =========================
# TABS
# =========================
tab_ocr, tab_galeria, tab_perfil, tab_asistente = st.tabs([
    "📄 OCR y Traducción", 
    "🖼️ Galería", 
    "👤 Mi Perfil",
    "🤖 Asistente IA"
])

# ======================================================
# TAB OCR Y TRADUCCIÓN
# ======================================================
with tab_ocr:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📤 Subir imagen para OCR")
        imagen = st.file_uploader(
            "Selecciona una imagen",
            type=["png", "jpg", "jpeg"],
            key="ocr_uploader"
        )

        idioma = st.selectbox(
            "🌍 Idioma de traducción",
            list(IDIOMAS.keys()),
            key="idioma_traduccion"
        )

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            analizar = st.button("🔍 Extraer texto", use_container_width=True)
        with col_btn2:
            traducir = st.button("🌍 Traducir", use_container_width=True)

    with col2:
        if imagen:
            st.image(imagen, use_container_width=True, caption="Vista previa de la imagen")

    # ---------- OCR ----------
    if analizar and imagen:
        with st.spinner("🤖 Extrayendo texto de la imagen..."):
            texto = extraer_texto_imagen(imagen, API_KEY)
            st.session_state.texto_extraido = texto
            st.session_state.texto_traducido = ""

            guardar_imagen(
                usuario_id=st.session_state.usuario_id,
                imagen_bytes=imagen.getvalue(),
                texto_original=texto
            )

        st.success("✅ Texto extraído y guardado en la galería")

    # ---------- TEXTO EXTRAÍDO CON BOTÓN DE COPIAR ----------
    if st.session_state.texto_extraido:
        st.subheader("📄 Texto extraído")
        
        # Crear dos columnas: texto + botones
        col_texto, col_botones = st.columns([4, 1])
        
        with col_texto:
            texto_area = st.text_area(
                "Texto original",
                st.session_state.texto_extraido,
                height=220,
                key="texto_original_area",
                label_visibility="collapsed"
            )
        
        with col_botones:
            # Botón para copiar al portapapeles
            if st.button("📋 Copiar", key="copiar_original", use_container_width=True):
                st.write(f"""<script>
                    navigator.clipboard.writeText(`{st.session_state.texto_extraido.replace('`', '\\`')}`);
                </script>""", unsafe_allow_html=True)
                st.toast("✅ Texto copiado al portapapeles", icon="📋")
            
            # Contador de palabras
            palabras = len(st.session_state.texto_extraido.split())
            st.metric("Palabras", palabras)

    # ---------- TRADUCCIÓN ----------
    if traducir and st.session_state.texto_extraido:
        with st.spinner("🌍 Traduciendo..."):
            st.session_state.texto_traducido = traducir_texto(
                st.session_state.texto_extraido,
                idioma,
                API_KEY
            )

    # ---------- TEXTO TRADUCIDO CON BOTÓN DE COPIAR ----------
    if st.session_state.texto_traducido:
        st.subheader(f"🌐 Texto traducido ({idioma})")
        
        # Crear dos columnas: texto + botones
        col_texto_trad, col_botones_trad = st.columns([4, 1])
        
        with col_texto_trad:
            texto_trad_area = st.text_area(
                "Traducción",
                st.session_state.texto_traducido,
                height=220,
                key="texto_traducido_area",
                label_visibility="collapsed"
            )
        
        with col_botones_trad:
            # Botón para copiar al portapapeles
            if st.button("📋 Copiar", key="copiar_traducido", use_container_width=True):
                st.write(f"""<script>
                    navigator.clipboard.writeText(`{st.session_state.texto_traducido.replace('`', '\\`')}`);
                </script>""", unsafe_allow_html=True)
                st.toast("✅ Traducción copiada al portapapeles", icon="📋")
            
            # Contador de palabras traducidas
            palabras_trad = len(st.session_state.texto_traducido.split())
            st.metric("Palabras", palabras_trad)

# ======================================================
# TAB GALERÍA
# ======================================================
with tab_galeria:
    st.subheader("🖼️ Mis imágenes guardadas")
    
    # Botón para activar/desactivar modo de eliminación
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🗑️ Modo Eliminación", type="primary", use_container_width=True):
            st.session_state.imagenes_seleccionadas = set()
            st.rerun()
    
    # Si hay imágenes seleccionadas, mostrar opción para eliminarlas
    if st.session_state.imagenes_seleccionadas:
        with st.container():
            st.warning(f"⚠️ {len(st.session_state.imagenes_seleccionadas)} imagen(es) seleccionada(s)")
            col_del1, col_del2, col_del3 = st.columns([1, 1, 2])
            with col_del1:
                if st.button("✅ Eliminar seleccionadas", type="primary", use_container_width=True):
                    try:
                        eliminadas = eliminar_imagenes(
                            list(st.session_state.imagenes_seleccionadas),
                            st.session_state.usuario_id
                        )
                        st.success(f"✅ {eliminadas} imagen(es) eliminada(s)")
                        st.session_state.imagenes_seleccionadas = set()
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error al eliminar: {str(e)}")
            
            with col_del2:
                if st.button("❌ Cancelar selección", use_container_width=True):
                    st.session_state.imagenes_seleccionadas = set()
                    st.rerun()

    imagenes = obtener_imagenes_usuario(st.session_state.usuario_id)

    if not imagenes:
        st.info("Aún no has guardado ninguna imagen")
    else:
        cols = st.columns(3)

        for i, (img_id, img_blob, texto, fecha) in enumerate(imagenes):
            with cols[i % 3]:
                # Contenedor para cada imagen
                with st.container():
                    st.image(img_blob, use_container_width=True)
                    st.caption(f"📅 {fecha[:10]}")
                    
                    # Checkbox para seleccionar para eliminación
                    seleccionada = st.checkbox(
                        f"Seleccionar para eliminar",
                        key=f"select_{img_id}",
                        value=img_id in st.session_state.imagenes_seleccionadas
                    )
                    
                    if seleccionada:
                        st.session_state.imagenes_seleccionadas.add(img_id)
                    elif img_id in st.session_state.imagenes_seleccionadas:
                        st.session_state.imagenes_seleccionadas.remove(img_id)
                    
                    # Botón para cargar texto
                    if st.button("📄 Cargar texto", key=f"load_{img_id}", use_container_width=True):
                        st.session_state.texto_extraido = texto
                        st.session_state.texto_traducido = ""
                        st.success("Texto cargado para traducir")
                        st.rerun()
                    
                    # Botón para eliminar individualmente
                    if st.button("🗑️ Eliminar", key=f"delete_{img_id}", type="secondary", use_container_width=True):
                        try:
                            if eliminar_imagen(img_id, st.session_state.usuario_id):
                                st.success("✅ Imagen eliminada")
                                st.rerun()
                            else:
                                st.error("❌ No se pudo eliminar la imagen")
                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")
                
                st.divider()

# ======================================================
# TAB ASISTENTE IA
# ======================================================
with tab_asistente:
    st.title("🤖 Asistente IA para Imágenes")
    st.markdown("Sube una imagen y el asistente IA generará descripciones y análisis detallados.")
    
    # Layout principal
    col_upload, col_preview = st.columns(2)
    
    with col_upload:
        st.subheader("📤 Subir imagen")
        imagen_asistente = st.file_uploader(
            "Selecciona una imagen para analizar",
            type=["png", "jpg", "jpeg"],
            key="asistente_uploader"
        )
        
        # Configuración del análisis
        st.subheader("⚙️ Configuración del análisis")
        
        # Opción 1: Descripción simple
        nivel_detalle = st.radio(
            "Nivel de detalle de la descripción:",
            ["breve", "normal", "detallado"],
            horizontal=True
        )
        
        # Opción 2: Análisis avanzado
        tipo_analisis = st.selectbox(
            "Tipo de análisis avanzado:",
            ["general", "tecnico", "artistico", "emocional"],
            help="Selecciona el tipo de análisis que deseas"
        )
        
        # Botones de acción
        col_btn_desc, col_btn_anal = st.columns(2)
        with col_btn_desc:
            btn_descripcion = st.button(
                "📝 Generar descripción", 
                type="primary", 
                use_container_width=True,
                disabled=not imagen_asistente
            )
        
        with col_btn_anal:
            btn_analisis = st.button(
                "🔬 Análisis avanzado", 
                type="secondary", 
                use_container_width=True,
                disabled=not imagen_asistente
            )
    
    with col_preview:
        if imagen_asistente:
            st.subheader("👁️ Vista previa")
            st.image(imagen_asistente, use_container_width=True, caption="Imagen para análisis")
            
            # Mostrar información de la imagen
            imagen_asistente.seek(0, 2)  # Ir al final
            tamaño_bytes = imagen_asistente.tell()
            imagen_asistente.seek(0)  # Volver al inicio
            
            st.caption(f"Tamaño: {tamaño_bytes / 1024:.1f} KB")
    
    # ========== PROCESAR DESCRIPCIÓN ==========
    if btn_descripcion and imagen_asistente:
        with st.spinner("🤖 Generando descripción..."):
            try:
                descripcion = describir_imagen(
                    imagen_asistente,
                    API_KEY,
                    nivel_detalle
                )
                st.session_state.descripcion_imagen = descripcion
                
                # Guardar también la descripción en la galería
                imagen_asistente.seek(0)
                guardar_imagen(
                    usuario_id=st.session_state.usuario_id,
                    imagen_bytes=imagen_asistente.getvalue(),
                    texto_original=f"DESCRIPCIÓN ({nivel_detalle}):\n{descripcion}"
                )
                
                st.success("✅ Descripción generada y guardada")
            except Exception as e:
                st.error(f"❌ Error al generar descripción: {str(e)}")
    
    # ========== MOSTRAR DESCRIPCIÓN ==========
    if st.session_state.descripcion_imagen:
        st.subheader("📝 Descripción generada")
        
        # Contenedor con estilo
        with st.container(border=True):
            # Encabezado con botón de copiar
            col_header_desc, col_copy_desc = st.columns([4, 1])
            with col_header_desc:
                st.markdown(f"**Nivel de detalle:** {nivel_detalle.capitalize()}")
            with col_copy_desc:
                if st.button("📋 Copiar", key="copiar_descripcion", use_container_width=True):
                    st.write(f"""<script>
                        navigator.clipboard.writeText(`{st.session_state.descripcion_imagen.replace('`', '\\`')}`);
                    </script>""", unsafe_allow_html=True)
                    st.toast("✅ Descripción copiada al portapapeles", icon="📋")
            
            # Mostrar descripción
            st.markdown(st.session_state.descripcion_imagen)
            
            # Estadísticas
            palabras_desc = len(st.session_state.descripcion_imagen.split())
            st.caption(f"📊 {palabras_desc} palabras | {len(st.session_state.descripcion_imagen)} caracteres")
    
    # ========== PROCESAR ANÁLISIS AVANZADO ==========
    if btn_analisis and imagen_asistente:
        with st.spinner("🔬 Realizando análisis avanzado..."):
            try:
                analisis = analizar_imagen_avanzado(
                    imagen_asistente,
                    API_KEY,
                    tipo_analisis
                )
                st.session_state.analisis_avanzado = analisis
                
                # Guardar también el análisis en la galería
                imagen_asistente.seek(0)
                guardar_imagen(
                    usuario_id=st.session_state.usuario_id,
                    imagen_bytes=imagen_asistente.getvalue(),
                    texto_original=f"ANÁLISIS ({tipo_analisis}):\n{analisis}"
                )
                
                st.success("✅ Análisis avanzado generado y guardado")
            except Exception as e:
                st.error(f"❌ Error al generar análisis: {str(e)}")
    
    # ========== MOSTRAR ANÁLISIS AVANZADO ==========
    if st.session_state.analisis_avanzado:
        st.subheader(f"🔬 Análisis {tipo_analisis.capitalize()}")
        
        # Contenedor con estilo
        with st.container(border=True):
            # Encabezado con botón de copiar
            col_header_anal, col_copy_anal = st.columns([4, 1])
            with col_header_anal:
                st.markdown(f"**Tipo de análisis:** {tipo_analisis.capitalize()}")
            with col_copy_anal:
                if st.button("📋 Copiar", key="copiar_analisis", use_container_width=True):
                    st.write(f"""<script>
                        navigator.clipboard.writeText(`{st.session_state.analisis_avanzado.replace('`', '\\`')}`);
                    </script>""", unsafe_allow_html=True)
                    st.toast("✅ Análisis copiado al portapapeles", icon="📋")
            
            # Mostrar análisis con mejor formato
            st.markdown(st.session_state.analisis_avanzado)
            
            # Estadísticas
            palabras_anal = len(st.session_state.analisis_avanzado.split())
            st.caption(f"📊 {palabras_anal} palabras | {len(st.session_state.analisis_avanzado)} caracteres")
    
    # ========== EJEMPLOS DE USO ==========
    with st.expander("💡 ¿Cómo usar el Asistente IA?"):
        st.markdown("""
        ### Ejemplos de uso:
        
        **📝 Descripciones:**
        - **Breve**: Para una vista rápida de la imagen
        - **Normal**: Para una descripción completa y equilibrada
        - **Detallado**: Para análisis exhaustivos con todos los detalles
        
        **🔬 Análisis avanzado:**
        - **General**: Análisis completo y equilibrado
        - **Técnico**: Enfoque en aspectos técnicos de la fotografía
        - **Artístico**: Análisis de elementos artísticos y estéticos
        - **Emocional**: Enfoque en las emociones transmitidas
        
        ### Consejos:
        1. Para imágenes de texto, usa la pestaña **OCR y Traducción**
        2. Para imágenes artísticas, usa **Análisis Artístico**
        3. Para fotografías técnicas, usa **Análisis Técnico**
        4. Todas las descripciones se guardan automáticamente en tu galería
        """)

# ======================================================
# TAB PERFIL
# ======================================================
with tab_perfil:
    st.title("👤 Mi Perfil")
    
    # Obtener datos del usuario
    datos_usuario = obtener_datos_usuario(st.session_state.usuario_id)
    estadisticas = obtener_estadisticas_usuario(st.session_state.usuario_id)
    
    # Layout en columnas
    col_perfil, col_stats = st.columns(2)
    
    # COLUMNA 1: DATOS DEL PERFIL
    with col_perfil:
        st.subheader("📋 Datos del Perfil")
        
        with st.container():
            st.markdown("### Información Personal")
            
            # Mostrar datos
            if datos_usuario:
                st.info(f"**📧 Email:** {datos_usuario['email']}")
                
                # Formatear fecha de registro
                fecha_registro = datos_usuario['fecha_registro']
                if fecha_registro:
                    try:
                        fecha_obj = datetime.fromisoformat(fecha_registro.replace('Z', '+00:00'))
                        fecha_formateada = fecha_obj.strftime("%d/%m/%Y %H:%M")
                    except:
                        fecha_formateada = fecha_registro
                    
                    st.info(f"**📅 Fecha de registro:** {fecha_formateada}")
                
                # Miembro desde hace
                if fecha_registro:
                    try:
                        fecha_registro_obj = datetime.fromisoformat(fecha_registro.replace('Z', '+00:00'))
                        dias_miembro = (datetime.now() - fecha_registro_obj).days
                        st.info(f"**⏳ Miembro desde hace:** {dias_miembro} días")
                    except:
                        pass
        
        # SECCIÓN: CAMBIAR CONTRASEÑA
        st.subheader("🔐 Cambiar Contraseña")
        
        with st.form("form_cambiar_password"):
            password_actual = st.text_input("Contraseña actual", type="password")
            nueva_password = st.text_input("Nueva contraseña", type="password")
            confirmar_password = st.text_input("Confirmar nueva contraseña", type="password")
            
            cambiar = st.form_submit_button("🔄 Cambiar contraseña")
            
            if cambiar:
                if not password_actual:
                    st.error("❌ Debes ingresar tu contraseña actual")
                elif not nueva_password:
                    st.error("❌ Debes ingresar una nueva contraseña")
                elif nueva_password != confirmar_password:
                    st.error("❌ Las contraseñas no coinciden")
                else:
                    try:
                        if cambiar_contraseña(st.session_state.usuario_id, password_actual, nueva_password):
                            st.success("✅ Contraseña cambiada exitosamente")
                        else:
                            st.error("❌ Error al cambiar la contraseña")
                    except ValueError as e:
                        st.error(str(e))
    
    # COLUMNA 2: ESTADÍSTICAS
    with col_stats:
        st.subheader("📊 Estadísticas de Uso")
        
        # Tarjetas de métricas
        col_metric1, col_metric2 = st.columns(2)
        
        with col_metric1:
            st.metric(
                label="📸 Imágenes procesadas",
                value=estadisticas.get("total_imagenes", 0)
            )
        
        with col_metric2:
            if estadisticas.get("ultima_actividad"):
                try:
                    fecha_ultima = datetime.fromisoformat(
                        estadisticas["ultima_actividad"].replace('Z', '+00:00')
                    )
                    dias_desde = (datetime.now() - fecha_ultima).days
                    st.metric(
                        label="🕐 Última actividad",
                        value=f"Hace {dias_desde} días"
                    )
                except:
                    st.metric(
                        label="🕐 Última actividad",
                        value="Reciente"
                    )
        
        # GRÁFICO 1: Distribución de actividad (últimos 30 días)
        if estadisticas.get("actividad_30_dias"):
            st.markdown("### 📈 Actividad (últimos 30 días)")
            
            datos_actividad = estadisticas["actividad_30_dias"]
            if datos_actividad:
                fechas = [d["fecha"] for d in datos_actividad]
                cantidades = [d["cantidad"] for d in datos_actividad]
                
                fig = px.bar(
                    x=fechas,
                    y=cantidades,
                    labels={'x': 'Fecha', 'y': 'Imágenes procesadas'},
                    title="Actividad por día"
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
        
        # GRÁFICO 2: Idiomas más usados
        st.markdown("### 🌍 Idiomas más usados")
        idiomas_data = analizar_idiomas_usuario(st.session_state.usuario_id)
        
        if idiomas_data:
            fig = px.pie(
                names=[d["idioma"] for d in idiomas_data],
                values=[d["cantidad"] for d in idiomas_data],
                title="Distribución de idiomas"
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Aún no hay datos suficientes sobre los idiomas usados")
    
    # SECCIÓN: EXPORTAR DATOS
    st.subheader("📤 Exportar mis datos")
    
    with st.container():
        st.markdown("""
        Puedes exportar todos tus datos en formato JSON. Esto incluye:
        - Información de tu perfil
        - Todas las imágenes procesadas
        - Textos extraídos
        - Estadísticas de uso
        """)
        
        col_exp1, col_exp2 = st.columns([3, 1])
        
        with col_exp1:
            st.info("Los datos se exportarán en formato JSON listos para descargar")
        
        with col_exp2:
            if st.button("📥 Exportar datos JSON", type="primary", use_container_width=True):
                try:
                    datos_exportar = exportar_datos_usuario(st.session_state.usuario_id)
                    
                    # Convertir a JSON string
                    json_str = json.dumps(datos_exportar, indent=2, ensure_ascii=False)
                    
                    # Generar nombre de archivo
                    fecha_actual = datetime.now().strftime("%Y%m%d_%H%M%S")
                    nombre_archivo = f"datos_usuario_{st.session_state.usuario_id}_{fecha_actual}.json"
                    
                    # Crear botón de descarga
                    st.download_button(
                        label="⬇️ Descargar archivo JSON",
                        data=json_str,
                        file_name=nombre_archivo,
                        mime="application/json",
                        use_container_width=True
                    )
                    
                    st.success("✅ Datos exportados exitosamente")
                    
                except Exception as e:
                    st.error(f"❌ Error al exportar datos: {str(e)}")

# =========================
# FOOTER
# =========================
st.divider()
st.caption("Autor: TU NOMBRE · CFGM · Streamlit · Gemini · SQLite")

# =========================
# ESTILOS CSS ADICIONALES PARA MEJORAR COPY/PASTE
# =========================
st.markdown("""
<style>
/* Mejorar apariencia de botones de copiar */
.stButton > button[kind="secondary"] {
    border-color: #6c757d;
    color: #6c757d;
}

.stButton > button[kind="secondary"]:hover {
    border-color: #5a6268;
    background-color: rgba(108, 117, 125, 0.1);
}

/* Estilo para áreas de texto */
[data-testid="stTextArea"] textarea {
    font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
    font-size: 14px;
    line-height: 1.5;
}

/* Notificaciones toast personalizadas */
.toast {
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)