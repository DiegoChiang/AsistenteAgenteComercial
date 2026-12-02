import os
import streamlit as st
from core import catalogo, cotizar_pedido, texto_cotizacion, responder

st.set_page_config(page_title='NovaTech Perú',page_icon='💻',layout='wide')
st.title('NovaTech Perú')
st.caption('Asistente comercial de tecnología | Demostración académica')
if 'historial' not in st.session_state: st.session_state.historial=[]
if 'metricas' not in st.session_state: st.session_state.metricas=None
with st.sidebar:
    st.header('Configuración')
    st.caption('Modo local: cotizaciones sin API. Modo IA: usa una clave configurada en el entorno.')
    modo=st.radio('Modo',['Cotizador local','Chat con IA'])
    if st.button('Limpiar conversación'):
        st.session_state.historial=[]; st.session_state.metricas=None
    if st.session_state.metricas:
        st.subheader('Observabilidad')
        st.json(st.session_state.metricas)
filas=catalogo()
with st.expander('Catálogo de demostración',expanded=modo=='Cotizador local'):
    st.dataframe(filas,hide_index=True,use_container_width=True)
if modo=='Cotizador local':
    st.subheader('Configura tu cotización')
    disponibles={p['SKU']:p for p in filas if p['Stock']>0}
    with st.form('cotizacion'):
        seleccion=st.multiselect('Productos',list(disponibles),default=['NT02','NT07'],format_func=lambda s:f"{s} · {disponibles[s]['Producto']}")
        # Las cantidades se editan en una tabla independiente de la selección.
        cantidades=st.data_editor([{'SKU':s,'Cantidad':1} for s in disponibles],disabled=['SKU'],column_config={'Cantidad':st.column_config.NumberColumn(min_value=1,step=1)},hide_index=True,use_container_width=True)
        entrega=st.radio('Entrega',['recojo','delivery'],horizontal=True)
        enviar=st.form_submit_button('Calcular cotización')
    if enviar:
        try:
            q=cotizar_pedido([{'sku':r['SKU'],'cantidad':r['Cantidad']} for r in cantidades if r['SKU'] in seleccion],entrega)
            st.markdown(texto_cotizacion(q))
        except ValueError as exc: st.warning(str(exc))
else:
    st.info('No compartas información personal. El asistente no realiza compras, reservas ni pagos.')
    if not os.getenv('OPENAI_API_KEY'):
        st.warning('Configura OPENAI_API_KEY para activar el chat. El cotizador local funciona sin credenciales.')
    for m in st.session_state.historial:
        with st.chat_message(m['role']): st.markdown(m['content'])
    mensaje=st.chat_input('¿Qué equipo estás buscando?',disabled=not bool(os.getenv('OPENAI_API_KEY')))
    if mensaje:
        with st.chat_message('user'): st.markdown(mensaje)
        with st.chat_message('assistant'):
            try:
                with st.spinner('Consultando…'):
                    r,metricas=responder(mensaje,st.session_state.historial)
                st.markdown(r); st.session_state.metricas=metricas
            except ValueError as exc: st.warning(str(exc))
            except Exception: st.error('No fue posible consultar el servicio. Verifica la conexión y configuración.')
