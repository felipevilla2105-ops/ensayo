import pandas as pd
import streamlit as st
import io

def transformar_matriz_judicial(df):
    """
    Procesa el DataFrame, extrae Año, Mes y Día de 'Fecha Hechos',
    consolida los intervinientes y excluye a los TESTIGOS.
    """
    try:
        # --- 1. Verificar y preparar columnas ---
        COLUMNAS_BASE = ['Número de Noticia', 'Delito', 'Fecha Hechos', 'Tipo de Interviniente', 'Nombre', 'Estado Caso']
        
        columnas_faltantes = [col for col in COLUMNAS_BASE if col not in df.columns]
        if columnas_faltantes:
            st.error(f"❌ Error: El archivo cargado debe contener las siguientes columnas: {', '.join(COLUMNAS_BASE)}. Columnas faltantes: {', '.join(columnas_faltantes)}")
            return None
        
        df_base = df[COLUMNAS_BASE].copy()
        
        # --- 2. Separar la columna 'Fecha Hechos' en Año, Mes y Día ---
        
        # Convertir a formato datetime. 'errors='coerce' convierte valores inválidos a NaT (Not a Time).
        df_base['Fecha Hechos'] = pd.to_datetime(df_base['Fecha Hechos'], errors='coerce')

        # Crear las nuevas columnas
        df_base['Año Hechos'] = df_base['Fecha Hechos'].dt.year.astype('Int64') # Int64 maneja los valores nulos (NaT)
        df_base['Mes Hechos'] = df_base['Fecha Hechos'].dt.month.astype('Int64')
        df_base['Día Hechos'] = df_base['Fecha Hechos'].dt.day.astype('Int64')
        
        # Columnas a usar para la agrupación, incluyendo las nuevas de fecha
        COLUMNAS_AGRUPACION = [
            'Número de Noticia', 
            'Delito', 
            'Estado Caso', 
            'Fecha Hechos', # Mantenemos la fecha original
            'Año Hechos', 
            'Mes Hechos', 
            'Día Hechos'
        ]

        # --- 3. Filtrar: Excluir a los 'TESTIGOS' ---
        df_filtrado = df_base[df_base['Tipo de Interviniente'] != 'TESTIGO'].copy()

        # --- 4. Función de agregación ---
        def juntar_nombres(serie_nombres):
            # Junta todos los nombres únicos, separados por un punto y coma (;)
            nombres_unicos = serie_nombres.dropna().astype(str).unique()
            return '; '.join(nombres_unicos) if len(nombres_unicos) > 0 else ''

        # --- 5. Consolidar los datos (Tabla Pivote) ---
        
        df_consolidado = df_filtrado.pivot_table(
            index=COLUMNAS_AGRUPACION, # Usamos las columnas de fecha separadas aquí
            columns='Tipo de Interviniente', 
            values='Nombre', 
            aggfunc=juntar_nombres,
            fill_value=''
        ).reset_index()
        
        # Opcional: Reordenar las columnas finales
        columnas_finales_ordenadas = [
            'Número de Noticia', 
            'Delito', 
            'Estado Caso', 
            'Fecha Hechos', 
            'Año Hechos', 
            'Mes Hechos', 
            'Día Hechos', 
            'DENUNCIANTE', 
            'VICTIMA', 
            'INDICIADO'
        ]
        
        # Asegurarse de que solo se incluyan las columnas que existen en el resultado
        columnas_a_seleccionar = [col for col in columnas_finales_ordenadas if col in df_consolidado.columns]
        
        return df_consolidado[columnas_a_seleccionar]

    except Exception as e:
        st.error(f"❌ Ocurrió un error inesperado durante el procesamiento: {e}")
        st.info("Asegúrate de que la columna 'Fecha Hechos' tiene un formato de fecha válido (por ejemplo, AAAA-MM-DD o DD/MM/AAAA).")
        return None

# --- Interfaz de Streamlit (sin cambios necesarios) ---

def main():
    st.title("⚖️ Consolidador de Intervinientes Judiciales con Desglose de Fecha")
    st.markdown("Carga tu base de datos CSV o Excel. La aplicación primero desglosará **'Fecha Hechos'** en **Año**, **Mes** y **Día**, y luego consolidará los intervinientes (**DENUNCIANTE**, **VÍCTIMA**, **INDICIADO**).")
    
    # Widget de carga de archivos
    uploaded_file = st.file_uploader(
        "Sube tu archivo (CSV, Excel)",
        type=['csv', 'xlsx'],
        help="El archivo debe contener las columnas: 'Número de Noticia', 'Delito', 'Fecha Hechos', 'Tipo de Interviniente', 'Nombre', 'Estado Caso'."
    )

    df_resultado = None

    if uploaded_file is not None:
        try:
            # 1. Leer el archivo cargado
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file, sep=None, engine='python', encoding='latin1')
            elif uploaded_file.name.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(uploaded_file)
            else:
                st.warning("Tipo de archivo no compatible.")
                return

            st.success("Archivo cargado exitosamente. Iniciando procesamiento...")
            st.dataframe(df.head(), use_container_width=True)
            st.markdown("---")

            # 2. Procesar los datos
            df_resultado = transformar_matriz_judicial(df)

            # 3. Mostrar y permitir descargar el resultado
            if df_resultado is not None:
                st.subheader("✅ Resultado Consolidado")
                st.dataframe(df_resultado, use_container_width=True)

                # Generar el botón de descarga
                csv_buffer = io.StringIO()
                df_resultado.to_csv(csv_buffer, index=False, encoding='utf-8')
                
                st.download_button(
                    label="⬇️ Descargar Archivo CSV Consolidado",
                    data=csv_buffer.getvalue(),
                    file_name='base_datos_judicial_consolidada_fecha_desglosada.csv',
                    mime='text/csv'
                )

        except Exception as e:
            st.error(f"Ocurrió un error al leer el archivo. Asegúrate de que el formato es correcto. Error: {e}")

if __name__ == "__main__":
    main()